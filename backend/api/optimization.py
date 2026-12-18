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
from typing import Optional

from ..models.schemas import ChannelParameters
from ..quantum.qaoa_optimizer import run_hybrid_qaoa_optimization, DECISION_VARIABLES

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
