"""
Independent Entanglement, Bell-State & CHSH Simulation Engine (Qiskit + Aer)
=============================================================================
Completely independent from the existing BB84 trusted-relay simulator.
Uses Qiskit and Qiskit AerSimulator to produce genuine simulated quantum
measurement outcomes alongside exact quantum-information diagnostics:

1. Four Bell-state preparation (Phi+, Phi-, Psi+, Psi-) + optional separable baseline
2. Quantum circuit structure & OpenQASM 2.0 export
3. State-vector verification & Born probabilities
4. Density matrix, partial trace (rho_A, rho_B), Schmidt decomposition,
   von Neumann entropy, subsystem purity, concurrence, negativity & Bell fidelity
   (exact analytical + Aer XX/YY/ZZ stabilizer measurement estimate)
5. CHSH correlation analysis across arbitrary Alice/Bob polarization angles
   with genuine Qiskit AerSimulator counts, statistical error bars, and angle sweep
6. Conceptual satellite-assisted entanglement distribution (LEO -> HAP -> Ground)
   reusing existing FSO link-budget physics with noisy AerSimulator Werner channels
"""

from __future__ import annotations

import math
from functools import lru_cache
from typing import Any, Dict, List, Literal, Optional, Tuple

import numpy as np
import qiskit
import qiskit_aer
from qiskit import QuantumCircuit
from qiskit.qasm2 import dumps as qasm2_dumps
from qiskit.quantum_info import (
    DensityMatrix,
    Statevector,
    concurrence,
    entropy,
    partial_trace,
    state_fidelity,
)
from qiskit_aer import AerSimulator
from qiskit_aer.noise import depolarizing_error

from .channel import SATELLITE_CATALOG, calculate_fso_link_budget

BellStateId = Literal["phi_plus", "phi_minus", "psi_plus", "psi_minus"]
ComparisonStateId = Literal["phi_plus", "phi_minus", "psi_plus", "psi_minus", "separable_00", "separable_pp"]

CLASSICAL_BOUND = 2.0
QUANTUM_MAXIMUM = 2.0 * math.sqrt(2.0)

# Stabilizer signs (s_xx, s_yy, s_zz) such that |B><B| = (II + s_xx XX + s_yy YY + s_zz ZZ)/4
BELL_STATE_CATALOG: Dict[str, Dict[str, Any]] = {
    "phi_plus": {
        "id": "phi_plus",
        "symbol": "Φ⁺",
        "ket": "|Φ⁺⟩",
        "equation": "(|00⟩ + |11⟩) / √2",
        "label": "Φ⁺ = (|00⟩ + |11⟩)/√2",
        "description": "Even-parity, symmetric phase Bell state (maximally correlated in Z and X).",
        "ideal_statevector": [1.0 / math.sqrt(2.0), 0.0, 0.0, 1.0 / math.sqrt(2.0)],
        "stabilizer_signs": {"XX": 1, "YY": -1, "ZZ": 1},
        "stabilizers": ["+XX", "-YY", "+ZZ"],
        "default_angles": {"a_deg": 0.0, "a_prime_deg": 45.0, "b_deg": 22.5, "b_prime_deg": -22.5},
        "chsh_formula": "E(a,b) + E(a,b') + E(a',b) - E(a',b')",
        "chsh_coeffs": (1, 1, 1, -1),
        "is_entangled_ideal": True,
    },
    "phi_minus": {
        "id": "phi_minus",
        "symbol": "Φ⁻",
        "ket": "|Φ⁻⟩",
        "equation": "(|00⟩ - |11⟩) / √2",
        "label": "Φ⁻ = (|00⟩ − |11⟩)/√2",
        "description": "Even-parity, anti-symmetric phase Bell state (correlated in Z, anti-correlated in X).",
        "ideal_statevector": [1.0 / math.sqrt(2.0), 0.0, 0.0, -1.0 / math.sqrt(2.0)],
        "stabilizer_signs": {"XX": -1, "YY": 1, "ZZ": 1},
        "stabilizers": ["-XX", "+YY", "+ZZ"],
        "default_angles": {"a_deg": 0.0, "a_prime_deg": 45.0, "b_deg": -22.5, "b_prime_deg": 22.5},
        "chsh_formula": "E(a,b) + E(a,b') - E(a',b) + E(a',b')",
        "chsh_coeffs": (1, 1, -1, 1),
        "is_entangled_ideal": True,
    },
    "psi_plus": {
        "id": "psi_plus",
        "symbol": "Ψ⁺",
        "ket": "|Ψ⁺⟩",
        "equation": "(|01⟩ + |10⟩) / √2",
        "label": "Ψ⁺ = (|01⟩ + |10⟩)/√2",
        "description": "Odd-parity, symmetric phase Bell state (anti-correlated in Z, correlated in X).",
        "ideal_statevector": [0.0, 1.0 / math.sqrt(2.0), 1.0 / math.sqrt(2.0), 0.0],
        "stabilizer_signs": {"XX": 1, "YY": 1, "ZZ": -1},
        "stabilizers": ["+XX", "+YY", "-ZZ"],
        "default_angles": {"a_deg": 0.0, "a_prime_deg": 45.0, "b_deg": -22.5, "b_prime_deg": 22.5},
        "chsh_formula": "E(a,b) + E(a,b') - E(a',b) + E(a',b')",
        "chsh_coeffs": (1, 1, -1, 1),
        "is_entangled_ideal": True,
    },
    "psi_minus": {
        "id": "psi_minus",
        "symbol": "Ψ⁻",
        "ket": "|Ψ⁻⟩",
        "equation": "(|01⟩ - |10⟩) / √2",
        "label": "Ψ⁻ = (|01⟩ − |10⟩)/√2",
        "description": "Singlet Bell state: rotationally invariant and anti-correlated in every basis.",
        "ideal_statevector": [0.0, 1.0 / math.sqrt(2.0), -1.0 / math.sqrt(2.0), 0.0],
        "stabilizer_signs": {"XX": -1, "YY": -1, "ZZ": -1},
        "stabilizers": ["-XX", "-YY", "-ZZ"],
        "default_angles": {"a_deg": 0.0, "a_prime_deg": 45.0, "b_deg": 22.5, "b_prime_deg": -22.5},
        "chsh_formula": "E(a,b) + E(a,b') + E(a',b) - E(a',b')",
        "chsh_coeffs": (1, 1, 1, -1),
        "is_entangled_ideal": True,
    },
}

COMPARISON_STATE_META: Dict[str, Dict[str, Any]] = {
    "separable_00": {
        "id": "separable_00",
        "symbol": "|00⟩",
        "ket": "|00⟩",
        "equation": "|0⟩ ⊗ |0⟩",
        "label": "Separable |00⟩ (Control)",
        "description": "Unentangled computational product state for verification baseline comparison.",
        "ideal_statevector": [1.0, 0.0, 0.0, 0.0],
        "is_entangled_ideal": False,
    },
    "separable_pp": {
        "id": "separable_pp",
        "symbol": "|++⟩",
        "ket": "|++⟩",
        "equation": "|+⟩ ⊗ |+⟩",
        "label": "Separable |++⟩ (Control)",
        "description": "Unentangled superposition product state (equal 25% outcomes, zero entanglement entropy).",
        "ideal_statevector": [0.5, 0.5, 0.5, 0.5],
        "is_entangled_ideal": False,
    },
}

CHSH_SIGN_COMBINATIONS: List[Tuple[str, Tuple[int, int, int, int]]] = [
    ("E(a,b) + E(a,b') + E(a',b) - E(a',b')", (1, 1, 1, -1)),
    ("E(a,b) + E(a,b') - E(a',b) + E(a',b')", (1, 1, -1, 1)),
    ("E(a,b) - E(a,b') + E(a',b) + E(a',b')", (1, -1, 1, 1)),
    ("-E(a,b) + E(a,b') + E(a',b) + E(a',b')", (-1, 1, 1, 1)),
]

BASIS_LABELS = ["00", "01", "10", "11"]


@lru_cache(maxsize=2)
def _get_aer_simulator(method: str = "automatic") -> AerSimulator:
    return AerSimulator(method=method)


def _normalize_bell_state_id(bell_state: str) -> str:
    key = (bell_state or "phi_plus").strip().lower()
    if key not in BELL_STATE_CATALOG:
        raise ValueError(
            f"Unsupported Bell state '{bell_state}'. Choose one of: {', '.join(BELL_STATE_CATALOG.keys())}."
        )
    return key


def _normalize_any_state_id(state_id: str) -> str:
    key = (state_id or "phi_plus").strip().lower()
    if key in BELL_STATE_CATALOG or key in COMPARISON_STATE_META:
        return key
    raise ValueError(
        f"Unsupported state '{state_id}'. Choose one of: "
        f"{', '.join(list(BELL_STATE_CATALOG.keys()) + list(COMPARISON_STATE_META.keys()))}."
    )


def get_state_metadata(state_id: str) -> Dict[str, Any]:
    key = _normalize_any_state_id(state_id)
    if key in BELL_STATE_CATALOG:
        return BELL_STATE_CATALOG[key]
    return COMPARISON_STATE_META[key]


def build_state_circuit(
    state_id: str,
    depolarizing_p: float = 0.0,
    with_measurements: bool = False,
) -> Tuple[QuantumCircuit, List[Dict[str, Any]]]:
    """
    Constructs a 2-qubit Qiskit QuantumCircuit preparing the requested Bell state
    (or separable control state), optionally appending a 2-qubit depolarizing
    quantum channel and Z-basis measurements.

    Convention (Qiskit little-endian ordering |q1 q0>):
      - q0: Alice's qubit (subsystem A)
      - q1: Bob's qubit   (subsystem B)
    """
    key = _normalize_any_state_id(state_id)
    qc = QuantumCircuit(2, 2 if with_measurements else 0, name=f"state_{key}")
    gates: List[Dict[str, Any]] = []

    if key == "phi_plus":
        qc.h(0)
        gates.append({"gate": "H", "qubits": [0], "column": 0, "label": "H"})
        qc.cx(0, 1)
        gates.append({"gate": "CX", "qubits": [0, 1], "column": 1, "label": "CNOT"})
    elif key == "phi_minus":
        qc.x(0)
        gates.append({"gate": "X", "qubits": [0], "column": 0, "label": "X"})
        qc.h(0)
        gates.append({"gate": "H", "qubits": [0], "column": 1, "label": "H"})
        qc.cx(0, 1)
        gates.append({"gate": "CX", "qubits": [0, 1], "column": 2, "label": "CNOT"})
    elif key == "psi_plus":
        qc.h(0)
        gates.append({"gate": "H", "qubits": [0], "column": 0, "label": "H"})
        qc.x(1)
        gates.append({"gate": "X", "qubits": [1], "column": 0, "label": "X"})
        qc.cx(0, 1)
        gates.append({"gate": "CX", "qubits": [0, 1], "column": 1, "label": "CNOT"})
    elif key == "psi_minus":
        qc.h(0)
        gates.append({"gate": "H", "qubits": [0], "column": 0, "label": "H"})
        qc.x(1)
        gates.append({"gate": "X", "qubits": [1], "column": 0, "label": "X"})
        qc.cx(0, 1)
        gates.append({"gate": "CX", "qubits": [0, 1], "column": 1, "label": "CNOT"})
        qc.z(1)
        gates.append({"gate": "Z", "qubits": [1], "column": 2, "label": "Z"})
    elif key == "separable_00":
        # Identity preparation leaves |00>
        qc.id(0)
        qc.id(1)
        gates.append({"gate": "I", "qubits": [0], "column": 0, "label": "I"})
        gates.append({"gate": "I", "qubits": [1], "column": 0, "label": "I"})
    elif key == "separable_pp":
        qc.h(0)
        qc.h(1)
        gates.append({"gate": "H", "qubits": [0], "column": 0, "label": "H"})
        gates.append({"gate": "H", "qubits": [1], "column": 0, "label": "H"})

    p_clamped = float(np.clip(depolarizing_p, 0.0, 1.0))
    if p_clamped > 0.0:
        dep_err = depolarizing_error(p_clamped, 2)
        qc.append(dep_err.to_instruction(), [0, 1])
        next_col = max((g["column"] for g in gates), default=-1) + 1
        gates.append(
            {
                "gate": "NOISE",
                "qubits": [0, 1],
                "column": next_col,
                "label": f"Dep({p_clamped:.2f})",
            }
        )

    if with_measurements:
        qc.measure([0, 1], [0, 1])
        next_col = max((g["column"] for g in gates), default=-1) + 1
        gates.append({"gate": "MEASURE", "qubits": [0], "column": next_col, "label": "M"})
        gates.append({"gate": "MEASURE", "qubits": [1], "column": next_col, "label": "M"})

    return qc, gates


def _format_complex(val: complex, tol: float = 1e-10) -> Dict[str, Any]:
    re = 0.0 if abs(val.real) < tol else round(float(val.real), 6)
    im = 0.0 if abs(val.imag) < tol else round(float(val.imag), 6)
    mag = round(float(abs(val)), 6)
    phase_deg = 0.0 if mag < tol else round(float(math.degrees(math.atan2(im, re))), 2)
    if abs(im) < tol:
        text = f"{re:.4f}"
    elif abs(re) < tol:
        text = f"{im:.4f}i"
    else:
        sign = "+" if im >= 0 else "-"
        text = f"{re:.4f} {sign} {abs(im):.4f}i"
    return {"real": re, "imag": im, "magnitude": mag, "phase_deg": phase_deg, "text": text}


def _serialize_matrix(mat: np.ndarray, tol: float = 1e-10) -> List[List[Dict[str, Any]]]:
    rows: List[List[Dict[str, Any]]] = []
    for i in range(mat.shape[0]):
        row = []
        for j in range(mat.shape[1]):
            row.append(_format_complex(complex(mat[i, j]), tol=tol))
        rows.append(row)
    return rows


def _serialize_matrix_real(mat: np.ndarray) -> List[List[float]]:
    return [[round(float(np.real(mat[i, j])), 4) for j in range(mat.shape[1])] for i in range(mat.shape[0])]


def _counts_to_ordered_dict(counts: Dict[str, int]) -> Dict[str, int]:
    return {basis: int(counts.get(basis, 0)) for basis in BASIS_LABELS}


def _correlation_from_counts(counts: Dict[str, int]) -> Tuple[float, float, int]:
    """
    Computes E = <A x B> from Qiskit measurement counts {'00', '01', '10', '11'}.
    Alice=c0 (rightmost char), Bob=c1 (leftmost char).
    Product A*B = +1 for '00'/'11', -1 for '01'/'10'.
    """
    n00 = int(counts.get("00", 0))
    n01 = int(counts.get("01", 0))
    n10 = int(counts.get("10", 0))
    n11 = int(counts.get("11", 0))
    total = n00 + n01 + n10 + n11
    if total == 0:
        return 0.0, 0.0, 0
    corr = (n00 + n11 - n01 - n10) / float(total)
    std_err = math.sqrt(max(0.0, 1.0 - corr * corr) / float(total))
    return float(corr), float(std_err), total


def _run_circuits_on_aer(
    circuits: List[QuantumCircuit],
    shots: int,
    seed: Optional[int] = None,
    use_density_matrix: bool = False,
) -> List[Dict[str, int]]:
    sim = _get_aer_simulator("density_matrix" if use_density_matrix else "automatic")
    run_kwargs: Dict[str, Any] = {"shots": int(shots)}
    if seed is not None:
        run_kwargs["seed_simulator"] = int(seed)
    job = sim.run(circuits, **run_kwargs)
    result = job.result()
    out: List[Dict[str, int]] = []
    for idx in range(len(circuits)):
        out.append(_counts_to_ordered_dict(result.get_counts(idx)))
    return out


def _theoretical_density_matrix(state_id: str, depolarizing_p: float = 0.0) -> Tuple[Statevector, DensityMatrix]:
    qc_ideal, _ = build_state_circuit(state_id, depolarizing_p=0.0, with_measurements=False)
    sv = Statevector.from_instruction(qc_ideal)
    rho = DensityMatrix(sv)
    p = float(np.clip(depolarizing_p, 0.0, 1.0))
    if p > 0.0:
        rho = rho.evolve(depolarizing_error(p, 2))
    return sv, rho


def _theoretical_correlation(rho: DensityMatrix, a_deg: float, b_deg: float) -> float:
    """
    Exact expectation value Tr(rho * (M(a) tensor M(b))) where
    M(theta) = cos(2*theta) Z + sin(2*theta) X (polarization angle convention).
    Note: Qiskit qubit ordering is B tensor A (q1 tensor q0).
    """
    z = np.array([[1.0, 0.0], [0.0, -1.0]], dtype=np.complex128)
    x = np.array([[0.0, 1.0], [1.0, 0.0]], dtype=np.complex128)
    ra = 2.0 * math.radians(a_deg)
    rb = 2.0 * math.radians(b_deg)
    ma = math.cos(ra) * z + math.sin(ra) * x
    mb = math.cos(rb) * z + math.sin(rb) * x
    obs = np.kron(mb, ma)
    return float(np.real(np.trace(np.asarray(rho.data) @ obs)))


def _pauli_stabilizer_counts(
    state_id: str,
    shots: int,
    depolarizing_p: float = 0.0,
    seed: Optional[int] = None,
) -> Dict[str, Dict[str, Any]]:
    """
    Executes XX, YY, and ZZ basis measurements on Qiskit AerSimulator
    to reconstruct Bell-state stabilizer expectations and fidelity.
    """
    bases = ["XX", "YY", "ZZ"]
    circuits: List[QuantumCircuit] = []
    for basis in bases:
        qc, _ = build_state_circuit(state_id, depolarizing_p=depolarizing_p, with_measurements=False)
        qc.name = f"stabilizer_{basis}"
        if basis == "XX":
            qc.h(0)
            qc.h(1)
        elif basis == "YY":
            qc.sdg(0)
            qc.h(0)
            qc.sdg(1)
            qc.h(1)
        qc.measure_all()
        circuits.append(qc)

    raw_counts_list = _run_circuits_on_aer(
        circuits,
        shots=shots,
        seed=seed,
        use_density_matrix=depolarizing_p > 0.0,
    )
    out: Dict[str, Dict[str, Any]] = {}
    for basis, counts in zip(bases, raw_counts_list):
        corr, std_err, total = _correlation_from_counts(counts)
        out[basis] = {
            "expectation": round(corr, 4),
            "std_error": round(std_err, 4),
            "shots": total,
            "counts": counts,
        }
    return out


def _negativity_from_rho(rho_mat: np.ndarray) -> Tuple[float, List[float]]:
    """
    Computes partial transpose rho^{T_B} (transposing qubit 1 / Bob in |q1 q0> basis)
    and returns entanglement negativity N = sum(|lambda_i| for lambda_i < 0) plus sorted eigenvalues.
    """
    reshaped = rho_mat.reshape(2, 2, 2, 2)
    # Swap index 0 (Bob row) and index 2 (Bob col)
    pt = np.transpose(reshaped, (2, 1, 0, 3)).reshape(4, 4)
    eigvals = np.linalg.eigvalsh(pt)
    neg = float(np.sum(np.abs(eigvals[eigvals < -1e-12])))
    return neg, [round(float(v), 6) for v in sorted(eigvals.real)]


def _optimal_chsh_combination(
    e_ab: float, e_abp: float, e_apb: float, e_apbp: float
) -> Tuple[float, str, Tuple[int, int, int, int]]:
    best_abs = -1.0
    best_s = 0.0
    best_formula = CHSH_SIGN_COMBINATIONS[0][0]
    best_coeffs = CHSH_SIGN_COMBINATIONS[0][1]
    for formula, coeffs in CHSH_SIGN_COMBINATIONS:
        val = coeffs[0] * e_ab + coeffs[1] * e_abp + coeffs[2] * e_apb + coeffs[3] * e_apbp
        if abs(val) > best_abs:
            best_abs = abs(val)
            best_s = val
            best_formula = formula
            best_coeffs = coeffs
    return best_s, best_formula, best_coeffs


def _format_chsh_significance(abs_s: float, s_std_err: float) -> float:
    if s_std_err <= 1e-9:
        return 0.0
    return round((abs_s - CLASSICAL_BOUND) / s_std_err, 2)


def get_entanglement_info() -> Dict[str, Any]:
    return {
        "qiskit_version": qiskit.__version__,
        "qiskit_aer_version": qiskit_aer.__version__,
        "simulator_backend": "qiskit_aer.AerSimulator",
        "classical_bound": CLASSICAL_BOUND,
        "quantum_maximum": round(QUANTUM_MAXIMUM, 6),
        "bell_states": list(BELL_STATE_CATALOG.values()),
        "comparison_states": list(COMPARISON_STATE_META.values()),
        "satellites": [
            {
                "id": k,
                "name": v["name"],
                "altitude_km": v["altitude_km"],
                "norad_id": v["norad_id"],
            }
            for k, v in SATELLITE_CATALOG.items()
        ],
        "qubit_convention": "Qiskit little-endian |q1 q0⟩ where q0 = Alice (A), q1 = Bob (B).",
    }


def simulate_bell_state(
    bell_state: str = "phi_plus",
    shots: int = 8192,
    depolarizing_error_p: float = 0.0,
    seed: Optional[int] = None,
) -> Dict[str, Any]:
    """
    Prepares the selected Bell state (or separable control state), computes the
    exact statevector, exports OpenQASM 2.0 and structured gate diagram metadata,
    and executes real measurements on Qiskit AerSimulator.
    """
    key = _normalize_any_state_id(bell_state)
    meta = get_state_metadata(key)
    shots = int(np.clip(shots, 100, 100000))
    p_dep = float(np.clip(depolarizing_error_p, 0.0, 1.0))

    # Build clean circuit for QASM export (no custom noise instruction)
    qc_qasm, _ = build_state_circuit(key, depolarizing_p=0.0, with_measurements=True)
    openqasm = qasm2_dumps(qc_qasm)

    # Build circuit for diagram & Aer execution
    qc_meas, gates = build_state_circuit(key, depolarizing_p=p_dep, with_measurements=True)
    sv, rho = _theoretical_density_matrix(key, depolarizing_p=p_dep)

    counts = _run_circuits_on_aer(
        [qc_meas],
        shots=shots,
        seed=seed,
        use_density_matrix=p_dep > 0.0,
    )[0]

    total = sum(counts.values())
    ideal_probs = {b: round(float(np.real(rho.data[i, i])), 6) for i, b in enumerate(BASIS_LABELS)}
    sim_probs = {b: round(counts[b] / float(total), 6) if total > 0 else 0.0 for b in BASIS_LABELS}

    sv_data = np.asarray(sv.data, dtype=np.complex128)
    statevector_entries = [
        {
            "basis": b,
            "ket": f"|{b}⟩",
            **_format_complex(complex(sv_data[i])),
            "ideal_probability": round(float(abs(sv_data[i]) ** 2), 6),
        }
        for i, b in enumerate(BASIS_LABELS)
    ]

    histogram = [
        {
            "outcome": b,
            "ket": f"|{b}⟩",
            "count": counts[b],
            "probability": round(sim_probs[b], 4),
            "ideal_probability": round(ideal_probs[b], 4),
        }
        for b in BASIS_LABELS
    ]

    sv_vec_text = "[" + ", ".join(_format_complex(complex(v))["text"] for v in sv_data) + "]ᵀ"

    return {
        "bell_state": key,
        "symbol": meta["symbol"],
        "ket": meta["ket"],
        "equation": meta["equation"],
        "label": meta["label"],
        "description": meta["description"],
        "shots": shots,
        "depolarizing_error": round(p_dep, 4),
        "circuit": {
            "num_qubits": 2,
            "num_clbits": 2,
            "qubit_labels": ["q0 (Alice)", "q1 (Bob)"],
            "gates": gates,
            "openqasm": openqasm,
            "text_diagram": str(qc_qasm.draw(output="text")),
        },
        "statevector": {
            "amplitudes": statevector_entries,
            "vector_text": sv_vec_text,
            "norm": round(float(np.linalg.norm(sv_data)), 6),
            "ket_expression": f"|ψ⟩ = {meta['equation']}",
            "note": "Exact preparation statevector (pre-noise)" if p_dep > 0 else "Exact statevector from Qiskit Statevector",
        },
        "counts": counts,
        "probabilities": sim_probs,
        "ideal_probabilities": ideal_probs,
        "histogram": histogram,
        "simulator_backend": "qiskit_aer.AerSimulator",
        "qiskit_version": qiskit.__version__,
        "qiskit_aer_version": qiskit_aer.__version__,
    }


def verify_entanglement(
    bell_state: str = "phi_plus",
    shots: int = 8192,
    depolarizing_error_p: float = 0.0,
    seed: Optional[int] = None,
) -> Dict[str, Any]:
    """
    Performs full numerical entanglement verification:
    - 4x4 density matrix rho (ideal or depolarized Werner channel)
    - Partial trace blocks and reduced density matrices rho_A = Tr_B(rho), rho_B = Tr_A(rho)
    - Eigenvalues & Schmidt coefficients
    - Von Neumann entropy S(rho_A) in bits
    - Full purity Tr(rho^2) and reduced purity Tr(rho_A^2)
    - Concurrence & Negativity (PPT criterion)
    - Exact Bell-state fidelity AND AerSimulator XX/YY/ZZ stabilizer-estimated fidelity
    """
    key = _normalize_any_state_id(bell_state)
    meta = get_state_metadata(key)
    shots = int(np.clip(shots, 100, 100000))
    p_dep = float(np.clip(depolarizing_error_p, 0.0, 1.0))

    ideal_sv, rho = _theoretical_density_matrix(key, depolarizing_p=p_dep)
    rho_mat = np.asarray(rho.data, dtype=np.complex128)

    # Partial trace in Qiskit: partial_trace(rho, [1]) traces out q1 (Bob) -> rho_A (Alice)
    rho_a = partial_trace(rho, [1])
    rho_b = partial_trace(rho, [0])
    rho_a_mat = np.asarray(rho_a.data, dtype=np.complex128)
    rho_b_mat = np.asarray(rho_b.data, dtype=np.complex128)

    # Explicit partial-trace 2x2 sub-blocks (rho_00 = <0|B rho |0>B, rho_11 = <1|B rho |1>B)
    # In |q1 q0> order, top-left 2x2 is q1=0, bottom-right 2x2 is q1=1.
    block_b0 = rho_mat[0:2, 0:2]
    block_b1 = rho_mat[2:4, 2:4]

    eig_a = sorted([round(float(v), 6) for v in np.linalg.eigvalsh(rho_a_mat).real], reverse=True)
    eig_b = sorted([round(float(v), 6) for v in np.linalg.eigvalsh(rho_b_mat).real], reverse=True)

    # Pure-state Schmidt coefficients (meaningful for pure state, displayed as sqrt(lambda_i))
    schmidt_coeffs = [round(math.sqrt(max(0.0, v)), 6) for v in eig_a]

    entropy_a = float(entropy(rho_a, base=2))
    entropy_b = float(entropy(rho_b, base=2))
    entropy_total = float(entropy(rho, base=2))
    purity_total = float(np.real(np.trace(rho_mat @ rho_mat)))
    purity_a = float(np.real(np.trace(rho_a_mat @ rho_a_mat)))
    conc = float(concurrence(rho))
    negativity, pt_eigvals = _negativity_from_rho(rho_mat)
    ideal_fid = float(state_fidelity(rho, ideal_sv))

    # Execute actual Qiskit Aer XX, YY, ZZ stabilizer measurements
    stabilizer_data = _pauli_stabilizer_counts(key, shots=shots, depolarizing_p=p_dep, seed=seed)

    aer_fidelity: Optional[float] = None
    aer_fidelity_std: Optional[float] = None
    target_signs = meta.get("stabilizer_signs")
    if target_signs is not None:
        raw_fid = 0.25 * (
            1.0
            + target_signs["XX"] * stabilizer_data["XX"]["expectation"]
            + target_signs["YY"] * stabilizer_data["YY"]["expectation"]
            + target_signs["ZZ"] * stabilizer_data["ZZ"]["expectation"]
        )
        aer_fidelity = float(np.clip(raw_fid, 0.0, 1.0))
        aer_fidelity_std = 0.25 * math.sqrt(
            stabilizer_data["XX"]["std_error"] ** 2
            + stabilizer_data["YY"]["std_error"] ** 2
            + stabilizer_data["ZZ"]["std_error"] ** 2
        )
    else:
        # Separable control state fidelity against |00> or |++>
        if key == "separable_00":
            c_zz = stabilizer_data["ZZ"]["counts"]
            tot = max(1, sum(c_zz.values()))
            aer_fidelity = c_zz["00"] / float(tot)
            aer_fidelity_std = math.sqrt(max(0.0, aer_fidelity * (1.0 - aer_fidelity)) / tot)
        elif key == "separable_pp":
            c_xx = stabilizer_data["XX"]["counts"]
            tot = max(1, sum(c_xx.values()))
            aer_fidelity = c_xx["00"] / float(tot)
            aer_fidelity_std = math.sqrt(max(0.0, aer_fidelity * (1.0 - aer_fidelity)) / tot)

    # Classification based on entanglement monotones (concurrence & PPT negativity)
    if conc >= 0.99:
        classification = "Maximally Entangled"
        classification_badge = f"Maximally entangled state (S(ρ_A) ≈ {entropy_a:.3f} bit)"
        is_entangled = True
        severity = "success"
    elif conc > 0.01:
        classification = "Partially Entangled (Mixed)"
        classification_badge = f"Entangled mixed state (Concurrence = {conc:.3f}, PPT violated)"
        is_entangled = True
        severity = "info"
    else:
        classification = "Separable (Not Entangled)"
        classification_badge = "Separable / unentangled state (Concurrence = 0.000)"
        is_entangled = False
        severity = "warning"

    return {
        "bell_state": key,
        "symbol": meta["symbol"],
        "ket": meta["ket"],
        "equation": meta["equation"],
        "shots": shots,
        "depolarizing_error": round(p_dep, 4),
        "density_matrix": {
            "labels": BASIS_LABELS,
            "entries": _serialize_matrix(rho_mat),
            "real_matrix": _serialize_matrix_real(rho_mat),
            "trace": round(float(np.real(np.trace(rho_mat))), 6),
            "purity": round(purity_total, 6),
        },
        "partial_trace": {
            "method": "ρ_A = Tr_B(ρ) = ⟨0|_B ρ |0⟩_B + ⟨1|_B ρ |1⟩_B",
            "traced_out_subsystem_A": "q1 (Bob)",
            "traced_out_subsystem_B": "q0 (Alice)",
            "block_b0": _serialize_matrix_real(block_b0),
            "block_b1": _serialize_matrix_real(block_b1),
            "rho_a": _serialize_matrix(rho_a_mat),
            "rho_a_real": _serialize_matrix_real(rho_a_mat),
            "rho_b": _serialize_matrix(rho_b_mat),
            "rho_b_real": _serialize_matrix_real(rho_b_mat),
            "rho_a_eigenvalues": eig_a,
            "rho_b_eigenvalues": eig_b,
            "schmidt_coefficients": schmidt_coeffs,
            "rho_a_trace": round(float(np.real(np.trace(rho_a_mat))), 6),
            "rho_a_purity": round(purity_a, 6),
        },
        "metrics": {
            "von_neumann_entropy_a_bits": round(entropy_a, 4),
            "von_neumann_entropy_b_bits": round(entropy_b, 4),
            "joint_entropy_bits": round(entropy_total, 4),
            "purity": round(purity_total, 4),
            "reduced_purity_a": round(purity_a, 4),
            "concurrence": round(conc, 4),
            "negativity": round(negativity, 4),
            "partial_transpose_eigenvalues": pt_eigvals,
            "ideal_fidelity": round(ideal_fid, 4),
            "bell_state_fidelity": round(aer_fidelity if aer_fidelity is not None else ideal_fid, 4),
            "fidelity_std_error": round(aer_fidelity_std or 0.0, 4),
            "quantum_mutual_info_bits": round(max(0.0, entropy_a + entropy_b - entropy_total), 4),
        },
        "stabilizers": stabilizer_data,
        "target_stabilizers": meta.get("stabilizers", []),
        "is_entangled": is_entangled,
        "classification": classification,
        "classification_badge": classification_badge,
        "severity": severity,
        "simulator_backend": "qiskit_aer.AerSimulator",
    }


def _build_chsh_circuit(
    state_id: str,
    alice_deg: float,
    bob_deg: float,
    depolarizing_p: float = 0.0,
    pair_label: str = "ab",
) -> QuantumCircuit:
    """
    Measures Alice (q0) along polarization angle alice_deg and Bob (q1) along bob_deg.
    Polarization angle theta maps to Bloch X-Z rotation by 2*theta, so we apply
    Ry(-2*theta) before Z-basis measurement.
    """
    qc, _ = build_state_circuit(state_id, depolarizing_p=depolarizing_p, with_measurements=False)
    qc.name = f"chsh_{pair_label}"
    qc.ry(-2.0 * math.radians(alice_deg), 0)
    qc.ry(-2.0 * math.radians(bob_deg), 1)
    qc.measure_all()
    return qc


def run_chsh_analysis(
    bell_state: str = "phi_plus",
    a_deg: float = 0.0,
    a_prime_deg: float = 45.0,
    b_deg: float = 22.5,
    b_prime_deg: float = -22.5,
    shots: int = 8192,
    depolarizing_error_p: float = 0.0,
    seed: Optional[int] = None,
) -> Dict[str, Any]:
    """
    Executes the 4 CHSH measurement-setting pairs (a,b), (a,b'), (a',b), (a',b')
    directly on Qiskit AerSimulator, computes correlation coefficients E, standard
    errors, canonical & optimal CHSH S-values, violation status, and an angle sweep.
    """
    key = _normalize_any_state_id(bell_state)
    meta = get_state_metadata(key)
    shots = int(np.clip(shots, 100, 100000))
    p_dep = float(np.clip(depolarizing_error_p, 0.0, 1.0))

    pair_specs = [
        ("ab", "E(a, b)", a_deg, b_deg),
        ("abp", "E(a, b')", a_deg, b_prime_deg),
        ("apb", "E(a', b)", a_prime_deg, b_deg),
        ("apbp", "E(a', b')", a_prime_deg, b_prime_deg),
    ]

    circuits = [
        _build_chsh_circuit(key, ang_a, ang_b, depolarizing_p=p_dep, pair_label=pid)
        for pid, _, ang_a, ang_b in pair_specs
    ]
    counts_list = _run_circuits_on_aer(
        circuits,
        shots=shots,
        seed=seed,
        use_density_matrix=p_dep > 0.0,
    )

    _, rho = _theoretical_density_matrix(key, depolarizing_p=p_dep)

    pair_results: List[Dict[str, Any]] = []
    sim_corrs: List[float] = []
    sim_errs: List[float] = []
    theo_corrs: List[float] = []

    for (pid, label, ang_a, ang_b), counts in zip(pair_specs, counts_list):
        corr_sim, err_sim, total = _correlation_from_counts(counts)
        corr_theo = _theoretical_correlation(rho, ang_a, ang_b)
        sim_corrs.append(corr_sim)
        sim_errs.append(err_sim)
        theo_corrs.append(corr_theo)

        probs = {b: round(counts[b] / float(total), 4) if total > 0 else 0.0 for b in BASIS_LABELS}
        pair_results.append(
            {
                "id": pid,
                "label": label,
                "alice_deg": round(float(ang_a), 2),
                "bob_deg": round(float(ang_b), 2),
                "angle_diff_deg": round(float(ang_a - ang_b), 2),
                "correlation": round(corr_sim, 4),
                "std_error": round(err_sim, 4),
                "theoretical_correlation": round(corr_theo, 4),
                "counts": counts,
                "probabilities": probs,
                "shots": total,
            }
        )

    s_canonical = sim_corrs[0] + sim_corrs[1] + sim_corrs[2] - sim_corrs[3]
    s_theo_canonical = theo_corrs[0] + theo_corrs[1] + theo_corrs[2] - theo_corrs[3]

    s_opt, opt_formula, opt_coeffs = _optimal_chsh_combination(*sim_corrs)
    s_theo_opt = sum(c * v for c, v in zip(opt_coeffs, theo_corrs))

    # For Bell state with its canonical/default formula we prefer the state's native formula if |S| > 2
    s_std_err = math.sqrt(sum(e * e for e in sim_errs))
    abs_s = abs(s_opt)
    violated = abs_s > CLASSICAL_BOUND
    sigma_violation = _format_chsh_significance(abs_s, s_std_err)

    # Also build Bob offset sweep curve: fix a=0, a'=45, b=theta, b'=theta-45 for theta in [-90, 90]
    sweep_points: List[Dict[str, Any]] = []
    for theta in range(-90, 91, 5):
        b_th = float(theta)
        bp_th = float(theta - 45.0)
        t_ab = _theoretical_correlation(rho, 0.0, b_th)
        t_abp = _theoretical_correlation(rho, 0.0, bp_th)
        t_apb = _theoretical_correlation(rho, 45.0, b_th)
        t_apbp = _theoretical_correlation(rho, 45.0, bp_th)
        coeffs = meta.get("chsh_coeffs", (1, 1, 1, -1))
        s_val = coeffs[0] * t_ab + coeffs[1] * t_abp + coeffs[2] * t_apb + coeffs[3] * t_apbp
        sweep_points.append(
            {
                "theta_deg": theta,
                "s_value": round(s_val, 4),
                "abs_s": round(abs(s_val), 4),
                "classical_upper": CLASSICAL_BOUND,
                "classical_lower": -CLASSICAL_BOUND,
                "quantum_upper": round(QUANTUM_MAXIMUM, 4),
                "quantum_lower": round(-QUANTUM_MAXIMUM, 4),
            }
        )

    # Comparison bars data
    comparison_bars = [
        {"label": "Classical Bound", "value": CLASSICAL_BOUND, "kind": "classical"},
        {"label": "Simulated |S|", "value": round(abs_s, 3), "kind": "simulated"},
        {"label": "Quantum Max (2√2)", "value": round(QUANTUM_MAXIMUM, 3), "kind": "quantum"},
    ]

    return {
        "bell_state": key,
        "symbol": meta["symbol"],
        "ket": meta["ket"],
        "shots": shots,
        "depolarizing_error": round(p_dep, 4),
        "settings": {
            "a_deg": round(float(a_deg), 2),
            "a_prime_deg": round(float(a_prime_deg), 2),
            "b_deg": round(float(b_deg), 2),
            "b_prime_deg": round(float(b_prime_deg), 2),
        },
        "pairs": pair_results,
        "s_value": round(s_opt, 3),
        "s_abs": round(abs_s, 3),
        "s_signed_exact": round(s_opt, 4),
        "s_formula": opt_formula,
        "s_canonical": round(s_canonical, 3),
        "s_canonical_formula": "E(a,b) + E(a,b') + E(a',b) - E(a',b')",
        "s_theoretical": round(s_theo_opt, 4),
        "s_theoretical_canonical": round(s_theo_canonical, 4),
        "s_std_error": round(s_std_err, 4),
        "classical_bound": CLASSICAL_BOUND,
        "quantum_maximum": round(QUANTUM_MAXIMUM, 3),
        "quantum_maximum_exact": round(QUANTUM_MAXIMUM, 6),
        "inequality_violated": violated,
        "violation_margin": round(abs_s - CLASSICAL_BOUND, 4),
        "sigma_above_classical": sigma_violation,
        "status_message": (
            "CHSH inequality violated (quantum correlation confirmed)"
            if violated
            else "No CHSH violation detected (within classical bound |S| ≤ 2)"
        ),
        "comparison_bars": comparison_bars,
        "angle_sweep": sweep_points,
        "simulator_backend": "qiskit_aer.AerSimulator",
    }


def _compute_channel_visibility(
    total_loss_db: float,
    pair_rate_hz: float,
    detector_efficiency: float,
    dark_count_rate: float,
    background_noise: float,
    coincidence_window_ns: float,
    optical_alignment_error: float,
    turbulence_loss_db: float = 0.0,
    pointing_loss_db: float = 0.0,
) -> Dict[str, float]:
    """
    Physical conceptual model converting single-photon FSO link loss, turbulence,
    and detector/background noise into coincidence rate, accidental rate, and
    effective Werner visibility V.
    """
    eta_ch = 10.0 ** (-total_loss_db / 10.0)
    # Local Alice detection (eta_det) x downlink Bob detection (eta_ch * eta_det)
    coincidence_rate_cps = pair_rate_hz * eta_ch * (detector_efficiency ** 2)

    # Singles rates at Alice (orbit) and Bob (ground)
    window_s = max(0.1, coincidence_window_ns) * 1e-9
    local_singles = pair_rate_hz * detector_efficiency + dark_count_rate * 1e8
    bg_singles_ground = (dark_count_rate + background_noise) * 1e9  # ~2 kcps baseline night-sky + dark
    # Accidental coincidences (true-channel independent background term + dark coincidences)
    accidental_rate_cps = 2.0 * local_singles * bg_singles_ground * window_s

    # Effective visibility combines accidental SNR contamination and optical/turbulence depolarization
    v_snr = coincidence_rate_cps / max(1e-12, coincidence_rate_cps + 2.0 * accidental_rate_cps)
    # Atmospheric wavefront distortion & pointing jitter add small polarization-mode drift
    # (greater on direct LEO->Ground than on short tropospheric HAP->Ground hop)
    link_phase_err = 0.008 * max(0.0, turbulence_loss_db) + 0.004 * max(0.0, pointing_loss_db)
    eff_align_err = min(0.45, optical_alignment_error + link_phase_err)
    v_opt = max(0.0, 1.0 - 2.0 * eff_align_err)
    visibility = float(np.clip(v_snr * v_opt, 0.0, 1.0))
    depolarizing_p = float(np.clip(1.0 - visibility, 0.0, 1.0))

    return {
        "transmittance": eta_ch,
        "coincidence_rate_cps": coincidence_rate_cps,
        "accidental_rate_cps": accidental_rate_cps,
        "visibility": visibility,
        "depolarizing_p": depolarizing_p,
    }


def run_satellite_entanglement_distribution(
    bell_state: str = "phi_plus",
    satellite: str = "micius",
    distance_km: float = 500.0,
    has_relay: bool = True,
    relay_altitude_km: float = 20.0,
    relay_efficiency: float = 0.85,
    relay_aperture_m: float = 0.35,
    pointing_error_urad: float = 5.0,
    turbulence: str = "moderate",
    visibility_km: float = 20.0,
    pair_rate_hz: float = 1e7,
    detector_efficiency: float = 0.80,
    dark_count_rate: float = 1e-6,
    background_noise: float = 1e-6,
    coincidence_window_ns: float = 1.0,
    optical_alignment_error: float = 0.012,
    shots: int = 8192,
    seed: Optional[int] = None,
) -> Dict[str, Any]:
    """
    Conceptual satellite-assisted entanglement distribution scenario:
    LEO (Entangled Pair Source) -> HAP (Relay / Distribution) -> Ground Station (Detection).
    Reuses existing FSO link budget physics (read-only) and executes noisy Werner-channel
    CHSH & stabilizer fidelity simulations on Qiskit AerSimulator.
    """
    key = _normalize_bell_state_id(bell_state)
    meta = BELL_STATE_CATALOG[key]
    sat_key = (satellite or "micius").lower()
    sat_info = SATELLITE_CATALOG.get(sat_key, SATELLITE_CATALOG["micius"])
    shots = int(np.clip(shots, 100, 100000))

    link_budget = calculate_fso_link_budget(
        distance_km=distance_km,
        pointing_jitter_urad=pointing_error_urad,
        turbulence_level=turbulence,
        visibility_km=visibility_km,
        has_relay=has_relay,
        relay_altitude_km=relay_altitude_km,
        relay_efficiency=relay_efficiency,
        relay_aperture_m=relay_aperture_m,
    )

    # Also compute direct link budget for side-by-side conceptual comparison
    direct_budget = calculate_fso_link_budget(
        distance_km=distance_km,
        pointing_jitter_urad=pointing_error_urad,
        turbulence_level=turbulence,
        visibility_km=visibility_km,
        has_relay=False,
        relay_altitude_km=relay_altitude_km,
        relay_efficiency=relay_efficiency,
        relay_aperture_m=relay_aperture_m,
    )

    total_loss_db = float(link_budget["total_loss_db"])
    direct_loss_db = float(direct_budget["total_loss_db"])

    ch_metrics = _compute_channel_visibility(
        total_loss_db=total_loss_db,
        pair_rate_hz=pair_rate_hz,
        detector_efficiency=detector_efficiency,
        dark_count_rate=dark_count_rate,
        background_noise=background_noise,
        coincidence_window_ns=coincidence_window_ns,
        optical_alignment_error=optical_alignment_error,
        turbulence_loss_db=float(link_budget.get("turbulence_loss_db", 0.0)),
        pointing_loss_db=float(link_budget.get("pointing_loss_db", 0.0)),
    )
    direct_ch = _compute_channel_visibility(
        total_loss_db=direct_loss_db,
        pair_rate_hz=pair_rate_hz,
        detector_efficiency=detector_efficiency,
        dark_count_rate=dark_count_rate,
        background_noise=background_noise,
        coincidence_window_ns=coincidence_window_ns,
        optical_alignment_error=optical_alignment_error,
        turbulence_loss_db=float(direct_budget.get("turbulence_loss_db", 0.0)),
        pointing_loss_db=float(direct_budget.get("pointing_loss_db", 0.0)),
    )

    p_dep = ch_metrics["depolarizing_p"]
    defaults = meta["default_angles"]

    # Execute actual noisy Qiskit AerSimulator CHSH & stabilizer fidelity runs
    chsh_res = run_chsh_analysis(
        bell_state=key,
        a_deg=defaults["a_deg"],
        a_prime_deg=defaults["a_prime_deg"],
        b_deg=defaults["b_deg"],
        b_prime_deg=defaults["b_prime_deg"],
        shots=shots,
        depolarizing_error_p=p_dep,
        seed=seed,
    )
    verify_res = verify_entanglement(
        bell_state=key,
        shots=shots,
        depolarizing_error_p=p_dep,
        seed=None if seed is None else seed + 17,
    )

    # Conceptual distance sweep (200 km to 1500 km) showing loss, coincidence rate, fidelity, and CHSH S
    distance_sweep: List[Dict[str, Any]] = []
    for d_km in [200, 350, 500, 650, 800, 1000, 1200, 1500]:
        b_relay = calculate_fso_link_budget(
            distance_km=float(d_km),
            pointing_jitter_urad=pointing_error_urad,
            turbulence_level=turbulence,
            visibility_km=visibility_km,
            has_relay=True,
            relay_altitude_km=relay_altitude_km,
            relay_efficiency=relay_efficiency,
            relay_aperture_m=relay_aperture_m,
        )
        b_dir = calculate_fso_link_budget(
            distance_km=float(d_km),
            pointing_jitter_urad=pointing_error_urad,
            turbulence_level=turbulence,
            visibility_km=visibility_km,
            has_relay=False,
            relay_altitude_km=relay_altitude_km,
            relay_efficiency=relay_efficiency,
            relay_aperture_m=relay_aperture_m,
        )
        m_r = _compute_channel_visibility(
            float(b_relay["total_loss_db"]),
            pair_rate_hz,
            detector_efficiency,
            dark_count_rate,
            background_noise,
            coincidence_window_ns,
            optical_alignment_error,
            turbulence_loss_db=float(b_relay.get("turbulence_loss_db", 0.0)),
            pointing_loss_db=float(b_relay.get("pointing_loss_db", 0.0)),
        )
        m_d = _compute_channel_visibility(
            float(b_dir["total_loss_db"]),
            pair_rate_hz,
            detector_efficiency,
            dark_count_rate,
            background_noise,
            coincidence_window_ns,
            optical_alignment_error,
            turbulence_loss_db=float(b_dir.get("turbulence_loss_db", 0.0)),
            pointing_loss_db=float(b_dir.get("pointing_loss_db", 0.0)),
        )
        distance_sweep.append(
            {
                "distance_km": d_km,
                "relay_loss_db": round(float(b_relay["total_loss_db"]), 2),
                "direct_loss_db": round(float(b_dir["total_loss_db"]), 2),
                "relay_chsh_s": round(QUANTUM_MAXIMUM * m_r["visibility"], 3),
                "direct_chsh_s": round(QUANTUM_MAXIMUM * m_d["visibility"], 3),
                "relay_fidelity": round((1.0 + 3.0 * m_r["visibility"]) / 4.0, 4),
                "direct_fidelity": round((1.0 + 3.0 * m_d["visibility"]) / 4.0, 4),
                "relay_coincidence_cps": round(m_r["coincidence_rate_cps"], 1),
                "direct_coincidence_cps": round(m_d["coincidence_rate_cps"], 1),
                "classical_bound": CLASSICAL_BOUND,
            }
        )

    # Link segment geometry summary
    d1_km = max(10.0, distance_km - relay_altitude_km) if has_relay else distance_km
    d2_km = round(relay_altitude_km * 1.15, 1) if has_relay else 0.0

    return {
        "bell_state": key,
        "symbol": meta["symbol"],
        "ket": meta["ket"],
        "satellite": {
            "id": sat_key,
            "name": sat_info["name"],
            "altitude_km": distance_km,
            "norad_id": sat_info["norad_id"],
        },
        "architecture": {
            "has_relay": has_relay,
            "mode_label": "LEO → HAP Relay → Ground Station" if has_relay else "Direct LEO → Ground Station",
            "leo_altitude_km": round(float(distance_km), 1),
            "hap_altitude_km": round(float(relay_altitude_km), 1) if has_relay else 0.0,
            "link1_distance_km": round(float(d1_km), 1),
            "link2_distance_km": d2_km,
        },
        "link_budget": {
            "geometric_loss_db": link_budget["geometric_loss_db"],
            "atmospheric_loss_db": link_budget["atmospheric_loss_db"],
            "pointing_loss_db": link_budget["pointing_loss_db"],
            "turbulence_loss_db": link_budget["turbulence_loss_db"],
            "relay_loss_db": link_budget["relay_loss_db"],
            "total_loss_db": round(total_loss_db, 2),
            "direct_loss_db": round(direct_loss_db, 2),
            "loss_savings_db": round(max(0.0, direct_loss_db - total_loss_db), 2),
            "transmittance": ch_metrics["transmittance"],
        },
        "metrics": {
            "total_loss_db": round(total_loss_db, 2),
            "coincidence_rate_cps": round(ch_metrics["coincidence_rate_cps"], 1),
            "accidental_rate_cps": round(ch_metrics["accidental_rate_cps"], 3),
            "direct_coincidence_rate_cps": round(direct_ch["coincidence_rate_cps"], 1),
            "visibility": round(ch_metrics["visibility"], 4),
            "depolarizing_error": round(p_dep, 4),
            "chsh_s": chsh_res["s_abs"],
            "chsh_s_signed": chsh_res["s_value"],
            "chsh_std_error": chsh_res["s_std_error"],
            "chsh_violated": chsh_res["inequality_violated"],
            "bell_state_fidelity": verify_res["metrics"]["bell_state_fidelity"],
            "ideal_werner_fidelity": verify_res["metrics"]["ideal_fidelity"],
            "entropy_a_bits": verify_res["metrics"]["von_neumann_entropy_a_bits"],
            "concurrence": verify_res["metrics"]["concurrence"],
            "direct_chsh_s_theory": round(QUANTUM_MAXIMUM * direct_ch["visibility"], 3),
            "direct_fidelity_theory": round((1.0 + 3.0 * direct_ch["visibility"]) / 4.0, 4),
        },
        "chsh": chsh_res,
        "verification": verify_res,
        "distance_sweep": distance_sweep,
        "shots": shots,
        "notes": [
            "Demonstrates entanglement-based quantum communication (complementary to BB84 prepare-and-measure).",
            "CHSH value |S| > 2 confirms non-local quantum correlations beyond any local hidden-variable model.",
            f"Simulated results executed on Qiskit AerSimulator (shots = {shots}).",
            "Conceptual satellite entanglement-distribution scenario reusing FSO optical link-budget attenuation (independent of BB84 trusted-relay execution).",
        ],
        "simulator_backend": "qiskit_aer.AerSimulator",
    }


def run_all_entanglement_modules(
    bell_state: str = "phi_plus",
    a_deg: float = 0.0,
    a_prime_deg: float = 45.0,
    b_deg: float = 22.5,
    b_prime_deg: float = -22.5,
    shots: int = 8192,
    depolarizing_error_p: float = 0.0,
    satellite: str = "micius",
    distance_km: float = 500.0,
    has_relay: bool = True,
    relay_altitude_km: float = 20.0,
    pointing_error_urad: float = 5.0,
    turbulence: str = "moderate",
    visibility_km: float = 20.0,
    seed: Optional[int] = None,
) -> Dict[str, Any]:
    """
    Executes Bell-State Generation, Entanglement Verification, CHSH Correlation Analysis,
    and Satellite Entanglement Distribution together in a single coherent backend call.
    """
    bell = simulate_bell_state(
        bell_state=bell_state,
        shots=shots,
        depolarizing_error_p=depolarizing_error_p,
        seed=seed,
    )
    verification = verify_entanglement(
        bell_state=bell_state,
        shots=shots,
        depolarizing_error_p=depolarizing_error_p,
        seed=None if seed is None else seed + 1,
    )
    chsh = run_chsh_analysis(
        bell_state=bell_state,
        a_deg=a_deg,
        a_prime_deg=a_prime_deg,
        b_deg=b_deg,
        b_prime_deg=b_prime_deg,
        shots=shots,
        depolarizing_error_p=depolarizing_error_p,
        seed=None if seed is None else seed + 2,
    )
    # Satellite scenario only applies to the 4 Bell states (fall back to phi_plus if a separable control state is selected)
    sat_bell = bell_state if bell_state in BELL_STATE_CATALOG else "phi_plus"
    satellite_dist = run_satellite_entanglement_distribution(
        bell_state=sat_bell,
        satellite=satellite,
        distance_km=distance_km,
        has_relay=has_relay,
        relay_altitude_km=relay_altitude_km,
        pointing_error_urad=pointing_error_urad,
        turbulence=turbulence,
        visibility_km=visibility_km,
        shots=shots,
        seed=None if seed is None else seed + 3,
    )
    return {
        "bell_state": bell,
        "verification": verification,
        "chsh": chsh,
        "satellite_distribution": satellite_dist,
        "qiskit_version": qiskit.__version__,
        "qiskit_aer_version": qiskit_aer.__version__,
        "simulator_backend": "qiskit_aer.AerSimulator",
    }
