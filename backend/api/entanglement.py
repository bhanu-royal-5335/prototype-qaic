"""
FastAPI Entanglement, Bell-State & CHSH Simulation Router
=========================================================
Independent from existing BB84 and QUBO/QAOA routers.

Exposes:
- GET  /api/entanglement/info
- POST /api/entanglement/bell-state
- POST /api/entanglement/verify
- POST /api/entanglement/chsh
- POST /api/entanglement/satellite-distribution
- POST /api/entanglement/run-all
"""

from typing import Optional
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field

from ..quantum.entanglement import (
    get_entanglement_info,
    run_all_entanglement_modules,
    run_chsh_analysis,
    run_satellite_entanglement_distribution,
    simulate_bell_state,
    verify_entanglement,
)

router = APIRouter(prefix="/api/entanglement", tags=["Entanglement, Bell-State & CHSH Simulation"])


class BellStateRequest(BaseModel):
    bell_state: str = Field(
        "phi_plus",
        description="phi_plus | phi_minus | psi_plus | psi_minus | separable_00 | separable_pp",
    )
    shots: int = Field(8192, ge=100, le=100000, description="Qiskit AerSimulator measurement shots")
    depolarizing_error: float = Field(0.0, ge=0.0, le=1.0, description="2-qubit depolarizing noise parameter p")
    seed: Optional[int] = Field(None, ge=0, le=9999999, description="Optional AerSimulator PRNG seed")


class VerificationRequest(BaseModel):
    bell_state: str = Field(
        "phi_plus",
        description="phi_plus | phi_minus | psi_plus | psi_minus | separable_00 | separable_pp",
    )
    shots: int = Field(8192, ge=100, le=100000, description="Shots per stabilizer basis (XX, YY, ZZ)")
    depolarizing_error: float = Field(0.0, ge=0.0, le=1.0, description="2-qubit depolarizing noise parameter p")
    seed: Optional[int] = Field(None, ge=0, le=9999999, description="Optional AerSimulator PRNG seed")


class ChshRequest(BaseModel):
    bell_state: str = Field(
        "phi_plus",
        description="phi_plus | phi_minus | psi_plus | psi_minus | separable_00 | separable_pp",
    )
    a_deg: float = Field(0.0, ge=-180.0, le=180.0, description="Alice first polarization angle a (deg)")
    a_prime_deg: float = Field(45.0, ge=-180.0, le=180.0, description="Alice second polarization angle a' (deg)")
    b_deg: float = Field(22.5, ge=-180.0, le=180.0, description="Bob first polarization angle b (deg)")
    b_prime_deg: float = Field(-22.5, ge=-180.0, le=180.0, description="Bob second polarization angle b' (deg)")
    shots: int = Field(8192, ge=100, le=100000, description="Shots per CHSH measurement pair")
    depolarizing_error: float = Field(0.0, ge=0.0, le=1.0, description="2-qubit depolarizing noise parameter p")
    seed: Optional[int] = Field(None, ge=0, le=9999999, description="Optional AerSimulator PRNG seed")


class SatelliteDistributionRequest(BaseModel):
    bell_state: str = Field("phi_plus", description="phi_plus | phi_minus | psi_plus | psi_minus")
    satellite: str = Field("micius", description="Satellite preset id from SATELLITE_CATALOG")
    distance_km: float = Field(500.0, ge=100.0, le=3000.0, description="LEO satellite altitude / slant distance (km)")
    has_relay: bool = Field(True, description="Whether HAP relay distribution node is active")
    relay_altitude_km: float = Field(20.0, ge=10.0, le=50.0, description="HAP relay altitude (km)")
    relay_efficiency: float = Field(0.85, ge=0.1, le=1.0, description="HAP optical relay efficiency")
    relay_aperture_m: float = Field(0.35, ge=0.1, le=2.0, description="HAP optical relay aperture (m)")
    pointing_error_urad: float = Field(5.0, ge=0.0, le=30.0, description="Pointing jitter (urad)")
    turbulence: str = Field("moderate", description="low | moderate | high")
    visibility_km: float = Field(20.0, ge=1.0, le=60.0, description="Atmospheric visibility (km)")
    pair_rate_hz: float = Field(1e7, ge=1e4, le=1e10, description="Entangled pair generation rate (pairs/s)")
    detector_efficiency: float = Field(0.80, ge=0.05, le=1.0, description="Single-photon detector efficiency")
    dark_count_rate: float = Field(1e-6, ge=1e-8, le=1e-2, description="Detector dark count probability")
    background_noise: float = Field(1e-6, ge=1e-8, le=1e-2, description="Ambient background noise probability")
    coincidence_window_ns: float = Field(1.0, ge=0.1, le=20.0, description="Coincidence gate window (ns)")
    optical_alignment_error: float = Field(0.012, ge=0.0, le=0.25, description="Polarization misalignment error")
    shots: int = Field(8192, ge=100, le=100000, description="Shots per AerSimulator run")
    seed: Optional[int] = Field(None, ge=0, le=9999999, description="Optional AerSimulator PRNG seed")


class RunAllEntanglementRequest(BaseModel):
    bell_state: str = Field("phi_plus")
    a_deg: float = Field(0.0, ge=-180.0, le=180.0)
    a_prime_deg: float = Field(45.0, ge=-180.0, le=180.0)
    b_deg: float = Field(22.5, ge=-180.0, le=180.0)
    b_prime_deg: float = Field(-22.5, ge=-180.0, le=180.0)
    shots: int = Field(8192, ge=100, le=100000)
    depolarizing_error: float = Field(0.0, ge=0.0, le=1.0)
    satellite: str = Field("micius")
    distance_km: float = Field(500.0, ge=100.0, le=3000.0)
    has_relay: bool = Field(True)
    relay_altitude_km: float = Field(20.0, ge=10.0, le=50.0)
    pointing_error_urad: float = Field(5.0, ge=0.0, le=30.0)
    turbulence: str = Field("moderate")
    visibility_km: float = Field(20.0, ge=1.0, le=60.0)
    seed: Optional[int] = Field(None, ge=0, le=9999999)


@router.get("/info")
def entanglement_info():
    """Returns Qiskit/Aer versions, supported Bell states, and satellite presets."""
    return get_entanglement_info()


@router.post("/bell-state")
def generate_bell_state(payload: BellStateRequest):
    """Generates a selected Bell state (or separable control) and executes AerSimulator measurements."""
    try:
        return simulate_bell_state(
            bell_state=payload.bell_state,
            shots=payload.shots,
            depolarizing_error_p=payload.depolarizing_error,
            seed=payload.seed,
        )
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Bell-state simulation failed: {str(e)}")


@router.post("/verify")
def verify_entanglement_endpoint(payload: VerificationRequest):
    """Computes density matrix, partial trace, von Neumann entropy, concurrence, negativity & fidelity."""
    try:
        return verify_entanglement(
            bell_state=payload.bell_state,
            shots=payload.shots,
            depolarizing_error_p=payload.depolarizing_error,
            seed=payload.seed,
        )
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Entanglement verification failed: {str(e)}")


@router.post("/chsh")
def chsh_analysis_endpoint(payload: ChshRequest):
    """Executes 4 CHSH measurement circuits on Qiskit AerSimulator and compares against |S|<=2 and 2*sqrt(2)."""
    try:
        return run_chsh_analysis(
            bell_state=payload.bell_state,
            a_deg=payload.a_deg,
            a_prime_deg=payload.a_prime_deg,
            b_deg=payload.b_deg,
            b_prime_deg=payload.b_prime_deg,
            shots=payload.shots,
            depolarizing_error_p=payload.depolarizing_error,
            seed=payload.seed,
        )
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"CHSH analysis failed: {str(e)}")


@router.post("/satellite-distribution")
def satellite_distribution_endpoint(payload: SatelliteDistributionRequest):
    """Runs the conceptual LEO -> HAP -> Ground entanglement distribution simulation."""
    try:
        return run_satellite_entanglement_distribution(
            bell_state=payload.bell_state,
            satellite=payload.satellite,
            distance_km=payload.distance_km,
            has_relay=payload.has_relay,
            relay_altitude_km=payload.relay_altitude_km,
            relay_efficiency=payload.relay_efficiency,
            relay_aperture_m=payload.relay_aperture_m,
            pointing_error_urad=payload.pointing_error_urad,
            turbulence=payload.turbulence,
            visibility_km=payload.visibility_km,
            pair_rate_hz=payload.pair_rate_hz,
            detector_efficiency=payload.detector_efficiency,
            dark_count_rate=payload.dark_count_rate,
            background_noise=payload.background_noise,
            coincidence_window_ns=payload.coincidence_window_ns,
            optical_alignment_error=payload.optical_alignment_error,
            shots=payload.shots,
            seed=payload.seed,
        )
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Satellite entanglement distribution failed: {str(e)}")


@router.post("/run-all")
def run_all_endpoint(payload: RunAllEntanglementRequest):
    """Executes all four entanglement simulation modules together coherently."""
    try:
        return run_all_entanglement_modules(
            bell_state=payload.bell_state,
            a_deg=payload.a_deg,
            a_prime_deg=payload.a_prime_deg,
            b_deg=payload.b_deg,
            b_prime_deg=payload.b_prime_deg,
            shots=payload.shots,
            depolarizing_error_p=payload.depolarizing_error,
            satellite=payload.satellite,
            distance_km=payload.distance_km,
            has_relay=payload.has_relay,
            relay_altitude_km=payload.relay_altitude_km,
            pointing_error_urad=payload.pointing_error_urad,
            turbulence=payload.turbulence,
            visibility_km=payload.visibility_km,
            seed=payload.seed,
        )
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Entanglement suite failed: {str(e)}")
