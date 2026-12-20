export type BellStateId = 'phi_plus' | 'phi_minus' | 'psi_plus' | 'psi_minus';
export type EntanglementStateId = BellStateId | 'separable_00' | 'separable_pp';

export type SimulatorGroup = 'bb84' | 'entanglement';
export type EntanglementSubmodule =
  | 'overview'
  | 'bell-state'
  | 'verification'
  | 'chsh'
  | 'satellite';

export interface ComplexEntry {
  real: number;
  imag: number;
  magnitude: number;
  phase_deg: number;
  text: string;
}

export interface CircuitGate {
  gate: 'H' | 'X' | 'Z' | 'I' | 'CX' | 'NOISE' | 'MEASURE' | string;
  qubits: number[];
  column: number;
  label: string;
}

export interface BellStateCatalogItem {
  id: EntanglementStateId;
  symbol: string;
  ket: string;
  equation: string;
  label: string;
  description: string;
  ideal_statevector: number[];
  stabilizers?: string[];
  default_angles?: {
    a_deg: number;
    a_prime_deg: number;
    b_deg: number;
    b_prime_deg: number;
  };
  chsh_formula?: string;
  is_entangled_ideal: boolean;
}

export interface EntanglementInfoResponse {
  qiskit_version: string;
  qiskit_aer_version: string;
  simulator_backend: string;
  classical_bound: number;
  quantum_maximum: number;
  bell_states: BellStateCatalogItem[];
  comparison_states: BellStateCatalogItem[];
  satellites: Array<{
    id: string;
    name: string;
    altitude_km: number;
    norad_id: number;
  }>;
  qubit_convention: string;
}

export interface BellStateResponse {
  bell_state: EntanglementStateId;
  symbol: string;
  ket: string;
  equation: string;
  label: string;
  description: string;
  shots: number;
  depolarizing_error: number;
  circuit: {
    num_qubits: number;
    num_clbits: number;
    qubit_labels: string[];
    gates: CircuitGate[];
    openqasm: string;
    text_diagram: string;
  };
  statevector: {
    amplitudes: Array<
      ComplexEntry & {
        basis: string;
        ket: string;
        ideal_probability: number;
      }
    >;
    vector_text: string;
    norm: number;
    ket_expression: string;
    note: string;
  };
  counts: Record<string, number>;
  probabilities: Record<string, number>;
  ideal_probabilities: Record<string, number>;
  histogram: Array<{
    outcome: string;
    ket: string;
    count: number;
    probability: number;
    ideal_probability: number;
  }>;
  simulator_backend: string;
  qiskit_version: string;
  qiskit_aer_version: string;
}

export interface StabilizerMeasurement {
  expectation: number;
  std_error: number;
  shots: number;
  counts: Record<string, number>;
}

export interface EntanglementVerificationResponse {
  bell_state: EntanglementStateId;
  symbol: string;
  ket: string;
  equation: string;
  shots: number;
  depolarizing_error: number;
  density_matrix: {
    labels: string[];
    entries: ComplexEntry[][];
    real_matrix: number[][];
    trace: number;
    purity: number;
  };
  partial_trace: {
    method: string;
    traced_out_subsystem_A: string;
    traced_out_subsystem_B: string;
    block_b0: number[][];
    block_b1: number[][];
    rho_a: ComplexEntry[][];
    rho_a_real: number[][];
    rho_b: ComplexEntry[][];
    rho_b_real: number[][];
    rho_a_eigenvalues: number[];
    rho_b_eigenvalues: number[];
    schmidt_coefficients: number[];
    rho_a_trace: number;
    rho_a_purity: number;
  };
  metrics: {
    von_neumann_entropy_a_bits: number;
    von_neumann_entropy_b_bits: number;
    joint_entropy_bits: number;
    purity: number;
    reduced_purity_a: number;
    concurrence: number;
    negativity: number;
    partial_transpose_eigenvalues: number[];
    ideal_fidelity: number;
    bell_state_fidelity: number;
    fidelity_std_error: number;
    quantum_mutual_info_bits: number;
  };
  stabilizers: Record<'XX' | 'YY' | 'ZZ', StabilizerMeasurement>;
  target_stabilizers: string[];
  is_entangled: boolean;
  classification: string;
  classification_badge: string;
  severity: 'success' | 'info' | 'warning';
  simulator_backend: string;
}

export interface ChshPairResult {
  id: string;
  label: string;
  alice_deg: number;
  bob_deg: number;
  angle_diff_deg: number;
  correlation: number;
  std_error: number;
  theoretical_correlation: number;
  counts: Record<string, number>;
  probabilities: Record<string, number>;
  shots: number;
}

export interface ChshAnalysisResponse {
  bell_state: EntanglementStateId;
  symbol: string;
  ket: string;
  shots: number;
  depolarizing_error: number;
  settings: {
    a_deg: number;
    a_prime_deg: number;
    b_deg: number;
    b_prime_deg: number;
  };
  pairs: ChshPairResult[];
  s_value: number;
  s_abs: number;
  s_signed_exact: number;
  s_formula: string;
  s_canonical: number;
  s_canonical_formula: string;
  s_theoretical: number;
  s_theoretical_canonical: number;
  s_std_error: number;
  classical_bound: number;
  quantum_maximum: number;
  quantum_maximum_exact: number;
  inequality_violated: boolean;
  violation_margin: number;
  sigma_above_classical: number;
  status_message: string;
  comparison_bars: Array<{
    label: string;
    value: number;
    kind: 'classical' | 'simulated' | 'quantum';
  }>;
  angle_sweep: Array<{
    theta_deg: number;
    s_value: number;
    abs_s: number;
    classical_upper: number;
    classical_lower: number;
    quantum_upper: number;
    quantum_lower: number;
  }>;
  simulator_backend: string;
}

export interface SatelliteDistanceSweepPoint {
  distance_km: number;
  relay_loss_db: number;
  direct_loss_db: number;
  relay_chsh_s: number;
  direct_chsh_s: number;
  relay_fidelity: number;
  direct_fidelity: number;
  relay_coincidence_cps: number;
  direct_coincidence_cps: number;
  classical_bound: number;
}

export interface SatelliteEntanglementResponse {
  bell_state: BellStateId;
  symbol: string;
  ket: string;
  satellite: {
    id: string;
    name: string;
    altitude_km: number;
    norad_id: number;
  };
  architecture: {
    has_relay: boolean;
    mode_label: string;
    leo_altitude_km: number;
    hap_altitude_km: number;
    link1_distance_km: number;
    link2_distance_km: number;
  };
  link_budget: {
    geometric_loss_db: number;
    atmospheric_loss_db: number;
    pointing_loss_db: number;
    turbulence_loss_db: number;
    relay_loss_db: number;
    total_loss_db: number;
    direct_loss_db: number;
    loss_savings_db: number;
    transmittance: number;
  };
  metrics: {
    total_loss_db: number;
    coincidence_rate_cps: number;
    accidental_rate_cps: number;
    direct_coincidence_rate_cps: number;
    visibility: number;
    depolarizing_error: number;
    chsh_s: number;
    chsh_s_signed: number;
    chsh_std_error: number;
    chsh_violated: boolean;
    bell_state_fidelity: number;
    ideal_werner_fidelity: number;
    entropy_a_bits: number;
    concurrence: number;
    direct_chsh_s_theory: number;
    direct_fidelity_theory: number;
  };
  chsh: ChshAnalysisResponse;
  verification: EntanglementVerificationResponse;
  distance_sweep: SatelliteDistanceSweepPoint[];
  shots: number;
  notes: string[];
  simulator_backend: string;
}

export interface RunAllEntanglementResponse {
  bell_state: BellStateResponse;
  verification: EntanglementVerificationResponse;
  chsh: ChshAnalysisResponse;
  satellite_distribution: SatelliteEntanglementResponse;
  qiskit_version: string;
  qiskit_aer_version: string;
  simulator_backend: string;
}

export interface EntanglementConfig {
  bell_state: EntanglementStateId;
  a_deg: number;
  a_prime_deg: number;
  b_deg: number;
  b_prime_deg: number;
  shots: number;
  depolarizing_error: number;
  satellite: string;
  distance_km: number;
  has_relay: boolean;
  relay_altitude_km: number;
  pointing_error_urad: number;
  turbulence: 'low' | 'moderate' | 'high';
  visibility_km: number;
}
