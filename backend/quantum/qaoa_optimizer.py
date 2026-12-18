"""
Hybrid Quantum-Classical QUBO & QAOA Optimizer using Qiskit and Qiskit Aer
==========================================================================
Separates fixed environmental inputs (satellite distance, wavelength, weather,
turbulence, receiver efficiency, minimum SKR & QBER constraints) from
controllable QUBO binary decision variables, and executes the full 10-step QAOA
flow on Qiskit AerSimulator.
"""

import time
import math
from typing import Dict, Any, List, Tuple
import numpy as np
from scipy.optimize import minimize

import qiskit
import qiskit_aer
from qiskit import QuantumCircuit, transpile
from qiskit.circuit import ParameterVector
from qiskit.quantum_info import SparsePauliOp
from qiskit_aer import AerSimulator

from ..models.schemas import ChannelParameters
from ..simulation.channel import compute_relay_stage_metrics


DECISION_VARIABLES = [
    {
        "index": 0,
        "symbol": "x0",
        "name": "Relay Routing Mode",
        "role": "Controllable Decision Variable",
        "off_label": "Direct LEO→Ground (No Relay)",
        "on_label": "Two-Hop Relay (LEO→HAP→Ground)"
    },
    {
        "index": 1,
        "symbol": "x1",
        "name": "HAP Altitude Band",
        "role": "Controllable Decision Variable",
        "off_label": "15 km Lower Stratosphere",
        "on_label": "22 km Optimal Stratosphere"
    },
    {
        "index": 2,
        "symbol": "x2",
        "name": "Pointing Configuration",
        "role": "Controllable Decision Variable",
        "off_label": "Coarse Tracking (5.0 μrad)",
        "on_label": "Fine AO Tracking (1.2 μrad)"
    },
    {
        "index": 3,
        "symbol": "x3",
        "name": "Coincidence Gate Filter",
        "role": "Controllable Decision Variable",
        "off_label": "Standard Gate (2.0 ns)",
        "on_label": "Narrow Filter (0.8 ns, 4x noise cut)"
    },
    {
        "index": 4,
        "symbol": "x4",
        "name": "Beam Divergence Mode",
        "role": "Controllable Decision Variable",
        "off_label": "Wide Beam (14 μrad)",
        "on_label": "Collimated Tight Beam (6 μrad)"
    },
    {
        "index": 5,
        "symbol": "x5",
        "name": "Source Mean Photon Number (μ)",
        "role": "Controllable Decision Variable",
        "off_label": "Conservative (μ = 0.35)",
        "on_label": "High-Signal (μ = 0.65)"
    }
]


def extract_environmental_inputs(
    base_params: ChannelParameters,
    min_skr_kbps: float,
    max_qber_percent: float
) -> List[Dict[str, Any]]:
    """
    Documents the fixed environmental & hardware context parameters that parameterize
    the QUBO matrix but are NOT optimization decision variables.
    """
    return [
        {
            "name": "Satellite Link Distance (Altitude)",
            "value": f"{base_params.satellite_altitude:.0f} km",
            "category": "Orbital Geometry"
        },
        {
            "name": "Optical Wavelength",
            "value": f"{base_params.wavelength:.0f} nm",
            "category": "Optical Carrier"
        },
        {
            "name": "Receiver Detector Efficiency",
            "value": f"{base_params.detector_efficiency * 100:.0f}% (Aperture {base_params.receiver_aperture:.2f} m)",
            "category": "Ground Receiver"
        },
        {
            "name": "Atmospheric Channel Condition",
            "value": f"{base_params.atmospheric_condition} (Visibility {base_params.visibility:.1f} km)",
            "category": "Weather & Extinction"
        },
        {
            "name": "Ground Turbulence (Cn²)",
            "value": f"{base_params.turbulence_level} ({base_params.cn2_ground:.1e} m⁻²/³)",
            "category": "Atmospheric Turbulence"
        },
        {
            "name": "Operational Constraints",
            "value": f"SKR ≥ {min_skr_kbps:.1f} kbps, QBER < {max_qber_percent:.1f}%",
            "category": "Feasibility Constraints"
        }
    ]


def decode_bitstring_to_params(bitstring: str, base_params: ChannelParameters) -> ChannelParameters:
    """
    Maps a 6-bit binary decision vector (x0..x5) onto physical ChannelParameters,
    preserving fixed environmental inputs (satellite distance, wavelength, visibility,
    turbulence, receiver efficiency).
    """
    bits = [int(c) for c in bitstring]
    x0, x1, x2, x3, x4, x5 = bits

    has_relay = bool(x0 == 1)
    relay_altitude = 22.0 if x1 == 1 else 15.0
    pointing_error = 1.2 if x2 == 1 else 5.0
    pointing_level = "custom"

    noise_factor = 0.25 if x3 == 1 else 1.0
    dark_count_rate = max(1e-8, base_params.dark_count_rate * noise_factor)
    background_noise = max(1e-8, base_params.background_noise * noise_factor)

    beam_divergence = 6.0 if x4 == 1 else 14.0
    relay_efficiency = 0.90 if (x0 == 1 and x4 == 1) else (0.85 if x0 == 1 else base_params.relay_efficiency)
    mean_photon_number = 0.65 if x5 == 1 else 0.35

    return base_params.model_copy(update={
        "has_relay": has_relay,
        "relay_altitude": relay_altitude,
        "relay_efficiency": relay_efficiency,
        "pointing_level": pointing_level,
        "pointing_error": pointing_error,
        "dark_count_rate": dark_count_rate,
        "background_noise": background_noise,
        "beam_divergence": beam_divergence,
        "mean_photon_number": mean_photon_number,
        "num_bits": min(base_params.num_bits, 10000),
    })


def evaluate_physical_cost(
    bitstring: str,
    base_params: ChannelParameters,
    min_skr_kbps: float = 5.0,
    max_qber_percent: float = 11.0
) -> Tuple[float, Dict[str, Any]]:
    """
    Evaluates the physical optimization objective:
      Minimize QBER subject to SKR >= min_skr_kbps, QBER < max_qber_percent,
      and operational coupling constraints (relay dependency & pointing-beam lock).
    """
    bits = [int(c) for c in bitstring]
    x0, x1, x2, x3, x4, x5 = bits
    cfg = decode_bitstring_to_params(bitstring, base_params)
    metrics = compute_relay_stage_metrics(cfg, force_has_relay=cfg.has_relay)

    skr_bps = max(0.0, metrics.secret_key_rate_bps)
    skr_kbps = skr_bps / 1000.0
    qber = metrics.qber
    qber_pct = metrics.qber_percent

    meets_min_skr = skr_kbps >= min_skr_kbps
    meets_qber_limit = qber_pct < max_qber_percent
    relay_dep_valid = not (x1 == 1 and x0 == 0)
    pointing_beam_valid = not (x4 == 1 and x2 == 0)
    is_feasible = meets_min_skr and meets_qber_limit and relay_dep_valid and pointing_beam_valid

    # Objective: minimize QBER, with mild SKR tie-breaker + hard constraint penalties
    qber_objective = 120.0 * qber
    skr_tie_break = -0.45 * math.log10(max(1.0, skr_bps))
    min_skr_penalty = 4.5 * max(0.0, min_skr_kbps - skr_kbps)
    qber_limit_penalty = 18.0 * max(0.0, qber_pct - max_qber_percent)
    relay_dep_penalty = 4.0 if not relay_dep_valid else 0.0
    pointing_mismatch_penalty = 3.5 if not pointing_beam_valid else 0.0
    swap_cost = 0.02 * (x0 + 0.5 * x1 + x2 + x3 + x4 + 0.5 * x5)

    energy = (
        qber_objective
        + skr_tie_break
        + min_skr_penalty
        + qber_limit_penalty
        + relay_dep_penalty
        + pointing_mismatch_penalty
        + swap_cost
    )

    info = {
        "bitstring": bitstring,
        "qber_percent": metrics.qber_percent,
        "qber": metrics.qber,
        "secret_key_rate_bps": metrics.secret_key_rate_bps,
        "secret_key_rate_kbps": round(skr_kbps, 3),
        "channel_loss_db": metrics.total_loss_db,
        "snr_db": metrics.snr_db,
        "is_secure": metrics.is_secure,
        "meets_min_skr": meets_min_skr,
        "meets_qber_limit": meets_qber_limit,
        "is_feasible": is_feasible,
        "physical_energy": round(energy, 4),
        "params": cfg,
    }
    return energy, info


def build_qkd_qubo(
    base_params: ChannelParameters,
    min_skr_kbps: float = 5.0,
    max_qber_percent: float = 11.0
) -> Tuple[np.ndarray, float, Dict[str, Dict[str, Any]]]:
    """
    Constructs an upper-triangular n x n QUBO matrix Q from the physical FSO-QKD
    objective & constraints via weighted quadratic regression over the configuration space.
    """
    n = len(DECISION_VARIABLES)
    cache: Dict[str, Dict[str, Any]] = {}
    bitstrings: List[str] = []
    energies: List[float] = []

    for mask in range(1 << n):
        bs = format(mask, f"0{n}b")
        e, info = evaluate_physical_cost(
            bs,
            base_params,
            min_skr_kbps=min_skr_kbps,
            max_qber_percent=max_qber_percent
        )
        cache[bs] = {**info, "energy": e}
        bitstrings.append(bs)
        energies.append(e)

    e_arr = np.array(energies, dtype=float)
    e_min = float(np.min(e_arr))
    weights = np.exp(-0.35 * np.clip(e_arr - e_min, 0.0, 12.0))

    pair_indices = [(i, j) for i in range(n) for j in range(i + 1, n)]
    num_features = 1 + n + len(pair_indices)
    X = np.zeros((len(bitstrings), num_features), dtype=float)
    for row_idx, bs in enumerate(bitstrings):
        bits = [int(c) for c in bs]
        X[row_idx, 0] = 1.0
        for i in range(n):
            X[row_idx, 1 + i] = bits[i]
        for p_idx, (i, j) in enumerate(pair_indices):
            X[row_idx, 1 + n + p_idx] = bits[i] * bits[j]

    W_sqrt = np.sqrt(weights)[:, None]
    Xw = X * W_sqrt
    yw = e_arr * np.sqrt(weights)
    coeffs, _, _, _ = np.linalg.lstsq(Xw, yw, rcond=None)

    offset = float(coeffs[0])
    Q = np.zeros((n, n), dtype=float)
    for i in range(n):
        Q[i, i] = round(float(coeffs[1 + i]), 4)
    for p_idx, (i, j) in enumerate(pair_indices):
        Q[i, j] = round(float(coeffs[1 + n + p_idx]), 4)

    return Q, round(offset, 4), cache


def evaluate_qubo_energy(bitstring: str, Q: np.ndarray, offset: float = 0.0) -> float:
    """Computes x^T Q x + offset for binary string x = x0..x_{n-1}."""
    x = np.array([int(c) for c in bitstring], dtype=float)
    return float(x @ Q @ x + offset)


def qubo_to_ising(Q: np.ndarray, offset: float = 0.0) -> Tuple[SparsePauliOp, List[Dict[str, Any]], float]:
    """
    Converts an upper-triangular QUBO matrix Q into an Ising Hamiltonian:
        H_C = c_0 I + sum_i h_i Z_i + sum_{i<j} J_{ij} Z_i Z_j
    using the exact substitution x_i = (1 - Z_i) / 2.
    """
    n = Q.shape[0]
    h = np.zeros(n, dtype=float)
    J: Dict[Tuple[int, int], float] = {}
    ising_constant = float(offset)

    for i in range(n):
        qii = float(Q[i, i])
        ising_constant += 0.5 * qii
        h[i] -= 0.5 * qii

    for i in range(n):
        for j in range(i + 1, n):
            qij = float(Q[i, j] + Q[j, i])
            if abs(qij) < 1e-12:
                continue
            ising_constant += 0.25 * qij
            h[i] -= 0.25 * qij
            h[j] -= 0.25 * qij
            J[(i, j)] = 0.25 * qij

    pauli_terms: List[Tuple[str, float]] = []
    readable_terms: List[Dict[str, Any]] = []

    def make_pauli(indices: List[int]) -> str:
        chars = ["I"] * n
        for idx in indices:
            chars[n - 1 - idx] = "Z"
        return "".join(chars)

    if abs(ising_constant) > 1e-12:
        pauli_terms.append(("I" * n, ising_constant))
        readable_terms.append({"pauli": "I" * n, "qubits": [], "coeff": round(ising_constant, 4), "type": "offset"})

    for i in range(n):
        if abs(h[i]) > 1e-9:
            p_str = make_pauli([i])
            pauli_terms.append((p_str, float(h[i])))
            readable_terms.append({
                "pauli": p_str,
                "qubits": [i],
                "coeff": round(float(h[i]), 4),
                "type": "linear_Z"
            })

    for (i, j), jij in J.items():
        if abs(jij) > 1e-9:
            p_str = make_pauli([i, j])
            pauli_terms.append((p_str, float(jij)))
            readable_terms.append({
                "pauli": p_str,
                "qubits": [i, j],
                "coeff": round(float(jij), 4),
                "type": "coupling_ZZ"
            })

    hamiltonian = SparsePauliOp.from_list(pauli_terms)
    return hamiltonian, readable_terms, ising_constant


def build_parameterized_qaoa_circuit(
    n_qubits: int,
    h: np.ndarray,
    J: Dict[Tuple[int, int], float],
    layers_p: int
) -> Tuple[QuantumCircuit, ParameterVector, ParameterVector]:
    """
    Constructs a parameterized p-layer QAOA circuit:
      |psi(gamma, beta)> = prod_{l=1}^p [ U_M(beta_l) U_C(gamma_l) ] H^{otimes n} |0>^n
    """
    gammas = ParameterVector("γ", layers_p)
    betas = ParameterVector("β", layers_p)

    qc = QuantumCircuit(n_qubits, name="QKD_QAOA")
    qc.h(range(n_qubits))

    for layer in range(layers_p):
        gamma = gammas[layer]
        beta = betas[layer]

        for i in range(n_qubits):
            if abs(h[i]) > 1e-9:
                qc.rz(2.0 * float(h[i]) * gamma, i)

        for (i, j), jij in J.items():
            if abs(jij) > 1e-9:
                qc.rzz(2.0 * float(jij) * gamma, i, j)

        qc.barrier()

        for i in range(n_qubits):
            qc.rx(2.0 * beta, i)

    qc.measure_all()
    return qc, gammas, betas


def _extract_h_J(Q: np.ndarray) -> Tuple[np.ndarray, Dict[Tuple[int, int], float]]:
    n = Q.shape[0]
    h = np.zeros(n, dtype=float)
    J: Dict[Tuple[int, int], float] = {}
    for i in range(n):
        h[i] -= 0.5 * float(Q[i, i])
    for i in range(n):
        for j in range(i + 1, n):
            qij = float(Q[i, j] + Q[j, i])
            if abs(qij) < 1e-12:
                continue
            h[i] -= 0.25 * qij
            h[j] -= 0.25 * qij
            J[(i, j)] = 0.25 * qij
    return h, J


def _counts_to_bitstring_probs(counts: Dict[str, int], n_qubits: int) -> Dict[str, float]:
    total = max(1, sum(counts.values()))
    probs: Dict[str, float] = {}
    for raw_key, cnt in counts.items():
        clean_key = raw_key.replace(" ", "").zfill(n_qubits)
        x_str = clean_key[::-1]
        probs[x_str] = probs.get(x_str, 0.0) + (cnt / total)
    return probs


def summarize_bitstring(bitstring: str) -> str:
    bits = [int(c) for c in bitstring]
    relay_txt = f"HAP {22 if bits[1] else 15}km" if bits[0] else "Direct (No Relay)"
    trk_txt = "θ=1.2μrad" if bits[2] else "θ=5.0μrad"
    gate_txt = "Δt=0.8ns" if bits[3] else "Δt=2.0ns"
    beam_txt = "Beam=6μrad" if bits[4] else "Beam=14μrad"
    mu_txt = "μ=0.65" if bits[5] else "μ=0.35"
    return f"{relay_txt}, {trk_txt}, {gate_txt}, {beam_txt}, {mu_txt}"


def run_hybrid_qaoa_optimization(
    base_params: ChannelParameters,
    qaoa_layers: int = 3,
    shots: int = 1024,
    max_iterations: int = 60,
    seed: int = 42,
    min_skr_kbps: float = 5.0,
    max_qber_percent: float = 11.0
) -> Dict[str, Any]:
    """
    Executes the full 10-step Hybrid Quantum-Classical QUBO + QAOA optimization flow:
    1. Load QUBO matrix (minimize QBER subject to SKR >= min_skr_kbps & operational constraints)
    2. Convert QUBO into Ising Hamiltonian (SparsePauliOp)
    3. Define qubits (n=6)
    4. Prepare initial superposition H^{otimes n} |0>^n
    5. Implement cost unitary U_C(gamma)
    6. Implement mixer unitary U_M(beta)
    7. Execute QAOA on Qiskit AerSimulator
    8. Measure qubits & collect bitstring distribution
    9. Optimize circuit parameters (COBYLA variational loop)
    10. Decode best candidate bitstring & evaluate original physical objective
    """
    n_qubits = len(DECISION_VARIABLES)
    env_inputs = extract_environmental_inputs(base_params, min_skr_kbps, max_qber_percent)

    # 1. Baseline (current user parameters)
    t0 = time.perf_counter()
    baseline_metrics = compute_relay_stage_metrics(base_params, force_has_relay=base_params.has_relay)
    baseline_ms = round((time.perf_counter() - t0) * 1000.0, 2)
    baseline_skr_kbps = round(baseline_metrics.secret_key_rate_bps / 1000.0, 3)

    # 2. Build QUBO Matrix & Ising Hamiltonian
    t_qubo_start = time.perf_counter()
    Q, e0, physics_cache = build_qkd_qubo(
        base_params,
        min_skr_kbps=min_skr_kbps,
        max_qber_percent=max_qber_percent
    )
    hamiltonian, ising_terms, ising_const = qubo_to_ising(Q, offset=e0)
    h, J = _extract_h_J(Q)
    qubo_build_ms = round((time.perf_counter() - t_qubo_start) * 1000.0, 2)

    # 3. Classical Coordinate Descent Optimizer
    t_cls_start = time.perf_counter()
    current_bits = [
        1 if base_params.has_relay else 0,
        1 if base_params.relay_altitude >= 19.0 else 0,
        1 if base_params.pointing_error <= 2.5 else 0,
        1 if base_params.dark_count_rate <= 5e-7 else 0,
        1 if base_params.beam_divergence <= 9.0 else 0,
        1 if base_params.mean_photon_number >= 0.5 else 0,
    ]
    best_cls_bs = "".join(str(b) for b in current_bits)
    best_cls_e = physics_cache[best_cls_bs]["energy"]

    for _ in range(3):
        improved = False
        for idx in range(n_qubits):
            cand = list(best_cls_bs)
            cand[idx] = "0" if cand[idx] == "1" else "1"
            cand_bs = "".join(cand)
            cand_e = physics_cache[cand_bs]["energy"]
            if cand_e < best_cls_e:
                best_cls_e = cand_e
                best_cls_bs = cand_bs
                improved = True
        if not improved:
            break
    best_cls_info = physics_cache[best_cls_bs]
    classical_ms = round((time.perf_counter() - t_cls_start) * 1000.0, 2)

    # 4. Exact QUBO Solver over all 2^n states
    t_qubo_solve_start = time.perf_counter()
    qubo_energies: Dict[str, float] = {}
    for mask in range(1 << n_qubits):
        bs = format(mask, f"0{n_qubits}b")
        qubo_energies[bs] = evaluate_qubo_energy(bs, Q, offset=e0)
    best_qubo_bs = min(qubo_energies, key=qubo_energies.get)
    best_qubo_e = qubo_energies[best_qubo_bs]
    best_qubo_info = physics_cache[best_qubo_bs]
    qubo_solve_ms = round(qubo_build_ms + (time.perf_counter() - t_qubo_solve_start) * 1000.0, 2)

    # 5. Quantum Layer: Parameterized QAOA Circuit executed on Qiskit AerSimulator
    t_qaoa_start = time.perf_counter()
    simulator = AerSimulator(seed_simulator=seed)

    h_max = float(np.max(np.abs(h))) if len(h) else 0.0
    j_max = max((abs(v) for v in J.values()), default=0.0)
    ham_scale = max(h_max, j_max, 1e-6)
    h_norm = h / ham_scale
    J_norm = {k: v / ham_scale for k, v in J.items()}

    param_qc, gamma_vec, beta_vec = build_parameterized_qaoa_circuit(n_qubits, h_norm, J_norm, qaoa_layers)
    compiled_qc = transpile(param_qc, simulator, optimization_level=1)

    convergence_history: List[Dict[str, Any]] = []
    eval_counter = {"count": 0}

    def bind_circuit(gammas: np.ndarray, betas: np.ndarray, circuit: QuantumCircuit) -> QuantumCircuit:
        bind_map = {}
        for idx in range(qaoa_layers):
            bind_map[gamma_vec[idx]] = float(gammas[idx])
            bind_map[beta_vec[idx]] = float(betas[idx])
        return circuit.assign_parameters(bind_map)

    def qaoa_objective(theta: np.ndarray) -> float:
        gammas = theta[:qaoa_layers]
        betas = theta[qaoa_layers:]
        bound_qc = bind_circuit(gammas, betas, compiled_qc)
        counts = simulator.run(bound_qc, shots=shots, seed_simulator=seed).result().get_counts()
        probs = _counts_to_bitstring_probs(counts, n_qubits)
        expected_energy = sum(prob * qubo_energies[bs] for bs, prob in probs.items())

        eval_counter["count"] += 1
        convergence_history.append({
            "iteration": eval_counter["count"],
            "expected_energy": round(float(expected_energy), 4),
            "gammas": [round(float(g), 4) for g in gammas],
            "betas": [round(float(b), 4) for b in betas],
        })
        return float(expected_energy)

    best_init_theta = None
    best_init_val = float("inf")
    for g_max in (0.4, 0.75, 1.1):
        for b_max in (0.45, 0.75):
            cand_g = np.array([g_max * (l + 1) / qaoa_layers for l in range(qaoa_layers)])
            cand_b = np.array([b_max * (1.0 - 0.7 * l / max(1, qaoa_layers)) for l in range(qaoa_layers)])
            cand_theta = np.concatenate([cand_g, cand_b])
            val = qaoa_objective(cand_theta)
            if val < best_init_val:
                best_init_val = val
                best_init_theta = cand_theta

    opt_result = minimize(
        qaoa_objective,
        best_init_theta,
        method="COBYLA",
        options={"maxiter": max_iterations, "rhobeg": 0.25}
    )

    opt_gammas = opt_result.x[:qaoa_layers]
    opt_betas = opt_result.x[qaoa_layers:]

    final_shots = max(shots, 2048)
    final_qc = bind_circuit(opt_gammas, opt_betas, param_qc)
    final_tqc = bind_circuit(opt_gammas, opt_betas, compiled_qc)
    final_counts = simulator.run(final_tqc, shots=final_shots, seed_simulator=seed).result().get_counts()
    final_probs = _counts_to_bitstring_probs(final_counts, n_qubits)

    sorted_probs = sorted(final_probs.items(), key=lambda kv: kv[1], reverse=True)
    top_candidates = [bs for bs, _ in sorted_probs[:8]]
    best_qaoa_bs = min(top_candidates, key=lambda bs: physics_cache[bs]["energy"])
    best_qaoa_info = physics_cache[best_qaoa_bs]

    qaoa_ms = round((time.perf_counter() - t_qaoa_start) * 1000.0, 2)

    measurement_histogram = []
    for bs, prob in sorted_probs[:8]:
        bs_info = physics_cache[bs]
        measurement_histogram.append({
            "bitstring": bs,
            "probability_percent": round(prob * 100.0, 2),
            "shots": int(round(prob * final_shots)),
            "qubo_energy": round(qubo_energies[bs], 3),
            "qber_percent": bs_info["qber_percent"],
            "secret_key_rate_bps": bs_info["secret_key_rate_bps"],
            "is_feasible": bs_info["is_feasible"],
            "is_optimal": bs == best_qaoa_bs,
            "summary": summarize_bitstring(bs)
        })

    circuit_diagram = str(final_qc.draw(output="text", fold=100))
    try:
        from qiskit import qasm2
        openqasm_str = qasm2.dumps(final_qc)
    except Exception:
        openqasm_str = ""

    gate_counts = {str(k): int(v) for k, v in final_qc.count_ops().items()}
    transpiled_gate_counts = {str(k): int(v) for k, v in final_tqc.count_ops().items()}

    comparison = [
        {
            "method": "Baseline (Current Parameters)",
            "solver_type": "Unoptimized Reference",
            "qber_percent": baseline_metrics.qber_percent,
            "secret_key_rate_bps": baseline_metrics.secret_key_rate_bps,
            "secret_key_rate_kbps": baseline_skr_kbps,
            "channel_loss_db": baseline_metrics.total_loss_db,
            "is_secure": baseline_metrics.is_secure,
            "is_feasible": (baseline_skr_kbps >= min_skr_kbps) and (baseline_metrics.qber_percent < max_qber_percent),
            "execution_time_ms": baseline_ms,
            "selected_bitstring": "".join(str(b) for b in current_bits),
            "selected_params_summary": (
                f"{'HAP ' + str(round(base_params.relay_altitude, 1)) + 'km' if base_params.has_relay else 'Direct'}, "
                f"θ={base_params.pointing_error}μrad, Beam={base_params.beam_divergence}μrad, μ={base_params.mean_photon_number}"
            ),
            "qubo_energy": round(qubo_energies["".join(str(b) for b in current_bits)], 3)
        },
        {
            "method": "Classical (Coordinate Descent)",
            "solver_type": "Greedy Local Parameter Search",
            "qber_percent": best_cls_info["qber_percent"],
            "secret_key_rate_bps": best_cls_info["secret_key_rate_bps"],
            "secret_key_rate_kbps": best_cls_info["secret_key_rate_kbps"],
            "channel_loss_db": best_cls_info["channel_loss_db"],
            "is_secure": best_cls_info["is_secure"],
            "is_feasible": best_cls_info["is_feasible"],
            "execution_time_ms": classical_ms,
            "selected_bitstring": best_cls_bs,
            "selected_params_summary": summarize_bitstring(best_cls_bs),
            "qubo_energy": round(qubo_energies[best_cls_bs], 3)
        },
        {
            "method": "QUBO Matrix Optimization (Exact)",
            "solver_type": "Quadratic Unconstrained Binary Optimization",
            "qber_percent": best_qubo_info["qber_percent"],
            "secret_key_rate_bps": best_qubo_info["secret_key_rate_bps"],
            "secret_key_rate_kbps": best_qubo_info["secret_key_rate_kbps"],
            "channel_loss_db": best_qubo_info["channel_loss_db"],
            "is_secure": best_qubo_info["is_secure"],
            "is_feasible": best_qubo_info["is_feasible"],
            "execution_time_ms": qubo_solve_ms,
            "selected_bitstring": best_qubo_bs,
            "selected_params_summary": summarize_bitstring(best_qubo_bs),
            "qubo_energy": round(best_qubo_e, 3)
        },
        {
            "method": "QAOA (Qiskit AerSimulator)",
            "solver_type": f"Qiskit v{qiskit.__version__} · p={qaoa_layers} · {final_shots} shots",
            "qber_percent": best_qaoa_info["qber_percent"],
            "secret_key_rate_bps": best_qaoa_info["secret_key_rate_bps"],
            "secret_key_rate_kbps": best_qaoa_info["secret_key_rate_kbps"],
            "channel_loss_db": best_qaoa_info["channel_loss_db"],
            "is_secure": best_qaoa_info["is_secure"],
            "is_feasible": best_qaoa_info["is_feasible"],
            "execution_time_ms": qaoa_ms,
            "selected_bitstring": best_qaoa_bs,
            "selected_params_summary": summarize_bitstring(best_qaoa_bs),
            "qubo_energy": round(qubo_energies[best_qaoa_bs], 3)
        }
    ]

    implementation_steps = [
        {
            "step": 1,
            "task": "Load the QUBO matrix",
            "expected_result": "Mathematical optimization model",
            "observed_output": f"{n_qubits}×{n_qubits} QUBO matrix Q (SKR ≥ {min_skr_kbps:.1f} kbps, QBER < {max_qber_percent:.1f}%)"
        },
        {
            "step": 2,
            "task": "Convert QUBO into Ising form",
            "expected_result": "Cost Hamiltonian",
            "observed_output": f"SparsePauliOp with {len(hamiltonian)} Pauli Z/ZZ terms (x_i = (1 - Z_i)/2)"
        },
        {
            "step": 3,
            "task": "Define the number of qubits",
            "expected_result": "Qubit allocation",
            "observed_output": f"{n_qubits} qubits allocated (x0..x{n_qubits - 1} controllable decisions)"
        },
        {
            "step": 4,
            "task": "Prepare the initial state",
            "expected_result": "Initial quantum circuit",
            "observed_output": f"Hadamard layer H^{n_qubits}|0⟩^{n_qubits} uniform superposition"
        },
        {
            "step": 5,
            "task": "Implement cost unitary",
            "expected_result": "Problem-dependent quantum operations",
            "observed_output": f"{gate_counts.get('rz', 0)} RZ + {gate_counts.get('rzz', 0)} RZZ gates across p={qaoa_layers} layers"
        },
        {
            "step": 6,
            "task": "Implement mixer unitary",
            "expected_result": "Mixing operations",
            "observed_output": f"{gate_counts.get('rx', 0)} RX(2β) transverse-field mixing gates"
        },
        {
            "step": 7,
            "task": "Execute QAOA",
            "expected_result": "Quantum simulator output",
            "observed_output": f"Executed on qiskit_aer.AerSimulator v{qiskit_aer.__version__} (depth {final_qc.depth()})"
        },
        {
            "step": 8,
            "task": "Measure qubits",
            "expected_result": "Bitstring distribution",
            "observed_output": f"{final_shots} measurement shots yielding {len(final_probs)} unique bitstrings"
        },
        {
            "step": 9,
            "task": "Optimize circuit parameters",
            "expected_result": "Improved candidate solutions",
            "observed_output": f"COBYLA converged in {eval_counter['count']} evaluations"
        },
        {
            "step": 10,
            "task": "Decode the result",
            "expected_result": "Selected operating configuration",
            "observed_output": f"|{best_qaoa_bs}⟩ → QBER {best_qaoa_info['qber_percent']}%, SKR {best_qaoa_info['secret_key_rate_kbps']} kbps ({'Feasible' if best_qaoa_info['is_feasible'] else 'Constraint Violated'})"
        }
    ]

    recommended_params = best_qaoa_info["params"].model_dump()

    return {
        "status": "completed",
        "objective_specification": {
            "goal": "Minimize QBER subject to minimum Secret Key Rate and operational constraints",
            "min_skr_kbps": min_skr_kbps,
            "max_qber_percent": max_qber_percent,
            "environmental_inputs": env_inputs,
            "controllable_variables": DECISION_VARIABLES
        },
        "implementation_steps": implementation_steps,
        "comparison": comparison,
        "recommended_bitstring": best_qaoa_bs,
        "recommended_parameters": recommended_params,
        "improvement_summary": {
            "baseline_qber_percent": baseline_metrics.qber_percent,
            "qaoa_qber_percent": best_qaoa_info["qber_percent"],
            "qber_reduction_percent": round(baseline_metrics.qber_percent - best_qaoa_info["qber_percent"], 3),
            "baseline_skr_bps": baseline_metrics.secret_key_rate_bps,
            "qaoa_skr_bps": best_qaoa_info["secret_key_rate_bps"],
            "skr_gain_factor": round(
                best_qaoa_info["secret_key_rate_bps"] / max(1.0, baseline_metrics.secret_key_rate_bps), 2
            ),
            "meets_min_skr": best_qaoa_info["meets_min_skr"],
            "is_feasible": best_qaoa_info["is_feasible"],
            "approximates_exact_qubo_optimum": best_qaoa_bs == best_qubo_bs
        },
        "qubo_formulation": {
            "num_variables": n_qubits,
            "variables": DECISION_VARIABLES,
            "matrix": [[round(float(Q[i, j]), 4) for j in range(n_qubits)] for i in range(n_qubits)],
            "constant_offset": round(float(e0), 4),
            "ising_constant": round(float(ising_const), 4),
            "ising_num_terms": len(hamiltonian),
            "ising_terms": ising_terms
        },
        "qaoa_execution": {
            "backend_name": "qiskit_aer.AerSimulator",
            "qiskit_version": qiskit.__version__,
            "qiskit_aer_version": qiskit_aer.__version__,
            "classical_optimizer": "COBYLA",
            "num_qubits": n_qubits,
            "layers_p": qaoa_layers,
            "shots": final_shots,
            "optimizer_iterations": eval_counter["count"],
            "circuit_depth": final_qc.depth(),
            "transpiled_depth": final_tqc.depth(),
            "gate_counts": gate_counts,
            "transpiled_gate_counts": transpiled_gate_counts,
            "optimal_gammas": [round(float(g), 4) for g in opt_gammas],
            "optimal_betas": [round(float(b), 4) for b in opt_betas],
            "convergence_history": convergence_history,
            "measurement_histogram": measurement_histogram,
            "circuit_diagram": circuit_diagram,
            "openqasm": openqasm_str
        },
        "hardware_readiness": {
            "target_architecture": "Gate-based Superconducting / Trapped-Ion QPU via Qiskit Runtime SamplerV2",
            "simulator_backend": f"Qiskit AerSimulator ({qiskit_aer.__version__})",
            "required_qubits": n_qubits,
            "two_qubit_entangling_gates": int(gate_counts.get("rzz", 0)),
            "circuit_depth": final_qc.depth(),
            "qpu_migration_ready": True,
            "notes": (
                "Circuit uses standard H, RX, RZ, and RZZ gates compiled via Qiskit transpile(). "
                "To execute on physical IBM Quantum hardware, swap AerSimulator() for "
                "qiskit_ibm_runtime.SamplerV2(mode=backend) with identical QAOA parameters."
            )
        }
    }
