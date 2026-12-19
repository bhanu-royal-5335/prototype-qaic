"""
Quantum engine:  QUBO  ->  Ising Hamiltonian  ->  QAOA circuit  ->  Qiskit Aer  ->  measurement
=================================================================================================
One generic QAOA engine, two problem formulations built on top of it.

(1) PHASE 1 - Link-configuration selection  (9 binary variables, 27 configurations)
    Three decision parameters, three choices each, one-hot encoded:
        x[p, v] = 1  <=>  parameter p uses choice v          (3 parameters x 3 choices = 9 qubits)
    A valid bitstring has exactly one 1 in each group of three  ->  3^3 = 27 valid states of 2^9 = 512.
    The physical cost of each of the 27 configurations is supplied by the caller (syndrome_service.py).
    A quadratic (pairwise) model of that cost is fitted exactly by least squares and the one-hot
    constraint is added as a calibrated penalty:
        E(x) = poly2(x) + P * sum_p ( sum_v x[p,v] - 1 )^2
    NOTE: a QUBO has no 3-way terms, so the fit can differ from the true cost; the residual is reported.

(2) Syndrome decoding (BB84 information reconciliation)
    Find the minimum-weight error vector e with H e = d (mod 2):
        E(e, a) = lam * sum_i e_i + A * sum_j ( sum_i H_ji e_i - d_j - 2 k_j )^2 ,   k_j = sum_b 2^b a_jb
    The decoder receives ONLY (H, d): never key bits, never the true error positions.

Ising mapping : x_i = (1 - Z_i)/2   ->   E = c0 + sum_i h_i Z_i + sum_{i<j} J_ij Z_i Z_j
QAOA circuit  : H^N, then p x [ exp(-i gamma H_C) , exp(-i beta sum X) ], then measure.
Candidates come from circuit measurements; the classical COBYLA loop only tunes (gamma, beta).
This file contains no physics and no BB84 code; it never imports the channel model.
"""

from __future__ import annotations

import itertools
import math
import time
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional, Sequence, Tuple

import numpy as np
from scipy.optimize import minimize

from qiskit import QuantumCircuit, transpile
from qiskit.circuit import ParameterVector
from qiskit.quantum_info import SparsePauliOp
from qiskit_aer import AerSimulator


# =========================================================================================
# 1. Binary-code helpers
# =========================================================================================

def hamming_parity_check_matrix(r: int) -> np.ndarray:
    """Parity-check matrix of the Hamming(2^r - 1, 2^r - 1 - r) code (column c = binary of c)."""
    n = 2 ** r - 1
    return np.array([[(col >> row) & 1 for col in range(1, n + 1)] for row in range(r)], dtype=np.int8)


def syndrome(H: np.ndarray, e: np.ndarray) -> np.ndarray:
    """s = H e mod 2."""
    return (np.asarray(H, dtype=int) @ np.asarray(e, dtype=int)) % 2


def gf2_rank(H: np.ndarray) -> int:
    """Rank of a binary matrix over GF(2)."""
    M = (np.asarray(H, dtype=np.uint8) % 2).copy()
    rows, cols = M.shape
    rank = 0
    for c in range(cols):
        pivot = None
        for r in range(rank, rows):
            if M[r, c]:
                pivot = r
                break
        if pivot is None:
            continue
        M[[rank, pivot]] = M[[pivot, rank]]
        for r in range(rows):
            if r != rank and M[r, c]:
                M[r] ^= M[rank]
        rank += 1
        if rank == rows:
            break
    return rank


# =========================================================================================
# 2. QUBO base class and energy helpers
# =========================================================================================

@dataclass
class QUBOProblem:
    """E(x) = x^T Q x + offset  with Q upper-triangular and x in {0,1}^N."""
    Q: np.ndarray
    offset: float

    @property
    def num_vars(self) -> int:
        return int(self.Q.shape[0])


def all_bitstrings(N: int) -> np.ndarray:
    """Row k holds the bits of k with x_i = (k >> i) & 1 (matches Qiskit basis-state indexing)."""
    k = np.arange(2 ** N)
    return ((k[:, None] >> np.arange(N)[None, :]) & 1).astype(np.int8)


def qubo_energy(qubo: QUBOProblem, x: np.ndarray) -> float:
    x = np.asarray(x, dtype=float)
    return float(x @ qubo.Q @ x + qubo.offset)


def qubo_energies_batch(qubo: QUBOProblem, X: np.ndarray) -> np.ndarray:
    X = np.asarray(X, dtype=float)
    return np.einsum("ki,ij,kj->k", X, qubo.Q, X) + qubo.offset


# =========================================================================================
# 3. QUBO -> Ising
# =========================================================================================

@dataclass
class IsingModel:
    h: np.ndarray
    J: Dict[Tuple[int, int], float]
    constant: float
    num_qubits: int

    def hamiltonian(self) -> SparsePauliOp:
        terms: List[Tuple[str, List[int], float]] = [("I", [0], self.constant)]
        for i, hi in enumerate(self.h):
            if abs(hi) > 1e-12:
                terms.append(("Z", [i], float(hi)))
        for (i, j), jij in self.J.items():
            if abs(jij) > 1e-12:
                terms.append(("ZZ", [i, j], float(jij)))
        return SparsePauliOp.from_sparse_list(terms, num_qubits=self.num_qubits).simplify()

    def energy(self, x: np.ndarray) -> float:
        z = 1.0 - 2.0 * np.asarray(x, dtype=float)
        e = self.constant + float(self.h @ z)
        for (i, j), jij in self.J.items():
            e += jij * z[i] * z[j]
        return e


def qubo_to_ising(qubo: QUBOProblem) -> IsingModel:
    """x_i = (1-Z_i)/2 :  Q_ii x_i -> Q_ii/2 - (Q_ii/2) Z_i ;  Q_ij x_i x_j -> (Q_ij/4)(1 - Z_i - Z_j + Z_i Z_j)."""
    Q = qubo.Q
    N = Q.shape[0]
    Qu = np.triu(Q) + np.tril(Q, -1).T
    diag = np.diag(Qu).copy()
    h = -0.5 * diag
    const = qubo.offset + 0.5 * float(diag.sum())
    J: Dict[Tuple[int, int], float] = {}
    for i in range(N):
        for j in range(i + 1, N):
            q = float(Qu[i, j])
            if q == 0.0:
                continue
            const += q / 4.0
            h[i] -= q / 4.0
            h[j] -= q / 4.0
            J[(i, j)] = q / 4.0
    return IsingModel(h=h, J=J, constant=const, num_qubits=N)


def verify_ising_equivalence(qubo: QUBOProblem, ising: Optional[IsingModel] = None,
                             max_qubits: int = 16, tol: float = 1e-8) -> Dict[str, Any]:
    """Check E_QUBO(x) == E_Ising(x) == <x|H_C|x> for every bitstring."""
    ising = ising or qubo_to_ising(qubo)
    N = qubo.num_vars
    if N > max_qubits:
        raise ValueError(f"{N} variables > max_qubits={max_qubits}; exhaustive check skipped")
    X = all_bitstrings(N)
    e_qubo = qubo_energies_batch(qubo, X)
    Z = 1.0 - 2.0 * X.astype(float)
    e_ising = ising.constant + Z @ ising.h
    for (i, j), jij in ising.J.items():
        e_ising = e_ising + jij * Z[:, i] * Z[:, j]
    diag = np.real(ising.hamiltonian().to_matrix(sparse=True).diagonal())
    d1 = float(np.max(np.abs(e_qubo - e_ising)))
    d2 = float(np.max(np.abs(e_qubo - diag)))
    return {"num_bitstrings": int(2 ** N), "max_abs_diff_qubo_vs_ising": d1,
            "max_abs_diff_qubo_vs_pauli_operator": d2, "equivalent": bool(d1 < tol and d2 < tol)}


# =========================================================================================
# 4. QAOA circuit, executors and the generic variational runner
# =========================================================================================

def build_qaoa_circuit(ising: IsingModel, layers: int, scale: float = 1.0
                       ) -> Tuple[QuantumCircuit, ParameterVector, ParameterVector]:
    """
    H on all qubits, then `layers` repetitions of
        cost  : RZ(2 gamma h_i/scale), RZZ(2 gamma J_ij/scale)   = exp(-i gamma H_C/scale)
        mixer : RX(2 beta)                                        = exp(-i beta sum X)
    followed by measurement of every qubit.
    """
    if layers < 1:
        raise ValueError("layers must be >= 1")
    N = ising.num_qubits
    gammas = ParameterVector("gamma", layers)
    betas = ParameterVector("beta", layers)
    qc = QuantumCircuit(N, name="QAOA")
    qc.h(range(N))
    for layer in range(layers):
        for i in range(N):
            if abs(ising.h[i]) > 1e-12:
                qc.rz(2.0 * float(ising.h[i]) / scale * gammas[layer], i)
        for (i, j), jij in ising.J.items():
            if abs(jij) > 1e-12:
                qc.rzz(2.0 * float(jij) / scale * gammas[layer], i, j)
        qc.barrier()
        for i in range(N):
            qc.rx(2.0 * betas[layer], i)
    qc.measure_all()
    return qc, gammas, betas


class AerExecutor:
    """Local Qiskit Aer shot-based executor with reproducible seeds.  Never reports itself as hardware."""
    name = "qiskit_aer.AerSimulator"
    is_hardware = False

    def __init__(self, seed: int = 7, method: str = "automatic"):
        self.seed = int(seed)
        self.backend = AerSimulator(method=method)

    def prepare(self, circuit: QuantumCircuit, optimization_level: int = 1) -> QuantumCircuit:
        return transpile(circuit, self.backend, optimization_level=optimization_level,
                         seed_transpiler=self.seed)

    def run(self, circuit: QuantumCircuit, shots: int) -> Dict[str, int]:
        job = self.backend.run(circuit, shots=int(shots), seed_simulator=self.seed)
        return job.result().get_counts()


@dataclass
class QAOAConfig:
    layers: int = 2
    shots: int = 2048                    # shots per optimiser evaluation
    final_shots: int = 8192              # shots for the final sampling at the optimal angles
    max_iterations: int = 100            # COBYLA iterations per restart
    restarts: int = 2
    seed: int = 7
    cvar_alpha: float = 1.0              # 1.0 = plain expected energy; <1 = CVaR objective
    # syndrome-decoder options
    lam: float = 1.0                     # error-weight coefficient
    penalty: Optional[float] = None      # None -> lam * (rank_GF2(H) + 1)
    selection: str = "projected"         # "projected" | "raw": energy used to rank measured candidates
    prefer_syndrome_consistent: bool = True
    skip_zero_syndrome: bool = False     # True: d == 0 -> e = 0 without running any circuit
    top_k: int = 10
    max_qubits: int = 24
    optimization_level: int = 1


@dataclass
class QAOARun:
    counts: Dict[str, int]
    optimal_gammas: List[float]
    optimal_betas: List[float]
    final_objective: float
    evaluations: int
    circuit_depth: int
    gate_counts: Dict[str, int]
    num_qubits: int
    layers: int
    shots_per_evaluation: int
    final_shots: int
    seed: int
    backend_name: str
    is_hardware: bool
    execution_time_s: float
    history: List[Dict[str, Any]] = field(default_factory=list)


def _counts_to_matrix(counts: Dict[str, int], N: int) -> Tuple[np.ndarray, np.ndarray]:
    """Qiskit key (qubit 0 rightmost) -> rows x_0..x_{N-1}; returns (X, shot_counts)."""
    keys = list(counts.keys())
    X = np.array([[int(c) for c in k.replace(" ", "")[::-1][:N]] for k in keys], dtype=np.int8)
    return X, np.array([counts[k] for k in keys], dtype=float)


def _objective(qubo: QUBOProblem, counts: Dict[str, int], alpha: float) -> float:
    X, w = _counts_to_matrix(counts, qubo.num_vars)
    E = qubo_energies_batch(qubo, X)
    order = np.argsort(E)
    E, w = E[order], w[order]
    if alpha >= 1.0:
        return float(np.sum(E * w) / np.sum(w))
    budget = alpha * np.sum(w)
    taken = np.minimum(w, np.maximum(0.0, budget - (np.cumsum(w) - w)))
    return float(np.sum(E * taken) / np.sum(taken))


def run_qaoa_on_qubo(qubo: QUBOProblem, cfg: Optional[QAOAConfig] = None,
                     executor: Optional[Any] = None) -> QAOARun:
    """Generic QAOA: build circuit from the QUBO, tune (gamma, beta) with COBYLA, sample at the optimum."""
    cfg = cfg or QAOAConfig()
    t0 = time.perf_counter()
    N = qubo.num_vars
    if N > cfg.max_qubits:
        raise ValueError(f"QUBO needs {N} qubits > max_qubits={cfg.max_qubits}")
    executor = executor or AerExecutor(seed=cfg.seed)

    ising = qubo_to_ising(qubo)
    scale = max(float(np.max(np.abs(ising.h))) if N else 0.0,
                max((abs(v) for v in ising.J.values()), default=0.0), 1e-9)
    circuit, gamma_vec, beta_vec = build_qaoa_circuit(ising, cfg.layers, scale=scale)
    compiled = executor.prepare(circuit, cfg.optimization_level) if hasattr(executor, "prepare") else circuit

    history: List[Dict[str, Any]] = []
    evals = {"n": 0}

    def bind(theta: np.ndarray) -> QuantumCircuit:
        mapping = {}
        for l in range(cfg.layers):
            mapping[gamma_vec[l]] = float(theta[l])
            mapping[beta_vec[l]] = float(theta[cfg.layers + l])
        return compiled.assign_parameters(mapping)

    def cost(theta: np.ndarray) -> float:
        counts = executor.run(bind(theta), cfg.shots)
        val = _objective(qubo, counts, cfg.cvar_alpha)
        evals["n"] += 1
        history.append({"evaluation": evals["n"], "objective": round(val, 5),
                        "gammas": [round(float(g), 4) for g in theta[:cfg.layers]],
                        "betas": [round(float(b), 4) for b in theta[cfg.layers:]]})
        return val

    rng = np.random.default_rng(cfg.seed)
    best_theta, best_val = None, float("inf")
    for r in range(max(1, cfg.restarts)):
        ramp = (np.arange(cfg.layers) + 0.5) / cfg.layers          # linear-ramp start (annealing-inspired)
        theta0 = np.concatenate([0.8 * ramp, 0.8 * (1.0 - ramp)])
        if r > 0:
            theta0 = theta0 + rng.normal(0.0, 0.3, size=theta0.shape)
        res = minimize(cost, theta0, method="COBYLA",
                       options={"maxiter": cfg.max_iterations, "rhobeg": 0.3})
        if res.fun < best_val:
            best_val, best_theta = float(res.fun), np.array(res.x, dtype=float)

    final_counts = executor.run(bind(best_theta), cfg.final_shots)
    return QAOARun(
        counts=dict(final_counts), optimal_gammas=[float(g) for g in best_theta[:cfg.layers]],
        optimal_betas=[float(b) for b in best_theta[cfg.layers:]], final_objective=best_val,
        evaluations=evals["n"], circuit_depth=int(compiled.depth()),
        gate_counts={str(k): int(v) for k, v in compiled.count_ops().items()},
        num_qubits=N, layers=cfg.layers, shots_per_evaluation=cfg.shots, final_shots=cfg.final_shots,
        seed=cfg.seed, backend_name=getattr(executor, "name", "unknown"),
        is_hardware=bool(getattr(executor, "is_hardware", False)),
        execution_time_s=time.perf_counter() - t0, history=history)


# =========================================================================================
# 5. Syndrome-decoding QUBO and QAOA decoder
# =========================================================================================

@dataclass
class SyndromeQUBO(QUBOProblem):
    H: np.ndarray
    s: np.ndarray
    lam: float
    penalty: float
    n_error_vars: int
    aux_layout: List[List[int]]          # per check j: variable indices of its aux bits (LSB first)

    @property
    def num_aux(self) -> int:
        return self.num_vars - self.n_error_vars


def build_syndrome_qubo(H: np.ndarray, s: np.ndarray, lam: float = 1.0,
                        penalty: Optional[float] = None) -> SyndromeQUBO:
    H = (np.asarray(H, dtype=int) % 2)
    s = (np.asarray(s, dtype=int) % 2)
    m, n = H.shape
    if s.shape != (m,):
        raise ValueError(f"syndrome must have length {m}, got shape {s.shape}")
    if lam <= 0:
        raise ValueError("lam must be > 0")

    A = float(penalty) if penalty is not None else lam * (gf2_rank(H) + 1)

    aux_layout: List[List[int]] = []
    next_idx = n
    for j in range(m):
        w = int(H[j].sum())
        if w == 0 and s[j] == 1:
            raise ValueError(f"check {j} is empty but syndrome bit is 1: no solution exists")
        K = (w - int(s[j])) // 2
        n_bits = K.bit_length()
        aux_layout.append(list(range(next_idx, next_idx + n_bits)))
        next_idx += n_bits

    N = next_idx
    Q = np.zeros((N, N), dtype=float)
    offset = 0.0
    for i in range(n):
        Q[i, i] += lam
    for j in range(m):
        coef: Dict[int, float] = {int(i): 1.0 for i in np.flatnonzero(H[j])}
        for b, v in enumerate(aux_layout[j]):
            coef[v] = -2.0 * (2 ** b)
        c = -float(s[j])
        offset += A * c * c
        items = sorted(coef.items())
        for a_idx, (u, cu) in enumerate(items):
            Q[u, u] += A * (cu * cu + 2.0 * c * cu)
            for v, cv in items[a_idx + 1:]:
                Q[u, v] += A * 2.0 * cu * cv
    return SyndromeQUBO(Q=Q, offset=offset, H=H, s=s, lam=float(lam), penalty=A,
                        n_error_vars=n, aux_layout=aux_layout)


def projected_energy(qubo: SyndromeQUBO, e: np.ndarray) -> float:
    """Energy of an error vector with the best representable auxiliary values (classical post-processing)."""
    e = np.asarray(e, dtype=int)
    total = qubo.lam * float(e.sum())
    for j in range(qubo.H.shape[0]):
        val = int(qubo.H[j] @ e) - int(qubo.s[j])
        k_max = 2 ** len(qubo.aux_layout[j])
        total += qubo.penalty * min((val - 2 * k) ** 2 for k in range(k_max))
    return total


@dataclass
class DecoderResult:
    error_estimate: List[int]
    syndrome_consistent: bool
    weight: int
    energy_raw: Optional[float]
    energy_projected: float
    executed_quantum: bool
    backend_name: str
    is_hardware: bool
    num_qubits: int
    num_error_vars: int
    num_aux_vars: int
    penalty: float
    layers: int
    shots_per_evaluation: int
    final_shots: int
    optimizer_evaluations: int
    circuit_depth: int
    gate_counts: Dict[str, int]
    optimal_gammas: List[float]
    optimal_betas: List[float]
    final_objective: Optional[float]
    execution_time_s: float
    seed: int
    candidates: List[Dict[str, Any]] = field(default_factory=list)
    convergence_history: List[Dict[str, Any]] = field(default_factory=list)
    counts_top: Dict[str, int] = field(default_factory=dict)

    def to_dict(self) -> Dict[str, Any]:
        return dict(self.__dict__)


def decode_syndrome_qaoa(H: np.ndarray, s: np.ndarray, config: Optional[QAOAConfig] = None,
                         executor: Optional[Any] = None) -> DecoderResult:
    """
    Decode syndrome `s` for parity-check matrix `H` with QAOA.
    Inputs are public information only.  The decoded error vector comes from circuit measurements.
    """
    cfg = config or QAOAConfig()
    H = (np.asarray(H, dtype=int) % 2)
    s = (np.asarray(s, dtype=int) % 2)
    n = H.shape[1]
    t_start = time.perf_counter()
    executor = executor or AerExecutor(seed=cfg.seed)

    qubo = build_syndrome_qubo(H, s, lam=cfg.lam, penalty=cfg.penalty)
    N = qubo.num_vars
    base = dict(backend_name=getattr(executor, "name", "unknown"),
                is_hardware=bool(getattr(executor, "is_hardware", False)),
                num_qubits=N, num_error_vars=n, num_aux_vars=qubo.num_aux,
                penalty=qubo.penalty, layers=cfg.layers, shots_per_evaluation=cfg.shots,
                final_shots=cfg.final_shots, seed=cfg.seed)

    if cfg.skip_zero_syndrome and not s.any():
        e0 = np.zeros(n, dtype=int)
        return DecoderResult(error_estimate=e0.tolist(), syndrome_consistent=True, weight=0,
                             energy_raw=None, energy_projected=projected_energy(qubo, e0),
                             executed_quantum=False, optimizer_evaluations=0, circuit_depth=0,
                             gate_counts={}, optimal_gammas=[], optimal_betas=[], final_objective=None,
                             execution_time_s=time.perf_counter() - t_start, **base)

    run = run_qaoa_on_qubo(qubo, cfg, executor)
    total_shots = float(sum(run.counts.values()))

    # aggregate measured bitstrings by their error-vector part e = (x_0..x_{n-1})
    X, w = _counts_to_matrix(run.counts, N)
    E_raw = qubo_energies_batch(qubo, X)
    agg: Dict[Tuple[int, ...], Dict[str, float]] = {}
    for row, cnt, er in zip(X, w, E_raw):
        key = tuple(int(b) for b in row[:n])
        slot = agg.setdefault(key, {"shots": 0.0, "energy_raw": float("inf")})
        slot["shots"] += cnt
        slot["energy_raw"] = min(slot["energy_raw"], float(er))

    cands: List[Dict[str, Any]] = []
    for key, info in agg.items():
        e = np.array(key, dtype=int)
        cands.append({
            "error_vector": list(key), "weight": int(e.sum()),
            "syndrome_consistent": bool(np.array_equal(syndrome(H, e), s)),
            "shots": int(info["shots"]), "probability": info["shots"] / total_shots,
            "energy_raw": info["energy_raw"], "energy_projected": projected_energy(qubo, e),
        })
    rank_key = "energy_projected" if cfg.selection == "projected" else "energy_raw"
    pool = cands
    if cfg.prefer_syndrome_consistent and any(c["syndrome_consistent"] for c in cands):
        pool = [c for c in cands if c["syndrome_consistent"]]
    best = min(pool, key=lambda c: (c[rank_key], c["weight"], -c["shots"]))
    cands.sort(key=lambda c: (c[rank_key], c["weight"], -c["shots"]))
    top_counts = dict(sorted(run.counts.items(), key=lambda kv: kv[1], reverse=True)[:32])

    return DecoderResult(
        error_estimate=best["error_vector"], syndrome_consistent=best["syndrome_consistent"],
        weight=best["weight"], energy_raw=best["energy_raw"], energy_projected=best["energy_projected"],
        executed_quantum=True, optimizer_evaluations=run.evaluations, circuit_depth=run.circuit_depth,
        gate_counts=run.gate_counts, optimal_gammas=run.optimal_gammas, optimal_betas=run.optimal_betas,
        final_objective=run.final_objective, execution_time_s=time.perf_counter() - t_start,
        candidates=cands[:cfg.top_k], convergence_history=run.history, counts_top=top_counts, **base)


# =========================================================================================
# 6. PHASE 1: one-hot configuration-selection QUBO (3 parameters x 3 choices = 9 binary variables)
# =========================================================================================

DEFAULT_SIZES: Tuple[int, ...] = (3, 3, 3)


def _group_offsets(sizes: Sequence[int]) -> List[int]:
    return [int(v) for v in np.concatenate([[0], np.cumsum(sizes)[:-1]])]


def config_to_bits(cfg: Sequence[int], sizes: Sequence[int] = DEFAULT_SIZES) -> np.ndarray:
    """(a, b, c) -> one-hot bit vector of length sum(sizes); bit index of x[p, v] is offset_p + v."""
    bits = np.zeros(int(sum(sizes)), dtype=np.int8)
    for p, off in enumerate(_group_offsets(sizes)):
        bits[off + int(cfg[p])] = 1
    return bits


def bits_to_config(bits: Sequence[int], sizes: Sequence[int] = DEFAULT_SIZES) -> Optional[Tuple[int, ...]]:
    """Inverse of config_to_bits.  Returns None unless every group has exactly one bit set."""
    out = []
    for p, off in enumerate(_group_offsets(sizes)):
        ones = [v for v in range(sizes[p]) if int(bits[off + v]) == 1]
        if len(ones) != 1:
            return None
        out.append(ones[0])
    return tuple(out)


@dataclass
class ConfigSelectionQUBO(QUBOProblem):
    sizes: Tuple[int, ...]
    cost_table: Dict[Tuple[int, ...], float]          # raw physical objective per configuration
    cost_min: float
    cost_span: float                                  # normalised cost = (raw - cost_min) / cost_span
    fitted_normalised: Dict[Tuple[int, ...], float]   # what the QUBO assigns to each valid configuration
    fit_rms_residual: float                           # in normalised units
    fit_max_abs_residual: float
    model_rank: int                                   # rank of the pairwise feature matrix
    penalty: float                                    # one-hot penalty weight P
    true_best_config: Tuple[int, ...]
    qubo_best_config: Tuple[int, ...]                 # best valid configuration according to the QUBO

    @property
    def surrogate_preserves_optimum(self) -> bool:
        return self.true_best_config == self.qubo_best_config


def build_config_selection_qubo(cost_table: Dict[Tuple[int, ...], float],
                                sizes: Sequence[int] = DEFAULT_SIZES,
                                margin: float = 0.02) -> ConfigSelectionQUBO:
    """
    cost_table[(a, b, c)] = physical objective of configuration (a, b, c)  (lower is better).
    Steps: normalise -> least-squares pairwise model on the one-hot features -> add calibrated one-hot penalty.
    """
    sizes = tuple(int(s) for s in sizes)
    P = len(sizes)
    offs = _group_offsets(sizes)
    N = int(sum(sizes))
    configs = list(itertools.product(*[range(k) for k in sizes]))
    missing = [c for c in configs if c not in cost_table]
    if missing:
        raise ValueError(f"cost_table is missing {len(missing)} configurations, e.g. {missing[0]}")

    y_raw = np.array([float(cost_table[c]) for c in configs])
    cmin = float(y_raw.min())
    span = float(y_raw.max() - cmin) or 1.0
    y = (y_raw - cmin) / span

    pair_vars = [(offs[p] + a, offs[q] + b)
                 for p in range(P) for q in range(p + 1, P)
                 for a in range(sizes[p]) for b in range(sizes[q])]
    F = np.zeros((len(configs), 1 + N + len(pair_vars)))
    for r, c in enumerate(configs):
        x = config_to_bits(c, sizes).astype(float)
        F[r, 0] = 1.0
        F[r, 1:1 + N] = x
        for k, (i, j) in enumerate(pair_vars):
            F[r, 1 + N + k] = x[i] * x[j]
    coef = np.linalg.lstsq(F, y, rcond=None)[0]               # minimum-norm least-squares solution
    fitted = F @ coef
    resid = y - fitted
    rank = int(np.linalg.matrix_rank(F))

    Q0 = np.zeros((N, N))
    for i in range(N):
        Q0[i, i] = coef[1 + i]
    for k, (i, j) in enumerate(pair_vars):
        Q0[i, j] = coef[1 + N + k]                              # i < j by construction
    offset0 = float(coef[0])

    # --- one-hot penalty calibration by exhaustive enumeration of all 2^N states -----------------
    X = all_bitstrings(N).astype(float)
    E0 = np.einsum("ki,ij,kj->k", X, Q0, X) + offset0
    V = np.zeros(len(X))
    for p in range(P):
        V += (X[:, offs[p]:offs[p] + sizes[p]].sum(axis=1) - 1.0) ** 2
    feasible = V == 0
    target = float(E0[feasible].min()) + margin
    need = (target - E0[~feasible]) / V[~feasible]
    penalty = max(float(need.max()), 0.0) * 1.05 + 0.05         # every infeasible state ends >= target

    Q = Q0.copy()
    offset = offset0
    for p in range(P):
        idx = list(range(offs[p], offs[p] + sizes[p]))
        for a_pos, i in enumerate(idx):
            Q[i, i] += -penalty                                 # (sum x - 1)^2 = -sum x + 2 sum_{i<j} x_i x_j + 1
            for j in idx[a_pos + 1:]:
                Q[i, j] += 2.0 * penalty
        offset += penalty

    fitted_map = {c: float(f) for c, f in zip(configs, fitted)}
    true_best = configs[int(np.argmin(y_raw))]
    qubo_best = configs[int(np.argmin(fitted))]
    return ConfigSelectionQUBO(
        Q=Q, offset=offset, sizes=sizes, cost_table=dict(cost_table), cost_min=cmin, cost_span=span,
        fitted_normalised=fitted_map, fit_rms_residual=float(np.sqrt(np.mean(resid ** 2))),
        fit_max_abs_residual=float(np.max(np.abs(resid))), model_rank=rank, penalty=float(penalty),
        true_best_config=true_best, qubo_best_config=qubo_best)


@dataclass
class ConfigSelectionResult:
    success: bool                                     # at least one measured bitstring was a valid configuration
    selected_config: Optional[Tuple[int, ...]]        # lowest QUBO energy among measured valid bitstrings
    modal_config: Optional[Tuple[int, ...]]           # most frequently measured valid bitstring
    selected_qubo_energy: Optional[float]
    probability_valid: float                          # fraction of shots that were valid one-hot states
    probability_selected: float
    probability_modal: float
    probability_on_qubo_optimum: float
    uniform_probability_per_state: float              # 2^-N: what a sampler ignoring the circuit would give
    num_qubits: int
    num_valid_states: int
    layers: int
    shots_per_evaluation: int
    final_shots: int
    optimizer_evaluations: int
    circuit_depth: int
    gate_counts: Dict[str, int]
    optimal_gammas: List[float]
    optimal_betas: List[float]
    final_objective: float
    execution_time_s: float
    backend_name: str
    is_hardware: bool
    seed: int
    candidates: List[Dict[str, Any]] = field(default_factory=list)
    convergence_history: List[Dict[str, Any]] = field(default_factory=list)

    def to_dict(self) -> Dict[str, Any]:
        return dict(self.__dict__)


def solve_config_selection_qaoa(qubo: ConfigSelectionQUBO, config: Optional[QAOAConfig] = None,
                                executor: Optional[Any] = None, top_k: int = 15) -> ConfigSelectionResult:
    """
    Run QAOA on the one-hot QUBO.  Candidates are measured bitstrings; a candidate is usable only if it is a
    valid one-hot state.  The physical cost table is NOT consulted here (no table look-up of the answer).
    If no measured bitstring is valid, success=False and nothing is substituted.
    """
    cfg = config or QAOAConfig()
    run = run_qaoa_on_qubo(qubo, cfg, executor)
    N = qubo.num_vars
    X, w = _counts_to_matrix(run.counts, N)
    E = qubo_energies_batch(qubo, X)
    total = float(w.sum())

    rows: List[Dict[str, Any]] = []
    for bits, cnt, en in zip(X, w, E):
        cfg_t = bits_to_config(bits, qubo.sizes)
        rows.append({"bitstring": "".join(str(int(b)) for b in bits), "config": cfg_t,
                     "valid": cfg_t is not None, "shots": int(cnt), "probability": float(cnt) / total,
                     "qubo_energy": float(en)})
    valid = [r for r in rows if r["valid"]]
    rows.sort(key=lambda r: (r["qubo_energy"], -r["shots"]))

    selected = modal = None
    if valid:
        selected = min(valid, key=lambda r: (r["qubo_energy"], -r["shots"]))
        modal = max(valid, key=lambda r: (r["shots"], -r["qubo_energy"]))
    opt_bits = "".join(str(int(b)) for b in config_to_bits(qubo.qubo_best_config, qubo.sizes))
    p_opt = sum(r["probability"] for r in rows if r["bitstring"] == opt_bits)

    return ConfigSelectionResult(
        success=bool(valid), selected_config=selected["config"] if selected else None,
        modal_config=modal["config"] if modal else None,
        selected_qubo_energy=selected["qubo_energy"] if selected else None,
        probability_valid=float(sum(r["probability"] for r in valid)),
        probability_selected=selected["probability"] if selected else 0.0,
        probability_modal=modal["probability"] if modal else 0.0,
        probability_on_qubo_optimum=float(p_opt), uniform_probability_per_state=2.0 ** (-N),
        num_qubits=N, num_valid_states=int(np.prod(qubo.sizes)), layers=run.layers,
        shots_per_evaluation=run.shots_per_evaluation, final_shots=run.final_shots,
        optimizer_evaluations=run.evaluations, circuit_depth=run.circuit_depth, gate_counts=run.gate_counts,
        optimal_gammas=run.optimal_gammas, optimal_betas=run.optimal_betas,
        final_objective=run.final_objective, execution_time_s=run.execution_time_s,
        backend_name=run.backend_name, is_hardware=run.is_hardware, seed=run.seed,
        candidates=rows[:top_k], convergence_history=run.history)


if __name__ == "__main__":
    # tiny self-check: Hamming(7,4), one flipped bit, decoded from the syndrome alone
    H = hamming_parity_check_matrix(3)
    e_true = np.zeros(7, dtype=int)
    e_true[4] = 1
    res = decode_syndrome_qaoa(H, syndrome(H, e_true),
                               QAOAConfig(layers=2, shots=1024, final_shots=4096, max_iterations=60, restarts=1))
    print("qubits:", res.num_qubits, "| decoded:", res.error_estimate, "| expected:", e_true.tolist(),
          "| backend:", res.backend_name, "| hardware:", res.is_hardware)
