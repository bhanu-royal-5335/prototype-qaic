"""
Verification Suite for Independent Entanglement, Bell-State & CHSH Module
=========================================================================
Tests Qiskit + Qiskit AerSimulator behavior across:
1. All 4 Bell states (Phi+, Phi-, Psi+, Psi-) + separable controls
2. Exact statevectors and AerSimulator Born-rule outcome distributions
3. Partial trace (rho_A, rho_B), Schmidt coefficients, von Neumann entropy,
   concurrence, negativity, and Aer stabilizer Bell-state fidelity
4. Depolarizing / Werner noise degradation
5. CHSH correlations, canonical & optimal S, classical bound (2), quantum max (2*sqrt(2))
6. Satellite-assisted entanglement distribution (LEO -> HAP -> Ground vs Direct)
7. FastAPI HTTP endpoints via TestClient
"""

import math
try:
    import pytest
except ImportError:
    pytest = None
from fastapi.testclient import TestClient

from backend.main import app
from backend.quantum.entanglement import (
    BELL_STATE_CATALOG,
    CLASSICAL_BOUND,
    QUANTUM_MAXIMUM,
    run_all_entanglement_modules,
    run_chsh_analysis,
    run_satellite_entanglement_distribution,
    simulate_bell_state,
    verify_entanglement,
)


def _parametrize_bells(fn):
    if pytest is not None:
        return pytest.mark.parametrize("bell_id", ["phi_plus", "phi_minus", "psi_plus", "psi_minus"])(fn)
    return fn


@_parametrize_bells
def test_four_bell_states_statevector_and_counts(bell_id):
    res = simulate_bell_state(bell_state=bell_id, shots=4096, seed=42)
    assert res["bell_state"] == bell_id
    assert res["shots"] == 4096
    assert sum(res["counts"].values()) == 4096
    assert math.isclose(res["statevector"]["norm"], 1.0, abs_tol=1e-5)

    expected_sv = BELL_STATE_CATALOG[bell_id]["ideal_statevector"]
    for idx, amp in enumerate(res["statevector"]["amplitudes"]):
        assert math.isclose(amp["real"], expected_sv[idx], abs_tol=1e-4)
        assert math.isclose(amp["imag"], 0.0, abs_tol=1e-4)

    if bell_id.startswith("phi"):
        assert res["counts"]["00"] + res["counts"]["11"] == 4096
        assert res["counts"]["01"] == 0 and res["counts"]["10"] == 0
        assert 0.44 < res["probabilities"]["00"] < 0.56
        assert 0.44 < res["probabilities"]["11"] < 0.56
    else:
        assert res["counts"]["01"] + res["counts"]["10"] == 4096
        assert res["counts"]["00"] == 0 and res["counts"]["11"] == 0
        assert 0.44 < res["probabilities"]["01"] < 0.56
        assert 0.44 < res["probabilities"]["10"] < 0.56

    assert "OPENQASM 2.0" in res["circuit"]["openqasm"]


@_parametrize_bells
def test_entanglement_verification_maximally_entangled(bell_id):
    res = verify_entanglement(bell_state=bell_id, shots=4096, seed=123)
    assert res["is_entangled"] is True
    assert res["classification"] == "Maximally Entangled"
    assert math.isclose(res["density_matrix"]["trace"], 1.0, abs_tol=1e-5)
    assert math.isclose(res["density_matrix"]["purity"], 1.0, abs_tol=1e-4)
    assert math.isclose(res["partial_trace"]["rho_a_trace"], 1.0, abs_tol=1e-5)
    assert math.isclose(res["partial_trace"]["rho_a_purity"], 0.5, abs_tol=1e-4)
    assert math.isclose(res["partial_trace"]["rho_a_real"][0][0], 0.5, abs_tol=1e-4)
    assert math.isclose(res["partial_trace"]["rho_a_real"][1][1], 0.5, abs_tol=1e-4)
    assert math.isclose(res["partial_trace"]["rho_a_real"][0][1], 0.0, abs_tol=1e-4)
    assert math.isclose(res["metrics"]["von_neumann_entropy_a_bits"], 1.0, abs_tol=1e-3)
    assert math.isclose(res["metrics"]["concurrence"], 1.0, abs_tol=1e-3)
    assert math.isclose(res["metrics"]["negativity"], 0.5, abs_tol=1e-3)
    assert math.isclose(res["metrics"]["ideal_fidelity"], 1.0, abs_tol=1e-3)
    assert res["metrics"]["bell_state_fidelity"] > 0.99


def test_separable_control_and_depolarizing_noise():
    sep = verify_entanglement(bell_state="separable_pp", shots=2048, seed=7)
    assert sep["is_entangled"] is False
    assert math.isclose(sep["metrics"]["von_neumann_entropy_a_bits"], 0.0, abs_tol=1e-3)
    assert math.isclose(sep["metrics"]["concurrence"], 0.0, abs_tol=1e-3)
    assert math.isclose(sep["metrics"]["negativity"], 0.0, abs_tol=1e-3)
    assert math.isclose(sep["partial_trace"]["rho_a_purity"], 1.0, abs_tol=1e-3)

    # Werner state at p=0.5 (visibility=0.5) has concurrence=0.25, fidelity=0.625, CHSH max ~ 1.414 (no violation)
    noisy = verify_entanglement(bell_state="phi_plus", shots=4096, depolarizing_error_p=0.5, seed=9)
    assert math.isclose(noisy["metrics"]["ideal_fidelity"], 0.625, abs_tol=1e-3)
    assert math.isclose(noisy["metrics"]["concurrence"], 0.25, abs_tol=1e-3)
    assert 0.55 < noisy["metrics"]["bell_state_fidelity"] < 0.70

    noisy_chsh = run_chsh_analysis(bell_state="phi_plus", shots=4096, depolarizing_error_p=0.5, seed=9)
    assert noisy_chsh["inequality_violated"] is False
    assert noisy_chsh["s_abs"] < CLASSICAL_BOUND


@_parametrize_bells
def test_chsh_violation_all_bell_states(bell_id):
    defaults = BELL_STATE_CATALOG[bell_id]["default_angles"]
    res = run_chsh_analysis(
        bell_state=bell_id,
        a_deg=defaults["a_deg"],
        a_prime_deg=defaults["a_prime_deg"],
        b_deg=defaults["b_deg"],
        b_prime_deg=defaults["b_prime_deg"],
        shots=8192,
        seed=42,
    )
    assert res["inequality_violated"] is True
    assert res["s_abs"] > 2.65
    assert res["s_abs"] <= QUANTUM_MAXIMUM + 0.15  # statistical finite-shot slack
    assert math.isclose(abs(res["s_theoretical"]), QUANTUM_MAXIMUM, abs_tol=1e-3)
    assert len(res["pairs"]) == 4
    assert len(res["angle_sweep"]) > 10


def test_satellite_entanglement_distribution_and_endpoints():
    sat = run_satellite_entanglement_distribution(
        bell_state="phi_plus",
        satellite="micius",
        distance_km=500.0,
        has_relay=True,
        shots=4096,
        seed=42,
    )
    assert sat["metrics"]["total_loss_db"] > 0.0
    assert sat["metrics"]["coincidence_rate_cps"] > 0.0
    assert sat["metrics"]["chsh_violated"] is True
    assert sat["metrics"]["bell_state_fidelity"] > 0.90
    assert len(sat["distance_sweep"]) == 8
    assert sat["link_budget"]["loss_savings_db"] >= 0.0

    bundle = run_all_entanglement_modules(shots=1024, seed=1)
    assert set(bundle.keys()) >= {"bell_state", "verification", "chsh", "satellite_distribution"}

    client = TestClient(app)
    r_info = client.get("/api/entanglement/info")
    assert r_info.status_code == 200
    assert len(r_info.json()["bell_states"]) == 4

    r_bell = client.post("/api/entanglement/bell-state", json={"bell_state": "psi_minus", "shots": 1024, "seed": 5})
    assert r_bell.status_code == 200
    assert r_bell.json()["bell_state"] == "psi_minus"

    r_ver = client.post("/api/entanglement/verify", json={"bell_state": "phi_plus", "shots": 1024, "seed": 5})
    assert r_ver.status_code == 200
    assert r_ver.json()["is_entangled"] is True

    r_chsh = client.post(
        "/api/entanglement/chsh",
        json={"bell_state": "phi_plus", "a_deg": 0, "a_prime_deg": 45, "b_deg": 22.5, "b_prime_deg": -22.5, "shots": 2048, "seed": 5},
    )
    assert r_chsh.status_code == 200
    assert r_chsh.json()["inequality_violated"] is True

    r_sat = client.post("/api/entanglement/satellite-distribution", json={"bell_state": "phi_plus", "shots": 1024, "seed": 5})
    assert r_sat.status_code == 200
    assert r_sat.json()["metrics"]["coincidence_rate_cps"] > 0

    r_bad = client.post("/api/entanglement/bell-state", json={"bell_state": "invalid_state"})
    assert r_bad.status_code == 400


if __name__ == "__main__":
    for _bell in ["phi_plus", "phi_minus", "psi_plus", "psi_minus"]:
        test_four_bell_states_statevector_and_counts(_bell)
        test_entanglement_verification_maximally_entangled(_bell)
        test_chsh_violation_all_bell_states(_bell)
        _v = verify_entanglement(_bell, shots=4096, seed=123)
        _d = BELL_STATE_CATALOG[_bell]["default_angles"]
        _c = run_chsh_analysis(_bell, _d["a_deg"], _d["a_prime_deg"], _d["b_deg"], _d["b_prime_deg"], shots=8192, seed=42)
        print(
            f"{_bell}: S_abs={_c['s_abs']:.3f} (theo={abs(_c['s_theoretical']):.3f}), "
            f"F_aer={_v['metrics']['bell_state_fidelity']:.4f}, "
            f"S(rhoA)={_v['metrics']['von_neumann_entropy_a_bits']:.3f}"
        )
    test_separable_control_and_depolarizing_noise()
    test_satellite_entanglement_distribution_and_endpoints()
    _sat = run_satellite_entanglement_distribution(shots=4096, seed=42)
    print("SAT 500km relay metrics:", _sat["metrics"])
    for _row in _sat["distance_sweep"]:
        print("  sweep:", _row)
    print("ALL ENTANGLEMENT TESTS PASSED!")
