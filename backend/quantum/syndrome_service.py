"""
syndrome_service.py  -  classical / physical side of the hybrid prototype
=========================================================================
  1. Two-hop physical channel model     LEO satellite --(hop 1)--> HAP relay --(hop 2)--> ground station (Bob)
  2. The 3 decision parameters          beam divergence, pointing-control mode, detector gate width
                                        (3 choices each -> 27 configurations -> 9 one-hot binary variables)
  3. Classical optimisers               exhaustive search, coordinate descent, exact QUBO brute force
  4. Phase 1 comparison                 classical vs QAOA (Aer) on the same 27-configuration problem
  5. Syndrome service                   sifted keys from the channel -> blocks -> syndromes -> decoders -> metrics

Every number below that is not derived from physics is an ASSUMPTION and is marked "ASSUMPTION".
Replace them with measured / mission values before using results outside this prototype.

Security rule kept here: the decoder is called with (H, d) only, where d = H(x_alice xor y_bob) is
public syndrome information.  True error positions are used only by the evaluation code, after decoding.

Run:  python syndrome_service.py
"""

from __future__ import annotations

import itertools
import math
import time
from dataclasses import dataclass
from typing import Any, Callable, Dict, List, Optional, Sequence, Tuple

import numpy as np
from scipy.special import erf
from scipy.stats import ncx2

try:                                   # inside a package:  quantum.syndrome_service
    from . import qaoa_error_decoder as qd
except ImportError:                    # standalone: both files in one folder
    import qaoa_error_decoder as qd


# =========================================================================================
# 1. DECISION PARAMETERS  (the three parameters from the project table)
# =========================================================================================

@dataclass(frozen=True)
class DecisionParameter:
    name: str
    symbol: str
    choices: Tuple[str, ...]
    why_it_matters: str


@dataclass(frozen=True)
class PointingMode:
    """ASSUMPTION: illustrative control-loop figures.  Better pointing costs insertion loss and link duty cycle."""
    label: str
    residual_jitter_rad: float          # RMS pointing error per axis
    insertion_loss_db: float            # extra optical loss per hop (beacon splitter, steering mirror, ...)
    duty_cycle: float                   # fraction of time the link is usable (acquisition / tracking overhead)
    description: str


BEAM_DIVERGENCE_RAD: Tuple[float, ...] = (5e-6, 10e-6, 20e-6)      # ASSUMPTION: half-angle (1/e^2) Low / Medium / High
GATE_WIDTH_S: Tuple[float, ...] = (0.5e-9, 1.0e-9, 1.5e-9)         # from the project table: 0.5 / 1.0 / 1.5 ns
POINTING_MODES: Tuple[PointingMode, ...] = (
    PointingMode("Mode A", 3.0e-6, 0.0, 0.98, "open-loop / coarse pointing"),
    PointingMode("Mode B", 1.2e-6, 0.4, 0.93, "beacon closed-loop tracking"),
    PointingMode("Mode C", 0.5e-6, 1.0, 0.85, "beacon + fast steering mirror"),
)

DECISION_PARAMETERS: Tuple[DecisionParameter, ...] = (
    DecisionParameter("beam_divergence_angle", "theta_b", ("Low", "Medium", "High"),
                      "Controls beam spreading and sensitivity to pointing errors."),
    DecisionParameter("pointing_control_mode", "-", ("Mode A", "Mode B", "Mode C"),
                      "Represents alternative alignment-control configurations."),
    DecisionParameter("detector_gate_width", "t_g", ("0.5 ns", "1.0 ns", "1.5 ns"),
                      "Balances signal detection against background counts."),
)
SIZES: Tuple[int, ...] = (3, 3, 3)                                   # 3 parameters x 3 choices = 9 binary variables
Config = Tuple[int, int, int]


def all_configurations() -> List[Config]:
    return [tuple(c) for c in itertools.product(*[range(k) for k in SIZES])]          # 27 of them


def describe_configuration(cfg: Config) -> Dict[str, str]:
    return {p.name: p.choices[i] for p, i in zip(DECISION_PARAMETERS, cfg)}


def config_label(cfg: Config) -> str:
    return " / ".join(p.choices[i] for p, i in zip(DECISION_PARAMETERS, cfg))


# =========================================================================================
# 2. TWO-HOP PHYSICAL CHANNEL MODEL
# =========================================================================================

EARTH_RADIUS_M = 6_371_000.0


@dataclass
class TwoHopScenario:
    # geometry
    satellite_altitude_m: float = 500e3
    hap_altitude_m: float = 20e3
    satellite_elevation_at_hap_deg: float = 40.0       # ASSUMPTION
    hap_elevation_at_ground_deg: float = 45.0          # ASSUMPTION
    # optics
    wavelength_m: float = 1550e-9
    hap_receiver_radius_m: float = 0.15                # ASSUMPTION: 30 cm telescope on the HAP
    ground_receiver_radius_m: float = 0.50             # ASSUMPTION: 1 m ground telescope
    relay_efficiency: float = 0.85                     # ASSUMPTION: passive relay insertion efficiency (no state disturbance)
    visibility_km: float = 23.0                        # clear air
    scale_height_m: float = 7000.0
    scintillation_index_hop1: float = 0.01             # ASSUMPTION: weak (space -> stratosphere)
    scintillation_index_hop2: float = 0.05             # ASSUMPTION: weak (stratosphere -> ground)
    # source and detector
    mean_photon_number: float = 0.6
    detector_efficiency: float = 0.8
    clock_rate_hz: float = 100e6
    optical_error_rate: float = 0.015                  # misalignment + polarisation error on signal photons
    background_count_rate_hz: float = 1000.0           # ASSUMPTION: night, narrow filter
    dark_count_rate_hz: float = 100.0
    timing_jitter_rms_s: float = 0.35e-9               # ASSUMPTION: detector + synchronisation jitter
    # post-processing
    ec_efficiency: float = 1.16
    # objective  (minimise)  cost = qber_weight * QBER  -  skr_weight * log10(SKR [bit/s])
    qber_weight: float = 100.0
    skr_weight: float = 1.0
    skr_floor_bps: float = 1e-3


@dataclass
class ChannelMetrics:
    divergence_rad: float
    pointing_jitter_rad: float
    gate_width_s: float
    hop1_distance_m: float
    hop2_distance_m: float
    beam_radius_hop1_m: float
    beam_radius_hop2_m: float
    loss_db: Dict[str, float]
    total_loss_db: float
    p_signal: float
    p_noise: float
    p_click: float
    optical_error_rate: float
    qber: float
    sifted_rate_bps: float
    secret_fraction: float
    skr_bps: float
    objective: float

    def to_dict(self) -> Dict[str, Any]:
        return dict(self.__dict__)


def slant_range_m(observer_alt_m: float, target_alt_m: float, elevation_deg: float) -> float:
    """Distance from an observer to a target at higher altitude, given the elevation angle at the observer."""
    ro = EARTH_RADIUS_M + observer_alt_m
    rs = EARTH_RADIUS_M + target_alt_m
    s = math.sin(math.radians(elevation_deg))
    return -ro * s + math.sqrt((ro * s) ** 2 + rs ** 2 - ro ** 2)


def kruse_kim_extinction_per_km(visibility_km: float, wavelength_m: float) -> float:
    """Sea-level extinction coefficient beta [1/km]  (T = exp(-beta * L_km)).  Kim/Kruse visibility model."""
    V = visibility_km
    if V > 50:
        q = 1.6
    elif V > 6:
        q = 1.3
    elif V > 1:
        q = 0.16 * V + 0.34
    elif V > 0.5:
        q = V - 0.5
    else:
        q = 0.0
    return (3.912 / V) * (wavelength_m * 1e9 / 550.0) ** (-q)


def atmospheric_transmittance(beta_per_km: float, scale_height_m: float, alt_low_m: float,
                              alt_high_m: float, elevation_deg: float) -> float:
    """Exponential-atmosphere column between two altitudes, slant factor 1/sin(elevation) (flat-earth approximation)."""
    column_km = (scale_height_m / 1000.0) * (math.exp(-alt_low_m / scale_height_m) - math.exp(-alt_high_m / scale_height_m))
    return math.exp(-beta_per_km * column_km / math.sin(math.radians(elevation_deg)))


def beam_radius_m(distance_m: float, divergence_rad: float, wavelength_m: float) -> float:
    """Gaussian beam 1/e^2 radius at distance L for far-field half-angle theta (diffraction-limited waist)."""
    w0 = wavelength_m / (math.pi * divergence_rad)
    return math.sqrt(w0 ** 2 + (divergence_rad * distance_m) ** 2)


_LAG_X, _LAG_W = np.polynomial.laguerre.laggauss(48)
_GH_X, _GH_W = np.polynomial.hermite.hermgauss(48)


def mean_aperture_coupling(w: float, a: float, jitter_at_receiver_m: float) -> float:
    """
    Mean fraction of a Gaussian beam (1/e^2 radius w) collected by a circular aperture of radius a when the beam
    centre is displaced by a 2-D Gaussian pointing error (RMS jitter_at_receiver_m per axis).
      collected(r) = P[ chi^2_2(nc = r^2/sb2) <= a^2/sb2 ],   sb2 = w^2/4   (exact: non-central chi-square)
      r^2 ~ Exponential(mean 2 s^2)  ->  averaged with Gauss-Laguerre quadrature.
    """
    sb2 = w * w / 4.0
    if jitter_at_receiver_m <= 0.0:
        return float(1.0 - math.exp(-2.0 * a * a / (w * w)))
    r2 = 2.0 * jitter_at_receiver_m ** 2 * _LAG_X
    nc = np.maximum(r2 / sb2, 1e-12)
    return float(np.sum(_LAG_W * ncx2.cdf(a * a / sb2, df=2, nc=nc)))


def fading_averaged_detection(x: float, ln_variance: float) -> float:
    """E[1 - exp(-x I)] for log-normal irradiance I with E[I] = 1 and Var[ln I] = ln_variance."""
    if ln_variance <= 1e-12:
        return float(-math.expm1(-x))
    s = math.sqrt(ln_variance)
    irr = np.exp(s * math.sqrt(2.0) * _GH_X - ln_variance / 2.0)
    return float(np.sum(_GH_W * (-np.expm1(-x * irr))) / math.sqrt(math.pi))


def binary_entropy(p: float) -> float:
    if p <= 0.0 or p >= 1.0:
        return 0.0
    return float(-p * math.log2(p) - (1 - p) * math.log2(1 - p))


def evaluate_channel(scn: TwoHopScenario, divergence_rad: float, mode: PointingMode,
                     gate_width_s: float) -> ChannelMetrics:
    """Full two-hop evaluation for one setting of the three decision parameters."""
    # --- geometry ------------------------------------------------------------------------------
    L1 = slant_range_m(scn.hap_altitude_m, scn.satellite_altitude_m, scn.satellite_elevation_at_hap_deg)
    L2 = slant_range_m(0.0, scn.hap_altitude_m, scn.hap_elevation_at_ground_deg)
    w1 = beam_radius_m(L1, divergence_rad, scn.wavelength_m)
    w2 = beam_radius_m(L2, divergence_rad, scn.wavelength_m)

    # --- transmittances ------------------------------------------------------------------------
    T1_geo = mean_aperture_coupling(w1, scn.hap_receiver_radius_m, mode.residual_jitter_rad * L1)
    T2_geo = mean_aperture_coupling(w2, scn.ground_receiver_radius_m, mode.residual_jitter_rad * L2)
    beta = kruse_kim_extinction_per_km(scn.visibility_km, scn.wavelength_m)
    T1_atm = atmospheric_transmittance(beta, scn.scale_height_m, scn.hap_altitude_m,
                                       scn.satellite_altitude_m, scn.satellite_elevation_at_hap_deg)
    T2_atm = atmospheric_transmittance(beta, scn.scale_height_m, 0.0, scn.hap_altitude_m,
                                       scn.hap_elevation_at_ground_deg)
    T_ctrl = 10.0 ** (-2.0 * mode.insertion_loss_db / 10.0)                         # once per hop
    T_total = T1_geo * T1_atm * scn.relay_efficiency * T2_geo * T2_atm * T_ctrl

    def db(t: float) -> float:
        return -10.0 * math.log10(t)

    loss_db = {"hop1_geometric_and_pointing": db(T1_geo), "hop1_atmosphere": db(T1_atm),
               "relay_insertion": db(scn.relay_efficiency), "hop2_geometric_and_pointing": db(T2_geo),
               "hop2_atmosphere": db(T2_atm), "pointing_control_optics": db(T_ctrl)}

    # --- detection -----------------------------------------------------------------------------
    x = scn.mean_photon_number * scn.detector_efficiency * T_total
    ln_var = math.log1p(scn.scintillation_index_hop1) + math.log1p(scn.scintillation_index_hop2)
    gate_capture = float(erf(gate_width_s / (2.0 * math.sqrt(2.0) * scn.timing_jitter_rms_s)))
    p_signal = gate_capture * fading_averaged_detection(x, ln_var)
    p_noise = float(-math.expm1(-(scn.background_count_rate_hz + scn.dark_count_rate_hz) * gate_width_s))
    p_click = p_signal + p_noise - p_signal * p_noise
    qber = (scn.optical_error_rate * p_signal + 0.5 * p_noise) / (p_signal + p_noise)

    # --- key rate (asymptotic, single-photon formula; decoy states / finite-key NOT modelled) -----------
    secret_fraction = max(0.0, 1.0 - scn.ec_efficiency * binary_entropy(qber) - binary_entropy(qber))
    sifted_rate = 0.5 * scn.clock_rate_hz * mode.duty_cycle * p_click
    skr = sifted_rate * secret_fraction
    objective = scn.qber_weight * qber - scn.skr_weight * math.log10(max(skr, scn.skr_floor_bps))

    return ChannelMetrics(
        divergence_rad=divergence_rad, pointing_jitter_rad=mode.residual_jitter_rad, gate_width_s=gate_width_s,
        hop1_distance_m=L1, hop2_distance_m=L2, beam_radius_hop1_m=w1, beam_radius_hop2_m=w2,
        loss_db=loss_db, total_loss_db=db(T_total), p_signal=p_signal, p_noise=p_noise, p_click=p_click,
        optical_error_rate=scn.optical_error_rate, qber=qber, sifted_rate_bps=sifted_rate,
        secret_fraction=secret_fraction, skr_bps=skr, objective=objective)


def evaluate_configuration(cfg: Config, scn: TwoHopScenario) -> ChannelMetrics:
    return evaluate_channel(scn, BEAM_DIVERGENCE_RAD[cfg[0]], POINTING_MODES[cfg[1]], GATE_WIDTH_S[cfg[2]])


def build_metrics_table(scn: TwoHopScenario) -> Dict[Config, ChannelMetrics]:
    """The 27 physical evaluations."""
    return {cfg: evaluate_configuration(cfg, scn) for cfg in all_configurations()}


# =========================================================================================
# 3. CLASSICAL OPTIMISERS
# =========================================================================================

def classical_exhaustive_search(cost: Dict[Config, float]) -> Dict[str, Any]:
    t0 = time.perf_counter()
    best = min(cost, key=cost.get)
    return {"config": best, "objective": cost[best], "physics_evaluations": len(cost),
            "execution_time_s": time.perf_counter() - t0}


def classical_coordinate_descent(cost: Dict[Config, float], start: Config = (1, 1, 1)) -> Dict[str, Any]:
    """Greedy one-parameter-at-a-time improvement from `start` until no single change helps."""
    t0 = time.perf_counter()
    touched = {start}
    cur = start
    improved = True
    while improved:
        improved = False
        for p in range(3):
            best_v, best_c = cur[p], cost[cur]
            for v in range(SIZES[p]):
                cand = tuple(v if q == p else cur[q] for q in range(3))
                touched.add(cand)
                if cost[cand] < best_c - 1e-12:
                    best_v, best_c = v, cost[cand]
            if best_v != cur[p]:
                cur = tuple(best_v if q == p else cur[q] for q in range(3))
                improved = True
    return {"config": cur, "objective": cost[cur], "physics_evaluations": len(touched),
            "execution_time_s": time.perf_counter() - t0}


def qubo_exact_search(qubo: "qd.ConfigSelectionQUBO") -> Dict[str, Any]:
    """Brute force over all 2^9 = 512 bitstrings of the QUBO (separates surrogate error from QAOA error)."""
    t0 = time.perf_counter()
    X = qd.all_bitstrings(qubo.num_vars)
    E = qd.qubo_energies_batch(qubo, X)
    best = int(np.argmin(E))
    cfg = qd.bits_to_config(X[best], qubo.sizes)
    return {"config": cfg, "qubo_energy": float(E[best]), "global_minimum_is_valid": cfg is not None,
            "execution_time_s": time.perf_counter() - t0}


# =========================================================================================
# 4. PHASE 1 COMPARISON  (classical vs QAOA on the same 27 configurations)
# =========================================================================================

PHASE1_QAOA_CONFIG = qd.QAOAConfig(layers=3, shots=1024, final_shots=2048, max_iterations=150,
                                   restarts=3, seed=7, cvar_alpha=0.25)


def _row(method: str, cfg: Optional[Config], table: Dict[Config, ChannelMetrics], rank: Dict[Config, int],
         best_obj: float, **extra: Any) -> Dict[str, Any]:
    row: Dict[str, Any] = {"method": method, "config_indices": list(cfg) if cfg else None,
                           "selected_config": config_label(cfg) if cfg else None}
    if cfg is not None:
        m = table[cfg]
        row.update({"true_objective": m.objective, "gap_to_true_optimum": m.objective - best_obj,
                    "rank_among_27": rank[cfg], "found_true_optimum": rank[cfg] == 1,
                    "qber_percent": 100.0 * m.qber, "skr_bps": m.skr_bps, "total_loss_db": m.total_loss_db})
    row.update(extra)
    return row


def run_phase1_comparison(scenario: Optional[TwoHopScenario] = None, qaoa_config: Optional[qd.QAOAConfig] = None,
                          executor: Optional[Any] = None) -> Dict[str, Any]:
    """
    Same problem, same cost table, four solvers.  QAOA picks only from its own measurements (valid one-hot
    bitstrings ranked by QUBO energy); the physical cost table is used afterwards, for evaluation only.
    """
    scn = scenario or TwoHopScenario()
    t0 = time.perf_counter()
    table = build_metrics_table(scn)
    table_time = time.perf_counter() - t0
    cost = {c: m.objective for c, m in table.items()}
    order = sorted(cost, key=cost.get)
    rank = {c: i + 1 for i, c in enumerate(order)}
    best_obj = cost[order[0]]

    qubo = qd.build_config_selection_qubo(cost, SIZES)
    rows: List[Dict[str, Any]] = []

    ex = classical_exhaustive_search(cost)
    rows.append(_row("classical_exhaustive", ex["config"], table, rank, best_obj,
                     physics_evaluations=ex["physics_evaluations"], execution_time_s=table_time + ex["execution_time_s"]))
    cd = classical_coordinate_descent(cost)
    rows.append(_row("classical_coordinate_descent", cd["config"], table, rank, best_obj,
                     physics_evaluations=cd["physics_evaluations"], execution_time_s=cd["execution_time_s"]))
    qe = qubo_exact_search(qubo)
    rows.append(_row("qubo_exact_bruteforce", qe["config"], table, rank, best_obj,
                     qubo_energy=qe["qubo_energy"], execution_time_s=qe["execution_time_s"]))

    q = qd.solve_config_selection_qaoa(qubo, qaoa_config or PHASE1_QAOA_CONFIG, executor)
    shared = dict(backend=q.backend_name, is_hardware=q.is_hardware, num_qubits=q.num_qubits,
                  circuit_depth=q.circuit_depth, shots=q.final_shots, layers=q.layers,
                  optimizer_iterations=q.optimizer_evaluations, execution_time_s=q.execution_time_s,
                  probability_valid=q.probability_valid, probability_on_qubo_optimum=q.probability_on_qubo_optimum,
                  uniform_probability_per_state=q.uniform_probability_per_state)
    rows.append(_row("qaoa_best_sampled_by_qubo_energy", q.selected_config, table, rank, best_obj,
                     success=q.success, probability_of_selected=q.probability_selected, **shared))
    rows.append(_row("qaoa_most_frequent_valid_sample", q.modal_config, table, rank, best_obj,
                     success=q.success, probability_of_selected=q.probability_modal, **shared))

    return {
        "problem": {"decision_parameters": [p.name for p in DECISION_PARAMETERS], "num_decision_parameters": 3,
                    "num_binary_variables": qubo.num_vars, "num_valid_configurations": len(cost),
                    "num_bitstrings": 2 ** qubo.num_vars, "one_hot_penalty": qubo.penalty,
                    "qubo_model_rank": qubo.model_rank, "qubo_fit_rms_residual": qubo.fit_rms_residual,
                    "qubo_fit_max_abs_residual": qubo.fit_max_abs_residual,
                    "qubo_preserves_true_optimum": qubo.surrogate_preserves_optimum,
                    "physics_evaluations_needed_to_build_qubo": len(cost),
                    "note": "The QUBO is fitted to all 27 physical evaluations, so building it costs as many "
                            "evaluations as exhaustive search; a QAOA advantage is not demonstrated here."},
        "channel_geometry": {"hop1_distance_km": table[(1, 1, 1)].hop1_distance_m / 1e3,
                             "hop2_distance_km": table[(1, 1, 1)].hop2_distance_m / 1e3},
        "methods": rows,
        "qaoa_detail": q.to_dict(),
        "metrics_table": {config_label(c): m.to_dict() for c, m in table.items()},
    }


# =========================================================================================
# 5. SYNDROME SERVICE: sifted keys from the channel -> blocks -> syndromes -> decoders
# =========================================================================================

def sample_sifted_keys(metrics: ChannelMetrics, num_sifted_bits: int, seed: int = 1
                       ) -> Tuple[np.ndarray, np.ndarray, Dict[str, float]]:
    """
    Event-level sampling of the sifted key for a given channel setting (no need to simulate ~1e8 empty pulses).
    Each sifted event is a signal click with probability p_signal/(p_signal + p_noise): Bob's bit is then wrong
    with probability optical_error_rate; otherwise it is a noise click and Bob's bit is wrong with probability 1/2.
    Returns (alice_sifted, bob_sifted, info).
    """
    rng = np.random.default_rng(int(seed))
    alice = rng.integers(0, 2, size=num_sifted_bits)
    p_sig_event = metrics.p_signal / (metrics.p_signal + metrics.p_noise)
    is_signal = rng.random(num_sifted_bits) < p_sig_event
    err_prob = np.where(is_signal, metrics.optical_error_rate, 0.5)
    bob = alice ^ (rng.random(num_sifted_bits) < err_prob).astype(int)
    pulses_needed = num_sifted_bits / (0.5 * metrics.p_click)
    return alice.astype(int), bob.astype(int), {
        "signal_event_fraction": float(p_sig_event), "analytic_qber": metrics.qber,
        "pulses_needed": pulses_needed,
        "link_time_needed_s": num_sifted_bits / max(metrics.sifted_rate_bps, 1e-12)}


def split_into_blocks(x: np.ndarray, y: np.ndarray, block_length: int) -> Tuple[np.ndarray, np.ndarray]:
    nb = len(x) // block_length
    return (np.asarray(x[:nb * block_length]).reshape(nb, block_length),
            np.asarray(y[:nb * block_length]).reshape(nb, block_length))


def classical_min_weight_decode(H: np.ndarray, s: np.ndarray, lam: float = 1.0,
                                penalty: Optional[float] = None) -> Dict[str, Any]:
    """Exact minimum-weight syndrome decoding by increasing-weight enumeration.  Inputs: H and s only."""
    H = (np.asarray(H, dtype=int) % 2)
    s = (np.asarray(s, dtype=int) % 2)
    n = H.shape[1]
    t0 = time.perf_counter()
    for w in range(n + 1):
        solutions = []
        for comb in itertools.combinations(range(n), w):
            e = np.zeros(n, dtype=int)
            e[list(comb)] = 1
            if np.array_equal(qd.syndrome(H, e), s):
                solutions.append(e)
        if solutions:
            qubo = qd.build_syndrome_qubo(H, s, lam=lam, penalty=penalty)
            return {"error_estimate": solutions[0].tolist(), "weight": w, "num_min_weight_solutions": len(solutions),
                    "syndrome_consistent": True, "energy_projected": qd.projected_energy(qubo, solutions[0]),
                    "execution_time_s": time.perf_counter() - t0, "method": "classical_min_weight_exact"}
    raise ValueError("syndrome is not in the column space of H: no solution exists")


def evaluate_decoding(e_true: np.ndarray, e_hat: np.ndarray) -> Dict[str, Any]:
    """Uses the TRUE error vector.  Call only after decoding, for scoring."""
    e_true = np.asarray(e_true, dtype=int)
    e_hat = np.asarray(e_hat, dtype=int)
    residual = e_true ^ e_hat
    return {"errors_before": int(e_true.sum()), "errors_after": int(residual.sum()),
            "corrected_bits": int(((e_true == 1) & (e_hat == 1)).sum()),
            "incorrectly_corrected_bits": int(((e_true == 0) & (e_hat == 1)).sum()),
            "block_success": bool(residual.sum() == 0)}


def reconcile_block(x_alice: np.ndarray, y_bob: np.ndarray, H: np.ndarray,
                    decoder: Callable[[np.ndarray, np.ndarray], Dict[str, Any]]) -> Dict[str, Any]:
    """
    Alice publishes s_A = H x_A (leaks m bits).  Bob computes d = s_A xor H y_B.
    The decoder gets (H, d) only.  Bob flips the bits in e_hat.  Scoring uses e_true afterwards.
    """
    d = qd.syndrome(H, x_alice) ^ qd.syndrome(H, y_bob)
    out = decoder(H, d)
    e_hat = np.asarray(out["error_estimate"], dtype=int)
    metrics = evaluate_decoding(x_alice ^ y_bob, e_hat)
    metrics["key_identical_after_reconciliation"] = bool(np.array_equal(y_bob ^ e_hat, x_alice))
    metrics["syndrome_leakage_bits"] = int(H.shape[0])
    metrics["decoder_output"] = out
    return metrics


def make_classical_decoder(lam: float = 1.0) -> Callable[[np.ndarray, np.ndarray], Dict[str, Any]]:
    return lambda H, d: classical_min_weight_decode(H, d, lam=lam)


def make_qaoa_decoder(config: Optional[qd.QAOAConfig] = None, executor: Optional[Any] = None
                      ) -> Callable[[np.ndarray, np.ndarray], Dict[str, Any]]:
    cfg = config or qd.QAOAConfig()

    def _decode(H: np.ndarray, d: np.ndarray) -> Dict[str, Any]:
        res = qd.decode_syndrome_qaoa(H, d, cfg, executor)
        out = res.to_dict()
        out["method"] = "qaoa_" + res.backend_name
        return out

    return _decode


def compare_decoders(blocks_alice: np.ndarray, blocks_bob: np.ndarray, H: np.ndarray,
                     qaoa_config: Optional[qd.QAOAConfig] = None, executor: Optional[Any] = None,
                     include_qaoa: bool = True) -> Dict[str, Any]:
    """Classical and QAOA decoders on the same blocks and the same syndromes."""
    cfg = qaoa_config or qd.QAOAConfig()
    decoders = {"classical_min_weight": make_classical_decoder(cfg.lam)}
    if include_qaoa:
        decoders["qaoa"] = make_qaoa_decoder(cfg, executor)

    n_blocks, n = blocks_alice.shape
    total_bits = n_blocks * n
    initial_errors = int(np.sum(blocks_alice != blocks_bob))
    report: Dict[str, Any] = {"num_blocks": int(n_blocks), "block_length": int(n), "parity_checks": int(H.shape[0]),
                              "initial_errors": initial_errors, "initial_qber": initial_errors / max(1, total_bits),
                              "methods": {}}
    optimum_cache: Dict[Tuple[int, ...], List[int]] = {}
    for name, dec in decoders.items():
        agg = {"errors_after": 0, "corrected": 0, "wrong": 0, "ok": 0, "energy": 0.0, "time": 0.0, "evals": 0,
               "circuits": 0, "depth": 0, "qubits": 0, "shots": 0, "p_sum": 0.0, "p_n": 0}
        per_block = []
        for b in range(n_blocks):
            r = reconcile_block(blocks_alice[b], blocks_bob[b], H, dec)
            out = r["decoder_output"]
            agg["errors_after"] += r["errors_after"]
            agg["corrected"] += r["corrected_bits"]
            agg["wrong"] += r["incorrectly_corrected_bits"]
            agg["ok"] += int(r["block_success"])
            agg["energy"] += float(out.get("energy_projected", 0.0))
            agg["time"] += float(out.get("execution_time_s", 0.0))
            if name == "qaoa":
                agg["evals"] += int(out["optimizer_evaluations"])
                agg["circuits"] += int(out["executed_quantum"])
                agg["depth"] = max(agg["depth"], int(out["circuit_depth"]))
                agg["qubits"] = int(out["num_qubits"])
                agg["shots"] = int(out["final_shots"])
                if out["executed_quantum"]:
                    d = qd.syndrome(H, blocks_alice[b]) ^ qd.syndrome(H, blocks_bob[b])
                    key = tuple(int(v) for v in d)
                    if key not in optimum_cache:
                        optimum_cache[key] = classical_min_weight_decode(H, d, cfg.lam)["error_estimate"]
                    agg["p_sum"] += next((c["probability"] for c in out["candidates"]
                                          if c["error_vector"] == optimum_cache[key]), 0.0)
                    agg["p_n"] += 1
            per_block.append({k: v for k, v in r.items() if k != "decoder_output"})
        report["methods"][name] = {
            "decoded_errors": agg["errors_after"], "decoded_qber": agg["errors_after"] / max(1, total_bits),
            "decoding_success_rate": agg["ok"] / max(1, n_blocks), "corrected_bits": agg["corrected"],
            "incorrectly_corrected_bits": agg["wrong"], "mean_objective_energy": agg["energy"] / max(1, n_blocks),
            "total_execution_time_s": agg["time"], "syndrome_leakage_bits_total": int(H.shape[0] * n_blocks),
            "num_qubits": agg["qubits"] or None, "max_circuit_depth": agg["depth"] or None,
            "shots_per_block": agg["shots"] or None, "optimizer_evaluations_total": agg["evals"] or None,
            "quantum_circuits_executed": agg["circuits"] if name == "qaoa" else None,
            "mean_probability_on_exact_optimum": (agg["p_sum"] / agg["p_n"]) if agg["p_n"] else None,
            "uniform_sampling_probability_on_optimum": (2.0 ** (-n)) if name == "qaoa" else None,
            "per_block": per_block}
    return report


def run_syndrome_comparison_for_configuration(cfg: Config, scenario: Optional[TwoHopScenario] = None,
                                              num_blocks: int = 30, hamming_r: int = 3, seed: int = 11,
                                              qaoa_config: Optional[qd.QAOAConfig] = None,
                                              executor: Optional[Any] = None) -> Dict[str, Any]:
    """Channel setting -> sifted keys at that QBER -> Hamming blocks -> classical vs QAOA decoding."""
    scn = scenario or TwoHopScenario()
    m = evaluate_configuration(cfg, scn)
    H = qd.hamming_parity_check_matrix(hamming_r)
    n = H.shape[1]
    a, b, info = sample_sifted_keys(m, num_blocks * n, seed)
    A, B = split_into_blocks(a, b, n)
    qcfg = qaoa_config or qd.QAOAConfig(layers=2, shots=1024, final_shots=4096, max_iterations=60,
                                        restarts=1, seed=7, skip_zero_syndrome=True)
    rep = compare_decoders(A, B, H, qcfg, executor)
    rep["configuration"] = config_label(cfg)
    rep["analytic_qber"] = m.qber
    rep["sifted_key_info"] = info
    return rep


# =========================================================================================
# 6. DEMO
# =========================================================================================

if __name__ == "__main__":
    scn = TwoHopScenario()
    rep = run_phase1_comparison(scn)
    p = rep["problem"]
    print(f"Decision parameters: {p['num_decision_parameters']} | binary variables: {p['num_binary_variables']} | "
          f"configurations: {p['num_valid_configurations']} | bitstrings: {p['num_bitstrings']}")
    g = rep["channel_geometry"]
    print(f"Two-hop geometry: hop 1 = {g['hop1_distance_km']:.0f} km (satellite -> HAP), "
          f"hop 2 = {g['hop2_distance_km']:.1f} km (HAP -> ground)")
    print(f"QUBO fit: rank {p['qubo_model_rank']}, max residual {p['qubo_fit_max_abs_residual']:.4f}, "
          f"preserves true optimum: {p['qubo_preserves_true_optimum']}, penalty {p['one_hot_penalty']:.3f}\n")
    print(f"{'method':36s} {'configuration':26s} {'rank':>4s} {'QBER%':>6s} {'SKR bit/s':>10s} {'time s':>7s}")
    for r in rep["methods"]:
        if r["selected_config"] is None:
            print(f"{r['method']:36s} NO VALID CONFIGURATION MEASURED")
            continue
        print(f"{r['method']:36s} {r['selected_config']:26s} {r['rank_among_27']:>4d} {r['qber_percent']:6.2f} "
              f"{r['skr_bps']:10.1f} {r['execution_time_s']:7.2f}")
    q = rep["qaoa_detail"]
    print(f"\nQAOA: backend={q['backend_name']} hardware={q['is_hardware']} qubits={q['num_qubits']} "
          f"depth={q['circuit_depth']} shots={q['final_shots']} evaluations={q['optimizer_evaluations']}")
    print(f"      P(valid one-hot) = {q['probability_valid']:.3f} | P(QUBO optimum) = {q['probability_on_qubo_optimum']:.4f} "
          f"(uniform sampling would give {q['uniform_probability_per_state']:.4f})")
    print("\nDecoding at the QAOA-selected configuration (Hamming(7,4) blocks):")
    best_cfg = tuple(rep["methods"][3]["config_indices"] or rep["methods"][0]["config_indices"])
    dec = run_syndrome_comparison_for_configuration(best_cfg, scn, num_blocks=30)
    print(f"  configuration {dec['configuration']} | analytic QBER {100 * dec['analytic_qber']:.2f}% | "
          f"sampled initial QBER {100 * dec['initial_qber']:.2f}%")
    for name, m in dec["methods"].items():
        print(f"  {name:22s} decoded QBER {100 * m['decoded_qber']:.2f}% | success {m['decoding_success_rate']:.2f} | "
              f"corrected {m['corrected_bits']} | wrong flips {m['incorrectly_corrected_bits']} | "
              f"circuits {m['quantum_circuits_executed']}")
