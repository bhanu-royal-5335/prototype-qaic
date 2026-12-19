"""
FastAPI Hybrid Quantum-Classical Optimization Router (QUBO + Qiskit QAOA + Aer)
==============================================================================
Exposes:
- POST /api/optimization/qaoa               : Run QUBO -> Ising -> QAOA -> AerSimulator
- GET  /api/optimization/hardware-readiness : Return Qiskit Aer & QPU readiness metadata
"""

import qiskit
import qiskit_aer
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field
from typing import List, Optional

from ..models.schemas import ChannelParameters
from ..quantum.qaoa_optimizer import run_hybrid_qaoa_optimization, DECISION_VARIABLES
from ..quantum import qaoa_error_decoder as qd
from ..quantum import syndrome_service as sv

router = APIRouter(prefix="/api/optimization", tags=["Hybrid QUBO & QAOA Optimization"])


class QaoaOptimizationRequest(BaseModel):
    parameters: Optional[ChannelParameters] = Field(
        default=None,
        description="Channel parameters to optimize around (uses nominal defaults if omitted)"
    )
    qaoa_layers: int = Field(3, ge=1, le=5, description="QAOA circuit depth p (layers)")
    shots: int = Field(1024, ge=256, le=4096, description="Shots per AerSimulator evaluation")
    max_iterations: int = Field(60, ge=15, le=120, description="Max COBYLA classical optimizer iterations")
    seed: int = Field(42, ge=0, le=999999, description="Simulator PRNG seed")
    min_skr_kbps: float = Field(5.0, ge=0.1, le=200.0, description="Minimum required Secret Key Rate constraint (kbps)")
    max_qber_percent: float = Field(11.0, ge=1.0, le=20.0, description="Maximum allowable QBER threshold (%)")


@router.post("/qaoa")
def run_qaoa_optimization(payload: QaoaOptimizationRequest):
    """
    Executes the full Hybrid Quantum-Classical Optimization pipeline:
    1. Problem Processing & 6-variable QUBO matrix formulation from FSO-QKD physics
    2. Exact QUBO -> Ising Hamiltonian mapping (SparsePauliOp)
    3. Parameterized QAOA circuit construction & transpilation
    4. COBYLA variational loop executed on Qiskit AerSimulator
    5. Comparison across Baseline, Classical Coordinate Descent, Exact QUBO, and QAOA
    """
    try:
        base_params = payload.parameters or ChannelParameters()
        return run_hybrid_qaoa_optimization(
            base_params=base_params,
            qaoa_layers=payload.qaoa_layers,
            shots=payload.shots,
            max_iterations=payload.max_iterations,
            seed=payload.seed,
            min_skr_kbps=payload.min_skr_kbps,
            max_qber_percent=payload.max_qber_percent
        )
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"QAOA optimization failed: {str(e)}"
        )


@router.get("/hardware-readiness")
def get_hardware_readiness():
    """
    Returns Qiskit & Qiskit Aer runtime status and QPU hardware readiness documentation.
    """
    return {
        "qiskit_version": qiskit.__version__,
        "qiskit_aer_version": qiskit_aer.__version__,
        "simulator_backend": "qiskit_aer.AerSimulator",
        "num_decision_qubits": len(DECISION_VARIABLES),
        "decision_variables": DECISION_VARIABLES,
        "gate_set": ["H", "RX", "RZ", "RZZ", "Measure"],
        "ibm_quantum_compatible": True,
        "runtime_primitive": "qiskit_ibm_runtime.SamplerV2",
        "architecture_flow": [
            "1. Frontend (React + Vite / 3D Studio) -> FastAPI POST /api/optimization/qaoa",
            "2. Python Backend (FastAPI) -> Physical Channel Cost & 6x6 QUBO Matrix Q",
            "3. Quantum Layer (Qiskit) -> QUBO to Ising SparsePauliOp -> p-layer QAOA Circuit",
            "4. Execution (Qiskit AerSimulator / QPU) -> COBYLA Loop & Measurement Counts -> Results"
        ],
        "migration_steps": [
            "Install qiskit-ibm-runtime and configure IBM Quantum API token.",
            "Replace AerSimulator() with backend = service.least_busy(min_num_qubits=6, simulator=False).",
            "Transpile the parameterized QAOA circuit with optimization_level=3 for the target QPU coupling map.",
            "Execute via SamplerV2(mode=backend) inside a Qiskit Runtime Session for low-latency COBYLA iterations."
        ]
    }


def _scenario_from_params(params: Optional[ChannelParameters]) -> sv.TwoHopScenario:
    if params is None:
        return sv.TwoHopScenario()
    return sv.TwoHopScenario(
        satellite_altitude_m=params.satellite_altitude * 1e3,
        hap_altitude_m=params.relay_altitude * 1e3,
        wavelength_m=params.wavelength * 1e-9,
        ground_receiver_radius_m=params.receiver_aperture / 2.0,
        relay_efficiency=params.relay_efficiency,
        visibility_km=max(params.visibility, 0.5),
        detector_efficiency=params.detector_efficiency,
        optical_error_rate=params.optical_error_rate,
    )


class ThreeParamQaoaRequest(BaseModel):
    parameters: Optional[ChannelParameters] = None
    layers: int = Field(2, ge=1, le=4, description="QAOA circuit depth p")
    shots: int = Field(512, ge=128, le=4096, description="Shots per COBYLA evaluation")
    final_shots: int = Field(1024, ge=256, le=8192, description="Shots for final sampling")
    max_iterations: int = Field(40, ge=10, le=200, description="COBYLA iterations per restart")
    restarts: int = Field(1, ge=1, le=5, description="Optimizer restarts")
    seed: int = Field(7, ge=0, le=999999, description="Simulator PRNG seed")
    cvar_alpha: float = Field(0.25, gt=0.05, le=1.0, description="CVaR tail fraction")


class SyndromeDecodeRequest(BaseModel):
    parameters: Optional[ChannelParameters] = None
    config_indices: List[int] = Field(
        default=[1, 1, 1],
        min_length=3,
        max_length=3,
        description="Selected [beam_divergence, pointing_mode, gate_width] indices (0..2 each)"
    )
    num_blocks: int = Field(12, ge=1, le=50, description="Number of Hamming(7,4) blocks to reconcile")
    hamming_r: int = Field(3, ge=3, le=3, description="Hamming parity-check parameter r (r=3 -> Hamming(7,4))")
    layers: int = Field(1, ge=1, le=3, description="QAOA circuit depth p")
    shots: int = Field(512, ge=128, le=4096, description="Shots per COBYLA evaluation")
    final_shots: int = Field(1024, ge=256, le=8192, description="Final shots per block")
    max_iterations: int = Field(30, ge=10, le=120, description="COBYLA iterations per block")
    seed: int = Field(11, ge=0, le=999999, description="PRNG seed")
    skip_zero_syndrome: bool = Field(True, description="Skip circuit execution when syndrome d == 0")


@router.post("/three-param-qaoa")
def run_three_param_qaoa(payload: ThreeParamQaoaRequest):
    """
    Phase 1: 3-parameter one-hot QUBO (9 qubits, 27 configurations) comparing
    classical exhaustive, coordinate descent, exact QUBO brute force, and QAOA (Aer).
    """
    try:
        scn = _scenario_from_params(payload.parameters)
        qcfg = qd.QAOAConfig(
            layers=payload.layers,
            shots=payload.shots,
            final_shots=payload.final_shots,
            max_iterations=payload.max_iterations,
            restarts=payload.restarts,
            seed=payload.seed,
            cvar_alpha=payload.cvar_alpha,
        )
        return sv.run_phase1_comparison(scenario=scn, qaoa_config=qcfg)
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"3-parameter QAOA failed: {str(e)}")


@router.post("/syndrome-decode")
def run_syndrome_decode(payload: SyndromeDecodeRequest):
    """
    Phase 2: Event-level sifted key sampling -> Hamming(7,4) blocks ->
    Classical min-weight vs QAOA syndrome decoding (public H, d only).
    """
    try:
        if any(i < 0 or i > 2 for i in payload.config_indices):
            raise HTTPException(status_code=400, detail="config_indices entries must be 0, 1, or 2")
        scn = _scenario_from_params(payload.parameters)
        cfg = (payload.config_indices[0], payload.config_indices[1], payload.config_indices[2])
        qcfg = qd.QAOAConfig(
            layers=payload.layers,
            shots=payload.shots,
            final_shots=payload.final_shots,
            max_iterations=payload.max_iterations,
            restarts=1,
            seed=payload.seed,
            skip_zero_syndrome=payload.skip_zero_syndrome,
        )
        return sv.run_syndrome_comparison_for_configuration(
            cfg=cfg,
            scenario=scn,
            num_blocks=payload.num_blocks,
            hamming_r=payload.hamming_r,
            seed=payload.seed,
            qaoa_config=qcfg,
        )
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Syndrome decoding failed: {str(e)}")
