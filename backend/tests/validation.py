"""
validation.py  -  checks for qaoa_error_decoder.py and syndrome_service.py
==========================================================================
Run all checks with a readable report:      python validation.py
Skip the slow QAOA runs:                    python validation.py --fast
Or with pytest:                             python -m pytest validation.py -q

Nothing here is a benchmark result; these are correctness checks of the maths, the physics formulas
and the safety rules (no hidden information to the decoder, no silent fallback, no hardware mislabelling).
"""

from __future__ import annotations

import inspect
import itertools
import math
import sys
import time

import numpy as np
import pytest

try:
    from . import qaoa_error_decoder as qd
    from . import syndrome_service as sv
except ImportError:
    try:
        from backend.quantum import qaoa_error_decoder as qd
        from backend.quantum import syndrome_service as sv
    except ImportError:
        import qaoa_error_decoder as qd
        import syndrome_service as sv


H74 = qd.hamming_parity_check_matrix(3)
SCN = sv.TwoHopScenario()
SLOW = set()                               # names of slow tests (they run QAOA); filled by the decorator below


def slow(fn):
    SLOW.add(fn.__name__)
    return fn


class FakeExecutor:
    """Returns fixed counts.  Used to prove there is no silent fallback and no hardware mislabelling."""
    def __init__(self, counts, is_hardware=False, name="fake_executor"):
        self._counts, self.is_hardware, self.name = counts, is_hardware, name

    def prepare(self, circuit, optimization_level=1):
        return circuit

    def run(self, circuit, shots):
        return dict(self._counts)


# =========================================================================================
# A. PHASE 1 STRUCTURE: 3 parameters, 9 binary variables, 27 configurations
# =========================================================================================

def test_phase1_problem_size():
    """3 decision parameters, 3 choices each -> 9 binary variables, 27 valid configurations, 512 bitstrings."""
    assert len(sv.DECISION_PARAMETERS) == 3 and sv.SIZES == (3, 3, 3)
    assert [p.name for p in sv.DECISION_PARAMETERS] == ["beam_divergence_angle", "pointing_control_mode",
                                                        "detector_gate_width"]
    cfgs = sv.all_configurations()
    assert len(cfgs) == 27 and len(set(cfgs)) == 27
    table = sv.build_metrics_table(SCN)
    q = qd.build_config_selection_qubo({c: m.objective for c, m in table.items()}, sv.SIZES)
    assert q.num_vars == 9
    X = qd.all_bitstrings(9)
    valid = [qd.bits_to_config(x, sv.SIZES) for x in X]
    assert sum(v is not None for v in valid) == 27 and len(X) == 512
    for c in cfgs:                                         # round trip config <-> bits
        assert qd.bits_to_config(qd.config_to_bits(c, sv.SIZES), sv.SIZES) == c


def test_config_qubo_equals_pairwise_fit_on_valid_states():
    """On every valid one-hot state the penalty is zero and the QUBO energy equals the fitted model."""
    table = sv.build_metrics_table(SCN)
    q = qd.build_config_selection_qubo({c: m.objective for c, m in table.items()}, sv.SIZES)
    for c in sv.all_configurations():
        e = qd.qubo_energy(q, qd.config_to_bits(c, sv.SIZES))
        assert e == pytest.approx(q.fitted_normalised[c], abs=1e-9)


def test_config_qubo_global_minimum_is_a_valid_configuration():
    """Penalty calibration: every invalid bitstring is worse than the best valid one."""
    table = sv.build_metrics_table(SCN)
    q = qd.build_config_selection_qubo({c: m.objective for c, m in table.items()}, sv.SIZES, margin=0.02)
    X = qd.all_bitstrings(9)
    E = qd.qubo_energies_batch(q, X)
    valid = np.array([qd.bits_to_config(x, sv.SIZES) is not None for x in X])
    assert qd.bits_to_config(X[int(np.argmin(E))], sv.SIZES) == q.qubo_best_config
    assert E[~valid].min() >= E[valid].min() + 0.02 - 1e-9


def test_config_qubo_ising_equivalence_all_512_bitstrings():
    """QUBO energy == Ising energy == <x|H_C|x> for all 512 bitstrings."""
    table = sv.build_metrics_table(SCN)
    q = qd.build_config_selection_qubo({c: m.objective for c, m in table.items()}, sv.SIZES)
    rep = qd.verify_ising_equivalence(q)
    assert rep["num_bitstrings"] == 512 and rep["equivalent"], rep


def test_pairwise_model_is_exact_when_cost_has_no_three_way_interaction():
    """A QUBO can represent additive + pairwise costs exactly (rank 19 of 27) ..."""
    rng = np.random.default_rng(5)
    f = [rng.normal(size=3) for _ in range(3)]
    g = {(0, 1): rng.normal(size=(3, 3)), (0, 2): rng.normal(size=(3, 3)), (1, 2): rng.normal(size=(3, 3))}
    cost = {(a, b, c): f[0][a] + f[1][b] + f[2][c] + g[(0, 1)][a, b] + g[(0, 2)][a, c] + g[(1, 2)][b, c]
            for a, b, c in itertools.product(range(3), repeat=3)}
    q = qd.build_config_selection_qubo(cost, sv.SIZES)
    assert q.model_rank == 19
    assert q.fit_max_abs_residual < 1e-9 and q.surrogate_preserves_optimum


def test_pairwise_model_cannot_represent_a_pure_three_way_cost():
    """... and it is NOT exact for a 3-way interaction; the residual is reported instead of hidden."""
    cost = {(a, b, c): float((a - 1) * (b - 1) * (c - 1)) for a, b, c in itertools.product(range(3), repeat=3)}
    q = qd.build_config_selection_qubo(cost, sv.SIZES)
    assert q.fit_max_abs_residual > 0.05


def test_real_cost_surrogate_report_matches_recomputation():
    table = sv.build_metrics_table(SCN)
    cost = {c: m.objective for c, m in table.items()}
    q = qd.build_config_selection_qubo(cost, sv.SIZES)
    y = np.array([(cost[c] - q.cost_min) / q.cost_span for c in sv.all_configurations()])
    f = np.array([q.fitted_normalised[c] for c in sv.all_configurations()])
    assert q.fit_max_abs_residual == pytest.approx(float(np.max(np.abs(y - f))))
    assert q.true_best_config == min(cost, key=cost.get)


# =========================================================================================
# B. TWO-HOP PHYSICAL CHANNEL MODEL
# =========================================================================================

def test_slant_range_geometry():
    """Zenith path = altitude difference; lower elevation = longer path."""
    assert sv.slant_range_m(20e3, 500e3, 90.0) == pytest.approx(480e3, rel=1e-9)
    assert sv.slant_range_m(0.0, 20e3, 90.0) == pytest.approx(20e3, rel=1e-9)
    assert sv.slant_range_m(20e3, 500e3, 20.0) > sv.slant_range_m(20e3, 500e3, 40.0) > 480e3


def test_beam_radius_far_field_and_waist():
    lam, th = 1550e-9, 10e-6
    assert sv.beam_radius_m(0.0, th, lam) == pytest.approx(lam / (math.pi * th))
    assert sv.beam_radius_m(700e3, th, lam) == pytest.approx(th * 700e3, rel=1e-3)


def test_aperture_coupling_limits():
    w, a = 0.3, 0.2
    assert sv.mean_aperture_coupling(w, a, 0.0) == pytest.approx(1 - math.exp(-2 * a * a / (w * w)))
    assert sv.mean_aperture_coupling(w, 5.0, 0.01) == pytest.approx(1.0, abs=1e-6)
    assert sv.mean_aperture_coupling(w, a, 0.2) < sv.mean_aperture_coupling(w, a, 0.05) < sv.mean_aperture_coupling(w, a, 0.0)


def test_aperture_coupling_matches_independent_photon_monte_carlo():
    """Closed form (non-central chi-square + quadrature) vs brute-force photon sampling with Gaussian pointing error."""
    w, a, sigma = 0.30, 0.25, 0.15
    rng = np.random.default_rng(1)
    n = 400_000
    centre = rng.normal(0.0, sigma, size=(n, 2))                       # pointing error of the beam centre
    photon = centre + rng.normal(0.0, w / 2.0, size=(n, 2))            # intensity exp(-2 rho^2 / w^2)
    mc = float(np.mean((photon ** 2).sum(axis=1) <= a * a))
    assert sv.mean_aperture_coupling(w, a, sigma) == pytest.approx(mc, abs=0.006)


def test_fading_average_matches_monte_carlo_and_jensen():
    x, ln_var = 2.0, 0.3
    rng = np.random.default_rng(2)
    z = rng.normal(size=400_000)
    irr = np.exp(math.sqrt(ln_var) * z - ln_var / 2.0)
    mc = float(np.mean(1.0 - np.exp(-x * irr)))
    got = sv.fading_averaged_detection(x, ln_var)
    assert got == pytest.approx(mc, abs=0.003)
    assert got < 1.0 - math.exp(-x)                                    # concavity (Jensen)
    assert sv.fading_averaged_detection(1e-6, ln_var) == pytest.approx(1e-6, rel=1e-3)   # single-photon regime


def test_atmosphere_units_and_column():
    """3.912/V is an extinction coefficient in 1/km (not dB/km)."""
    assert sv.kruse_kim_extinction_per_km(23.0, 550e-9) == pytest.approx(3.912 / 23.0, rel=1e-6)
    assert sv.kruse_kim_extinction_per_km(23.0, 1550e-9) < sv.kruse_kim_extinction_per_km(23.0, 550e-9)
    beta, H = 0.05, 7000.0
    expected = math.exp(-beta * 7.0 * (1 - math.exp(-20e3 / H)))
    assert sv.atmospheric_transmittance(beta, H, 0.0, 20e3, 90.0) == pytest.approx(expected, rel=1e-9)


def test_loss_budget_adds_up_and_probabilities_are_consistent():
    m = sv.evaluate_configuration((1, 1, 1), SCN)
    assert m.total_loss_db == pytest.approx(sum(m.loss_db.values()), abs=1e-9)
    assert 0 < m.p_signal < 1 and 0 < m.p_noise < 1
    assert m.p_click == pytest.approx(m.p_signal + m.p_noise - m.p_signal * m.p_noise)
    assert m.qber == pytest.approx((SCN.optical_error_rate * m.p_signal + 0.5 * m.p_noise) / (m.p_signal + m.p_noise))
    assert m.hop1_distance_m > 10 * m.hop2_distance_m                  # space hop is the long one


def test_channel_physics_trends():
    mode = sv.POINTING_MODES[1]
    base = sv.evaluate_channel(SCN, 10e-6, mode, 1.0e-9)
    import dataclasses
    noisy = sv.evaluate_channel(dataclasses.replace(SCN, background_count_rate_hz=50_000.0), 10e-6, mode, 1.0e-9)
    assert noisy.qber > base.qber and noisy.skr_bps < base.skr_bps     # more background -> worse
    g = [sv.evaluate_channel(SCN, 10e-6, mode, t) for t in sv.GATE_WIDTH_S]
    assert g[0].p_signal < g[1].p_signal < g[2].p_signal               # wider gate captures more signal ...
    assert g[0].p_noise < g[1].p_noise < g[2].p_noise                  # ... and more noise
    assert g[2].p_noise / g[0].p_noise == pytest.approx(3.0, rel=0.01)
    wide = sv.evaluate_channel(SCN, 20e-6, mode, 1.0e-9)
    narrow = sv.evaluate_channel(SCN, 5e-6, mode, 1.0e-9)
    assert narrow.total_loss_db < base.total_loss_db < wide.total_loss_db   # long hop: narrower beam collects more


def test_no_single_choice_dominates_every_parameter():
    """The landscape is a real trade-off, not a corner solution on all three axes."""
    table = sv.build_metrics_table(SCN)
    cost = {c: m.objective for c, m in table.items()}
    best = min(cost, key=cost.get)
    assert best[1] == 1                                                # mode B beats the extremes A and C here
    assert any(table[c].qber < table[best].qber for c in cost)         # best objective is not the minimum-QBER choice


# =========================================================================================
# C. CLASSICAL VS QAOA (PHASE 1)
# =========================================================================================

def test_classical_baselines_are_consistent():
    table = sv.build_metrics_table(SCN)
    cost = {c: m.objective for c, m in table.items()}
    ex = sv.classical_exhaustive_search(cost)
    assert ex["objective"] == min(cost.values()) and ex["physics_evaluations"] == 27
    cd = sv.classical_coordinate_descent(cost)
    assert cd["objective"] >= ex["objective"] - 1e-12
    q = qd.build_config_selection_qubo(cost, sv.SIZES)
    qe = sv.qubo_exact_search(q)
    assert qe["global_minimum_is_valid"] and qe["config"] == q.qubo_best_config


def test_config_circuit_structure():
    table = sv.build_metrics_table(SCN)
    q = qd.build_config_selection_qubo({c: m.objective for c, m in table.items()}, sv.SIZES)
    ising = qd.qubo_to_ising(q)
    qc, g, b = qd.build_qaoa_circuit(ising, layers=3)
    ops = qc.count_ops()
    assert qc.num_qubits == 9 and len(g) == 3 and len(b) == 3
    assert len(ising.J) <= 36                                           # at most C(9,2) pair couplings
    assert ops["h"] == 9 and ops["rx"] == 27 and ops["rzz"] == 3 * len(ising.J)


@slow
def test_phase1_qaoa_returns_a_measured_valid_candidate():
    cfg = qd.QAOAConfig(layers=2, shots=512, final_shots=2048, max_iterations=40, restarts=1, seed=3, cvar_alpha=0.25)
    rep = sv.run_phase1_comparison(SCN, cfg)
    p = rep["problem"]
    assert (p["num_decision_parameters"], p["num_binary_variables"], p["num_valid_configurations"]) == (3, 9, 27)
    names = [r["method"] for r in rep["methods"]]
    assert names == ["classical_exhaustive", "classical_coordinate_descent", "qubo_exact_bruteforce",
                     "qaoa_best_sampled_by_qubo_energy", "qaoa_most_frequent_valid_sample"]
    d = rep["qaoa_detail"]
    assert d["num_qubits"] == 9 and d["is_hardware"] is False and d["backend_name"].startswith("qiskit_aer")
    assert d["success"] and tuple(d["selected_config"]) in sv.all_configurations()
    valid = [c for c in d["candidates"] if c["valid"]]
    assert d["selected_qubo_energy"] <= min(c["qubo_energy"] for c in valid) + 1e-12
    assert d["uniform_probability_per_state"] == pytest.approx(1 / 512)
    assert rep["methods"][0]["rank_among_27"] == 1


@slow
def test_phase1_qaoa_is_reproducible():
    cfg = qd.QAOAConfig(layers=1, shots=256, final_shots=512, max_iterations=15, restarts=1, seed=9, cvar_alpha=0.25)
    table = sv.build_metrics_table(SCN)
    q = qd.build_config_selection_qubo({c: m.objective for c, m in table.items()}, sv.SIZES)
    a = qd.solve_config_selection_qaoa(q, cfg)
    b = qd.solve_config_selection_qaoa(q, cfg)
    assert a.candidates == b.candidates and a.optimal_gammas == b.optimal_gammas


def test_no_silent_fallback_when_no_valid_configuration_is_measured():
    table = sv.build_metrics_table(SCN)
    q = qd.build_config_selection_qubo({c: m.objective for c, m in table.items()}, sv.SIZES)
    fake = FakeExecutor({"0" * 9: 1000})                               # only the invalid all-zero bitstring
    res = qd.solve_config_selection_qaoa(q, qd.QAOAConfig(layers=1, restarts=1, max_iterations=10, final_shots=1000), fake)
    assert res.success is False and res.selected_config is None and res.modal_config is None
    rep = sv.run_phase1_comparison(SCN, qd.QAOAConfig(layers=1, restarts=1, max_iterations=10, final_shots=1000), fake)
    qaoa_rows = [r for r in rep["methods"] if r["method"].startswith("qaoa")]
    assert all(r["selected_config"] is None and r["success"] is False for r in qaoa_rows)


def test_hardware_flag_is_never_invented():
    assert qd.AerExecutor().is_hardware is False
    table = sv.build_metrics_table(SCN)
    q = qd.build_config_selection_qubo({c: m.objective for c, m in table.items()}, sv.SIZES)
    counts = {"".join(str(b) for b in qd.config_to_bits((1, 1, 1), sv.SIZES)[::-1]): 500}
    sim = qd.solve_config_selection_qaoa(q, qd.QAOAConfig(layers=1, restarts=1, max_iterations=10, final_shots=500),
                                         FakeExecutor(counts, is_hardware=False))
    assert sim.is_hardware is False and sim.selected_config == (1, 1, 1)
    hw = qd.solve_config_selection_qaoa(q, qd.QAOAConfig(layers=1, restarts=1, max_iterations=10, final_shots=500),
                                        FakeExecutor(counts, is_hardware=True, name="some_ibm_backend"))
    assert hw.is_hardware is True and hw.backend_name == "some_ibm_backend"


# =========================================================================================
# D. SYNDROME DECODING
# =========================================================================================

def _direct_energy(H, s, lam, A, e, ks):
    total = lam * int(np.sum(e))
    for j in range(H.shape[0]):
        total += A * (int(H[j] @ e) - int(s[j]) - 2 * int(ks[j])) ** 2
    return total


def _aux_values(q, x):
    return [sum((2 ** b) * int(x[v]) for b, v in enumerate(layout)) for layout in q.aux_layout]


def test_hamming_matrix():
    assert H74.shape == (3, 7) and H74[:, 4].tolist() == [1, 0, 1]


@pytest.mark.parametrize("s", list(itertools.product([0, 1], repeat=3)))
def test_syndrome_qubo_equals_textbook_energy(s):
    s = np.array(s)
    q = qd.build_syndrome_qubo(H74, s, lam=1.0)
    X = qd.all_bitstrings(q.num_vars)
    E = qd.qubo_energies_batch(q, X)
    for idx in range(0, len(X), 37):
        x = X[idx]
        assert E[idx] == pytest.approx(_direct_energy(H74, s, q.lam, q.penalty, x[:7], _aux_values(q, x)), abs=1e-9)


@pytest.mark.parametrize("s", list(itertools.product([0, 1], repeat=3)))
def test_syndrome_ground_state_is_minimum_weight_solution(s):
    s = np.array(s)
    q = qd.build_syndrome_qubo(H74, s)
    X = qd.all_bitstrings(q.num_vars)
    E = qd.qubo_energies_batch(q, X)
    classical = sv.classical_min_weight_decode(H74, s)
    assert E.min() == pytest.approx(q.lam * classical["weight"])
    for x in X[np.isclose(E, E.min())]:
        assert np.array_equal(qd.syndrome(H74, x[:7]), s) and int(x[:7].sum()) == classical["weight"]


def test_syndrome_ising_equivalence():
    q = qd.build_syndrome_qubo(H74, qd.syndrome(H74, np.array([0, 0, 0, 0, 1, 0, 0])))
    assert qd.verify_ising_equivalence(q)["equivalent"]


def test_syndrome_penalty_bound_on_random_sparse_matrices():
    rng = np.random.default_rng(3)
    checked = 0
    while checked < 6:
        H = (rng.random((3, 6)) < 0.55).astype(int)
        if (H.sum(axis=1) == 0).any():
            continue
        s = qd.syndrome(H, (rng.random(6) < 0.3).astype(int))
        q = qd.build_syndrome_qubo(H, s)
        if q.num_vars > 16:
            continue
        X = qd.all_bitstrings(q.num_vars)
        best = X[int(np.argmin(qd.qubo_energies_batch(q, X)))]
        assert np.array_equal(qd.syndrome(H, best[:6]), s)
        assert int(best[:6].sum()) == sv.classical_min_weight_decode(H, s)["weight"]
        checked += 1


def test_empty_check_with_nonzero_syndrome_is_rejected():
    with pytest.raises(ValueError):
        qd.build_syndrome_qubo(np.array([[1, 1, 0], [0, 0, 0]]), np.array([0, 1]))


def test_decoder_receives_no_hidden_information():
    assert list(inspect.signature(qd.decode_syndrome_qaoa).parameters) == ["H", "s", "config", "executor"]
    assert "e_true" not in inspect.getsource(qd.decode_syndrome_qaoa)
    called = {}

    def spy(H, d):
        called["args"] = (H, d)
        return {"error_estimate": [0] * 7}

    x = np.array([1, 0, 1, 1, 0, 0, 1])
    y = x.copy()
    y[2] ^= 1
    sv.reconcile_block(x, y, H74, spy)
    assert len(called["args"]) == 2 and np.array_equal(called["args"][1], qd.syndrome(H74, x ^ y))


@slow
def test_qaoa_decodes_single_errors_on_hamming74():
    cfg = qd.QAOAConfig(layers=2, shots=1024, final_shots=4096, max_iterations=60, restarts=1, seed=5)
    for pos in (0, 3, 6):
        e_true = np.zeros(7, dtype=int)
        e_true[pos] = 1
        res = qd.decode_syndrome_qaoa(H74, qd.syndrome(H74, e_true), cfg)
        assert res.executed_quantum and res.num_qubits == 7 + res.num_aux_vars and res.is_hardware is False
        assert res.syndrome_consistent and res.error_estimate == e_true.tolist()


@slow
def test_syndrome_qaoa_is_reproducible():
    cfg = qd.QAOAConfig(layers=1, shots=512, final_shots=1024, max_iterations=20, restarts=1, seed=9)
    s = qd.syndrome(H74, np.array([0, 1, 0, 0, 0, 0, 0]))
    a, b = qd.decode_syndrome_qaoa(H74, s, cfg), qd.decode_syndrome_qaoa(H74, s, cfg)
    assert a.counts_top == b.counts_top and a.optimal_gammas == b.optimal_gammas


def test_zero_syndrome_skip_runs_no_circuit():
    res = qd.decode_syndrome_qaoa(H74, np.zeros(3, dtype=int), qd.QAOAConfig(skip_zero_syndrome=True))
    assert not res.executed_quantum and res.error_estimate == [0] * 7


def test_hamming74_double_errors_are_miscorrected():
    wrong = 0
    for a, b in itertools.combinations(range(7), 2):
        e = np.zeros(7, dtype=int)
        e[[a, b]] = 1
        wrong += sv.classical_min_weight_decode(H74, qd.syndrome(H74, e))["error_estimate"] != e.tolist()
    assert wrong == 21


# =========================================================================================
# E. CHANNEL -> SIFTED KEY -> SYNDROME PIPELINE
# =========================================================================================

def test_sifted_key_sampling_matches_analytic_qber_and_is_reproducible():
    m = sv.evaluate_configuration((1, 1, 1), SCN)
    a, b, info = sv.sample_sifted_keys(m, 300_000, seed=4)
    assert float(np.mean(a != b)) == pytest.approx(m.qber, abs=0.002)
    a2, b2, _ = sv.sample_sifted_keys(m, 300_000, seed=4)
    assert np.array_equal(a, a2) and np.array_equal(b, b2) and info["pulses_needed"] > 300_000


def test_reconcile_block_metrics_and_leakage():
    x = np.array([1, 0, 1, 1, 0, 0, 1])
    y = x.copy()
    y[4] ^= 1
    r = sv.reconcile_block(x, y, H74, sv.make_classical_decoder())
    assert r["syndrome_leakage_bits"] == 3 and r["errors_before"] == 1 and r["errors_after"] == 0
    assert r["key_identical_after_reconciliation"] and r["incorrectly_corrected_bits"] == 0


@slow
def test_hybrid_pipeline_end_to_end():
    cfg = qd.QAOAConfig(layers=1, shots=256, final_shots=1024, max_iterations=15, restarts=1, seed=7,
                        skip_zero_syndrome=True)
    rep = sv.run_syndrome_comparison_for_configuration((0, 1, 2), SCN, num_blocks=8, qaoa_config=cfg)
    assert set(rep["methods"]) == {"classical_min_weight", "qaoa"} and rep["num_blocks"] == 8
    q = rep["methods"]["qaoa"]
    assert q["quantum_circuits_executed"] <= 8 and q["syndrome_leakage_bits_total"] == 24


# =========================================================================================
# Runner
# =========================================================================================

def run_all(fast: bool = False) -> bool:
    """Plain runner (parametrised tests are expanded by hand) with a readable PASS/FAIL report."""
    ok = True
    t_all = time.perf_counter()
    for name, fn in list(globals().items()):
        if not name.startswith("test_") or not callable(fn):
            continue
        if fast and name in SLOW:
            print(f"SKIP  {name}")
            continue
        marks = getattr(fn, "pytestmark", [])
        cases = [()]
        if marks and any(m.name == "parametrize" for m in marks):
            m = [m for m in marks if m.name == "parametrize"][0]
            cases = [(v,) for v in m.args[1]]
        for args in cases:
            t0 = time.perf_counter()
            label = name + (f"[{args[0]}]" if args else "")
            try:
                fn(*args)
                print(f"PASS  {label}  ({time.perf_counter() - t0:.1f}s)")
            except Exception as exc:                                     # noqa: BLE001
                ok = False
                print(f"FAIL  {label}: {type(exc).__name__}: {exc}")
    print(f"\n{'ALL CHECKS PASSED' if ok else 'SOME CHECKS FAILED'}  ({time.perf_counter() - t_all:.1f}s)")
    return ok


if __name__ == "__main__":
    sys.exit(0 if run_all(fast="--fast" in sys.argv) else 1)
