"""
Unified End-to-End Hybrid Workflow Router (SatQKD-Relay | UC-098)
=================================================================
Implements the complete 10-step execution flow:
  1. Load datasets (CelesTrak LEO + NASA/POWER Hourly)
  2. Clean, validate & preprocess data (6-stage cleaning report)
  3. Select satellite, scenario date/time & HAP altitude
  4. Propagate orbit & compute link geometry (LEO–HAP, HAP–Ground)
  5. Model optical channel using cleaned weather data
  6. Run BB84 QKD (LEO–HAP & HAP–Ground hops)
  7. Run Entanglement & CHSH simulation (independent Qiskit Aer engine)
  8. Optimize link using QUBO & QAOA (Classical vs QAOA)
  9. Compare results (Baseline vs Optimized, AI Random Forest, Monte Carlo)
 10. Visualize outputs & export reports (PDF / CSV)
"""

import math
import time
from typing import Optional, Dict, Any, List
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field

from ..models.schemas import ChannelParameters
from ..simulation.channel import run_full_quantum_simulation
from ..quantum.bb84 import run_bb84_simulation
from ..quantum.entanglement import run_all_entanglement_modules
from ..quantum.channel import SATELLITE_CATALOG
from ..quantum.qaoa_optimizer import run_hybrid_qaoa_optimization
from ..dataset.processor import dataset_processor
from ..dataset.ml_trainer import ml_trainer
from ..database import save_simulation_result

router = APIRouter(prefix="/api/workflow", tags=["Unified Hybrid Workflow"])


class UnifiedWorkflowRequest(BaseModel):
    parameters: Optional[ChannelParameters] = Field(
        default=None,
        description="Channel & orbital parameters (uses nominal defaults if omitted)"
    )
    record_id: Optional[int] = Field(
        default=1,
        ge=1,
        le=8760,
        description="Selected NASA/POWER hourly scenario record ID (1-8760)"
    )
    use_dataset_weather: bool = Field(
        default=True,
        description="Apply selected cleaned NASA/POWER record visibility & Cn2 to channel modelling"
    )
    satellite_id: str = Field(
        default="micius",
        description="Satellite preset ID from SATELLITE_CATALOG"
    )
    bell_state: str = Field(
        default="phi_plus",
        description="Bell state for Step 7 Entanglement & CHSH (phi_plus | phi_minus | psi_plus | psi_minus)"
    )
    include_entanglement: bool = Field(
        default=True,
        description="Whether to execute independent Step 7 Entanglement & CHSH simulation"
    )
    entanglement_shots: int = Field(
        default=4096,
        ge=256,
        le=16384,
        description="Qiskit AerSimulator shots for Entanglement & CHSH"
    )
    elevation_deg: float = Field(45.0, ge=10.0, le=90.0, description="Ground station elevation angle (deg)")
    min_skr_kbps: float = Field(5.0, ge=0.1, le=200.0, description="Minimum Secret Key Rate constraint (kbps)")
    max_qber_percent: float = Field(11.0, ge=1.0, le=20.0, description="Maximum QBER threshold (%)")
    qaoa_layers: int = Field(3, ge=1, le=4, description="QAOA circuit depth p")
    shots: int = Field(1024, ge=256, le=4096, description="AerSimulator shots per QAOA evaluation")
    max_iterations: int = Field(60, ge=15, le=100, description="Max COBYLA iterations")


@router.post("/execute")
def execute_unified_workflow(payload: UnifiedWorkflowRequest) -> Dict[str, Any]:
    """
    Executes the full SatQKD-Relay 10-step End-to-End Hybrid Workflow and
    returns structured outputs for Data Cleaning, Modelling, BB84 (per hop),
    Entanglement & CHSH, QUBO/QAOA Optimization, Validation, and Export.
    """
    t_start = time.perf_counter()
    try:
        base_params = payload.parameters or ChannelParameters()
        params = base_params.model_copy(deep=True)

        # 1 & 2. DATA SOURCES + DATA CLEANING & PREPROCESSING
        cleaning_report = dataset_processor.get_cleaning_report(record_id=payload.record_id)
        selected_record = dataset_processor.get_record_by_id(payload.record_id or 1)

        if payload.use_dataset_weather and selected_record:
            params.visibility = float(selected_record["derived_visibility_km"])
            params.cn2_ground = float(selected_record["derived_cn2_ground"])
            if selected_record["precipitation_mmh"] > 0.5:
                params.atmospheric_condition = "moderate_fog"
            elif selected_record["relative_humidity_percent"] >= 90.0:
                params.atmospheric_condition = "moderate_fog"
            elif selected_record["relative_humidity_percent"] >= 75.0:
                params.atmospheric_condition = "haze"
            else:
                params.atmospheric_condition = "clear"

        sat_key = payload.satellite_id.lower() if payload.satellite_id else "micius"
        sat_meta = SATELLITE_CATALOG.get(sat_key, SATELLITE_CATALOG["micius"])

        # 3, 4 & 5. CLASSICAL ENGINE: Satellite Geometry -> Channel Loss -> BB84 -> QBER -> SKR
        t_cls = time.perf_counter()
        classical_result = run_full_quantum_simulation(
            params=params,
            scenario_id="unified-workflow",
            scenario_name="Unified Hybrid QKD Workflow"
        )
        save_simulation_result(classical_result)
        classical_ms = round((time.perf_counter() - t_cls) * 1000.0, 2)

        el_rad = math.radians(payload.elevation_deg)
        earth_r = 6371.0
        alt = params.satellite_altitude
        slant_km = math.sqrt((earth_r * math.sin(el_rad)) ** 2 + 2.0 * earth_r * alt + alt ** 2) - earth_r * math.sin(el_rad)
        leo_hap_km = round(max(10.0, slant_km - params.relay_altitude), 2) if params.has_relay else round(slant_km, 2)
        hap_ground_km = round(params.relay_altitude / max(0.15, math.sin(el_rad)), 2) if params.has_relay else 0.0
        visibility_window_open = payload.elevation_deg >= 10.0

        # 6. BB84 QKD PER-HOP EXECUTION (LEO–HAP & HAP–Ground)
        turb_level = params.turbulence_level if params.turbulence_level in ("low", "moderate", "high") else "moderate"
        hop1_res = run_bb84_simulation(
            num_bits=5000,
            distance_km=max(100.0, alt - params.relay_altitude) if params.has_relay else alt,
            satellite=sat_key,
            eavesdropping_enabled=False,
            channel_noise=max(0.005, params.optical_error_rate),
            turbulence="low" if params.has_relay else turb_level,
            pointing_error=params.pointing_error,
            detector_efficiency=params.detector_efficiency,
            fec_efficiency=params.fec_efficiency,
            has_relay=False,
            relay_altitude_km=params.relay_altitude,
            relay_efficiency=params.relay_efficiency,
            relay_aperture_m=params.relay_aperture,
            sample_trace_count=10
        )
        hop2_res = None
        if params.has_relay:
            hop2_res = run_bb84_simulation(
                num_bits=5000,
                distance_km=max(20.0, hap_ground_km),
                satellite=sat_key,
                eavesdropping_enabled=False,
                channel_noise=max(0.005, params.optical_error_rate),
                turbulence=turb_level,
                pointing_error=params.pointing_error,
                detector_efficiency=params.detector_efficiency,
                fec_efficiency=params.fec_efficiency,
                has_relay=False,
                relay_altitude_km=params.relay_altitude,
                relay_efficiency=params.relay_efficiency,
                relay_aperture_m=params.relay_aperture,
                sample_trace_count=10
            )
        bb84_relay_hops = {
            "has_relay": params.has_relay,
            "leo_hap": {
                "label": "LEO → HAP" if params.has_relay else "Direct LEO → Ground",
                "distance_km": round(max(100.0, alt - params.relay_altitude) if params.has_relay else alt, 1),
                "channel_loss_db": hop1_res["channel_loss_db"],
                "sifted_bits": hop1_res["sifted_bits"],
                "qber_percent": hop1_res["qber_percent"],
                "skr_bps": hop1_res["estimated_skr"],
                "is_secure": hop1_res["is_secure"]
            },
            "hap_ground": (
                {
                    "label": "HAP → Ground",
                    "distance_km": round(max(20.0, hap_ground_km), 1),
                    "channel_loss_db": hop2_res["channel_loss_db"],
                    "sifted_bits": hop2_res["sifted_bits"],
                    "qber_percent": hop2_res["qber_percent"],
                    "skr_bps": hop2_res["estimated_skr"],
                    "is_secure": hop2_res["is_secure"]
                }
                if hop2_res is not None
                else None
            ),
            "end_to_end_bottleneck_skr_bps": (
                min(hop1_res["estimated_skr"], hop2_res["estimated_skr"])
                if hop2_res is not None
                else hop1_res["estimated_skr"]
            )
        }

        # 7. INDEPENDENT ENTANGLEMENT & CHSH SIMULATION (Qiskit AerSimulator)
        entanglement_bundle = None
        entanglement_ms = 0.0
        if payload.include_entanglement:
            t_ent = time.perf_counter()
            ent_bell = payload.bell_state if payload.bell_state in ("phi_plus", "phi_minus", "psi_plus", "psi_minus") else "phi_plus"
            entanglement_bundle = run_all_entanglement_modules(
                bell_state=ent_bell,
                shots=payload.entanglement_shots,
                depolarizing_error_p=0.0,
                satellite=sat_key,
                distance_km=min(1500.0, max(200.0, alt)),
                has_relay=params.has_relay,
                relay_altitude_km=min(50.0, max(10.0, params.relay_altitude)),
                pointing_error_urad=min(30.0, max(0.0, params.pointing_error)),
                turbulence=turb_level,
                visibility_km=min(60.0, max(1.0, params.visibility)),
                seed=42
            )
            entanglement_ms = round((time.perf_counter() - t_ent) * 1000.0, 2)

        # 8. QUANTUM ENGINE: QUBO -> Ising Hamiltonian -> QAOA -> AerSimulator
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

        # 9. VALIDATION ENGINE: Classical vs QAOA + AI Prediction + Statistical Analysis
        if selected_record:
            est_rh = float(selected_record["relative_humidity_percent"])
            est_precip = float(selected_record["precipitation_mmh"])
            est_temp = float(selected_record["temperature_c"])
            est_dew = float(selected_record["dew_point_c"])
            est_ps = float(selected_record["surface_pressure_kpa"])
            est_ws = float(selected_record["wind_speed_ms"])
        else:
            vis = params.visibility
            est_rh = 45.0 if vis >= 20.0 else (72.0 if vis >= 8.0 else 92.0)
            est_precip = 0.0 if vis >= 10.0 else 1.5
            est_temp, est_dew, est_ps, est_ws = 25.0, 16.0, 94.5, 3.5

        ai_pred = ml_trainer.predict({
            "satellite_altitude_km": alt,
            "elevation_deg": payload.elevation_deg,
            "slant_range_km": slant_km,
            "temperature_c": est_temp,
            "dew_point_c": est_dew,
            "relative_humidity_percent": est_rh,
            "surface_pressure_kpa": est_ps,
            "wind_speed_ms": est_ws,
            "precipitation_mmh": est_precip
        })

        mc = classical_result.monte_carlo
        total_ms = round((time.perf_counter() - t_start) * 1000.0, 2)

        # 10. 10-Step End-to-End Workflow Status Checklist
        workflow_steps: List[Dict[str, Any]] = [
            {
                "step": 1,
                "title": "Load datasets (CelesTrak & NASA/POWER)",
                "status": "completed",
                "metric": f"{cleaning_report['datasets']['celestrak'].get('raw_rows', 0):,} sat + {cleaning_report['datasets']['nasa_power'].get('raw_rows', 0):,} weather rows"
            },
            {
                "step": 2,
                "title": "Clean, validate and preprocess data",
                "status": "completed",
                "metric": f"{cleaning_report['datasets']['celestrak'].get('cleaned_leo_rows', 0):,} LEO • {cleaning_report['datasets']['nasa_power'].get('dew_point_clamped_count', 0)} clamped"
            },
            {
                "step": 3,
                "title": "Select satellite, scenario date/time and HAP altitude",
                "status": "completed",
                "metric": f"{sat_meta['name'].split('(')[0].strip()} • #{payload.record_id or 1} • HAP {params.relay_altitude:.0f} km"
            },
            {
                "step": 4,
                "title": "Propagate orbit & compute link geometry",
                "status": "completed",
                "metric": f"Slant {round(slant_km, 1)} km • El {payload.elevation_deg:.0f}° • {'LOS Open' if visibility_window_open else 'Closed'}"
            },
            {
                "step": 5,
                "title": "Model optical channel using weather data",
                "status": "completed",
                "metric": f"Loss {classical_result.channel_loss_db:.2f} dB • Vis {params.visibility:.1f} km"
            },
            {
                "step": 6,
                "title": "Run BB84 QKD (LEO–HAP and HAP–Ground)",
                "status": "completed",
                "metric": (
                    f"Hop1 {hop1_res['qber_percent']:.2f}% / Hop2 {hop2_res['qber_percent']:.2f}%"
                    if hop2_res is not None
                    else f"Direct {hop1_res['qber_percent']:.2f}%"
                )
            },
            {
                "step": 7,
                "title": "Run Entanglement & CHSH simulation",
                "status": "completed" if entanglement_bundle else "skipped",
                "metric": (
                    f"{entanglement_bundle['bell_state']['ket']} • |S|={entanglement_bundle['chsh']['s_abs']:.3f} • F={entanglement_bundle['verification']['metrics']['bell_state_fidelity']:.3f}"
                    if entanglement_bundle
                    else "Skipped"
                )
            },
            {
                "step": 8,
                "title": "Optimize link using QUBO and QAOA",
                "status": "completed",
                "metric": f"|{quantum_result['recommended_bitstring']}⟩ • {quantum_result['improvement_summary']['qaoa_qber_percent']}% QBER"
            },
            {
                "step": 9,
                "title": "Compare results (baseline vs optimized)",
                "status": "completed",
                "metric": f"SKR {quantum_result['improvement_summary']['skr_gain_factor']}× • RF Δ {round(abs(ai_pred['predicted_qber_percent'] - classical_result.qber * 100.0), 2)}%"
            },
            {
                "step": 10,
                "title": "Visualize outputs and export reports",
                "status": "completed",
                "metric": "Dashboard + PDF / CSV Ready"
            }
        ]

        return {
            "status": "completed",
            "total_execution_time_ms": total_ms,
            "scenario_selection": {
                "record_id": selected_record["id"] if selected_record else None,
                "timestamp": selected_record["timestamp"] if selected_record else None,
                "weather_condition": selected_record["weather_condition"] if selected_record else params.atmospheric_condition,
                "use_dataset_weather": payload.use_dataset_weather,
                "satellite_id": sat_key,
                "satellite_name": sat_meta["name"],
                "hap_altitude_km": params.relay_altitude,
                "has_relay": params.has_relay,
                "bell_state": payload.bell_state
            },
            "data_cleaning": cleaning_report,
            "classical_engine": {
                "execution_time_ms": classical_ms,
                "satellite_geometry": {
                    "altitude_km": params.satellite_altitude,
                    "elevation_deg": payload.elevation_deg,
                    "slant_range_km": round(slant_km, 2),
                    "leo_hap_distance_km": leo_hap_km,
                    "hap_ground_distance_km": hap_ground_km,
                    "visibility_window_open": visibility_window_open,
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
            "bb84_relay_hops": bb84_relay_hops,
            "entanglement_engine": (
                {
                    "execution_time_ms": entanglement_ms,
                    **entanglement_bundle
                }
                if entanglement_bundle is not None
                else None
            ),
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
            "workflow_steps": workflow_steps,
            "report_links": {
                "simulation_id": classical_result.id,
                "pdf_url": f"/api/reports/pdf/{classical_result.id}",
                "csv_url": f"/api/reports/csv/{classical_result.id}",
                "dataset_csv_url": "/api/dataset/export/csv"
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
