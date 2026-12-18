"""
Unified End-to-End Hybrid Workflow Router
=========================================
Implements the complete project execution flow:
  Existing Web Application (React/HTML/CSS/JS)
    -> Application API / Backend (FastAPI)
      -> Classical Engine (Satellite Geometry -> Channel Loss -> BB84 -> QBER -> SKR)
      -> Quantum Engine   (QUBO Formulation -> Ising Model -> QAOA -> AerSimulator)
    -> Validation Engine  (Classical vs QAOA Comparison · AI Prediction · Statistical Analysis)
    -> Final Dashboard    (Channel Performance · QBER & SKR · Quantum Circuit · Optimized Config)
"""

import math
import time
from typing import Optional, Dict, Any
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field

from ..models.schemas import ChannelParameters
from ..simulation.channel import run_full_quantum_simulation
from ..quantum.qaoa_optimizer import run_hybrid_qaoa_optimization
from ..dataset.ml_trainer import ml_trainer
from ..database import save_simulation_result

router = APIRouter(prefix="/api/workflow", tags=["Unified Hybrid Workflow"])


class UnifiedWorkflowRequest(BaseModel):
    parameters: Optional[ChannelParameters] = Field(
        default=None,
        description="Channel & orbital parameters (uses nominal defaults if omitted)"
    )
    elevation_deg: float = Field(45.0, ge=10.0, le=90.0, description="Ground station elevation angle (deg)")
    min_skr_kbps: float = Field(5.0, ge=0.1, le=200.0, description="Minimum Secret Key Rate constraint (kbps)")
    max_qber_percent: float = Field(11.0, ge=1.0, le=20.0, description="Maximum QBER threshold (%)")
    qaoa_layers: int = Field(3, ge=1, le=4, description="QAOA circuit depth p")
    shots: int = Field(1024, ge=256, le=4096, description="AerSimulator shots per evaluation")
    max_iterations: int = Field(60, ge=15, le=100, description="Max COBYLA iterations")


@router.post("/execute")
def execute_unified_workflow(payload: UnifiedWorkflowRequest) -> Dict[str, Any]:
    """
    Executes the full Classical Engine + Quantum Engine + Validation Engine pipeline
    and returns structured outputs for the Final Dashboard.
    """
    t_start = time.perf_counter()
    try:
        params = payload.parameters or ChannelParameters()

        # 1. CLASSICAL ENGINE: Satellite Geometry -> Channel Loss -> BB84 -> QBER -> SKR
        t_cls = time.perf_counter()
        classical_result = run_full_quantum_simulation(
            params=params,
            scenario_id="unified-workflow",
            scenario_name="Unified Hybrid QKD Workflow"
        )
        save_simulation_result(classical_result)
        classical_ms = round((time.perf_counter() - t_cls) * 1000.0, 2)

        # 2. QUANTUM ENGINE: QUBO -> Ising Hamiltonian -> QAOA -> AerSimulator
        t_q = time.perf_counter()
        quantum_result = run_hybrid_qaoa_optimization(
            base_params=params,
            qaoa_layers=payload.qaoa_layers,
            shots=payload.shots,
            max_iterations=payload.max_iterations,
            seed=42,
            min_skr_kbps=payload.min_skr_kbps,
            max_qber_percent=payload.max_qber_percent
        )
        quantum_ms = round((time.perf_counter() - t_q) * 1000.0, 2)

        # 3. VALIDATION ENGINE: Classical vs QAOA + AI Prediction + Statistical Analysis
        el_rad = math.radians(payload.elevation_deg)
        earth_r = 6371.0
        alt = params.satellite_altitude
        slant_km = math.sqrt((earth_r * math.sin(el_rad)) ** 2 + 2.0 * earth_r * alt + alt ** 2) - earth_r * math.sin(el_rad)

        vis = params.visibility
        est_rh = 45.0 if vis >= 20.0 else (72.0 if vis >= 8.0 else 92.0)
        est_precip = 0.0 if vis >= 10.0 else 1.5

        ai_pred = ml_trainer.predict({
            "satellite_altitude_km": alt,
            "elevation_deg": payload.elevation_deg,
            "slant_range_km": slant_km,
            "relative_humidity_percent": est_rh,
            "precipitation_mmh": est_precip
        })

        mc = classical_result.monte_carlo
        total_ms = round((time.perf_counter() - t_start) * 1000.0, 2)

        return {
            "status": "completed",
            "total_execution_time_ms": total_ms,
            "classical_engine": {
                "execution_time_ms": classical_ms,
                "satellite_geometry": {
                    "altitude_km": params.satellite_altitude,
                    "elevation_deg": payload.elevation_deg,
                    "slant_range_km": round(slant_km, 2),
                    "has_relay": params.has_relay,
                    "relay_altitude_km": params.relay_altitude
                },
                "channel_loss_db": classical_result.channel_loss_db,
                "bb84_sifted_bits": classical_result.sifted_key_length,
                "qber_percent": round(classical_result.qber * 100.0, 3),
                "secret_key_rate_bps": classical_result.secret_key_rate,
                "secret_key_rate_kbps": round(classical_result.secret_key_rate / 1000.0, 3),
                "is_secure": classical_result.is_secure
            },
            "quantum_engine": {
                "execution_time_ms": quantum_ms,
                "qubo_variables": quantum_result["qubo_formulation"]["num_variables"],
                "ising_terms": quantum_result["qubo_formulation"]["ising_num_terms"],
                "qaoa_layers_p": quantum_result["qaoa_execution"]["layers_p"],
                "simulator_backend": quantum_result["qaoa_execution"]["backend_name"],
                "recommended_bitstring": quantum_result["recommended_bitstring"],
                "qaoa_qber_percent": quantum_result["improvement_summary"]["qaoa_qber_percent"],
                "qaoa_skr_kbps": round(quantum_result["improvement_summary"]["qaoa_skr_bps"] / 1000.0, 3)
            },
            "validation_engine": {
                "classical_vs_qaoa_comparison": quantum_result["comparison"],
                "ai_prediction": {
                    **ai_pred,
                    "classical_qber_percent": round(classical_result.qber * 100.0, 3),
                    "qaoa_qber_percent": quantum_result["improvement_summary"]["qaoa_qber_percent"],
                    "qber_residual_vs_classical": round(
                        abs(ai_pred["predicted_qber_percent"] - classical_result.qber * 100.0), 3
                    )
                },
                "statistical_analysis": {
                    "monte_carlo_iterations": mc.iterations,
                    "mean_qber_percent": round(mc.mean_qber * 100.0, 3),
                    "std_qber_percent": round(mc.std_qber * 100.0, 3),
                    "ci_95_lower_percent": round(mc.ci_95_lower * 100.0, 3),
                    "ci_95_upper_percent": round(mc.ci_95_upper * 100.0, 3),
                    "mean_secret_key_rate_kbps": round(mc.mean_secret_key_rate / 1000.0, 3),
                    "histogram_qber": mc.histogram_qber
                }
            },
            "final_dashboard": {
                "channel_performance": {
                    "channel_loss_db": classical_result.channel_loss_db,
                    "link1_loss_db": classical_result.link1_loss_db,
                    "link2_loss_db": classical_result.link2_loss_db,
                    "geometric_loss_db": classical_result.geometric_loss_db,
                    "atmospheric_loss_db": classical_result.atmospheric_loss_db,
                    "pointing_loss_db": classical_result.pointing_loss_db,
                    "relay_loss_db": classical_result.relay_loss_db,
                    "relay_comparison": classical_result.relay_comparison.model_dump() if classical_result.relay_comparison else None,
                    "distance_performance_curve": classical_result.distance_performance_curve,
                    "loss_vs_distance_curve": classical_result.loss_vs_distance_curve
                },
                "qber_and_skr": {
                    "classical_qber_percent": round(classical_result.qber * 100.0, 3),
                    "qaoa_qber_percent": quantum_result["improvement_summary"]["qaoa_qber_percent"],
                    "ai_predicted_qber_percent": ai_pred["predicted_qber_percent"],
                    "classical_skr_kbps": round(classical_result.secret_key_rate / 1000.0, 3),
                    "qaoa_skr_kbps": round(quantum_result["improvement_summary"]["qaoa_skr_bps"] / 1000.0, 3),
                    "ai_predicted_skr_kbps": round(ai_pred["predicted_skr_bps"] / 1000.0, 3),
                    "skr_gain_factor": quantum_result["improvement_summary"]["skr_gain_factor"],
                    "qber_vs_turbulence_curve": classical_result.qber_vs_turbulence_curve,
                    "qber_vs_pointing_curve": classical_result.qber_vs_pointing_curve
                },
                "quantum_circuit": quantum_result["qaoa_execution"],
                "optimized_configuration": {
                    "recommended_bitstring": quantum_result["recommended_bitstring"],
                    "recommended_parameters": quantum_result["recommended_parameters"],
                    "objective_specification": quantum_result["objective_specification"],
                    "implementation_steps": quantum_result["implementation_steps"],
                    "hardware_readiness": quantum_result["hardware_readiness"]
                }
            },
            "classical_simulation": classical_result.model_dump()
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Unified workflow execution failed: {str(e)}")
