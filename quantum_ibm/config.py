"""
Configuration for IBM Quantum BB84 QKD Simulation
==================================================
Centralized configuration for all simulation parameters, IBM Quantum credentials,
and visualization settings.
"""

import os
from dataclasses import dataclass, field
from typing import Optional, List
from pathlib import Path

# =============================================================================
# IBM QUANTUM CONFIGURATION
# =============================================================================

@dataclass
class IBMQuantumConfig:
    """IBM Quantum Platform configuration"""
    # Get your token from https://quantum-computing.ibm.com/
    api_token: str = os.environ.get("IBM_QUANTUM_TOKEN", "")

    # Instance format: "hub/group/project" (e.g., "ibm-q/open/main")
    instance: str = os.environ.get("IBM_QUANTUM_INSTANCE", "ibm-q/open/main")

    # Backend preferences
    preferred_backends: List[str] = field(default_factory=lambda: [
        "ibm_brisbane",      # 127 qubits, high fidelity
        "ibm_kyoto",         # 127 qubits
        "ibm_sherbrooke",    # 127 qubits
        "ibm_quebec",        # 127 qubits
        "ibm_cusco",         # 127 qubits
        "ibm_osaka",         # 127 qubits
        "ibm_torino",        # 133 qubits
        "ibm_fez",           # 156 qubits
        "simulator_statevector",  # Local statevector simulator
        "simulator_mps",          # Local MPS simulator
    ])

    # Execution settings
    shots: int = 10000
    max_credits: int = 10
    optimization_level: int = 3
    resilience_level: int = 1

    # Session management
    use_sessions: bool = True
    session_timeout: int = 3600  # seconds

    @property
    def is_configured(self) -> bool:
        """Check if IBM Quantum credentials are configured"""
        return bool(self.api_token and self.api_token != "YOUR_IBM_QUANTUM_TOKEN_HERE")


# =============================================================================
# QUANTUM CHANNEL PARAMETERS (from your React app)
# =============================================================================

@dataclass
class ChannelParameters:
    """FSO Quantum Channel Parameters"""
    # Satellite (Alice) parameters
    satellite_altitude_km: float = 500.0
    wavelength_nm: float = 1550.0
    transmitter_aperture_m: float = 0.25
    beam_divergence_urad: float = 10.0
    mean_photon_number: float = 0.6  # μ for weak coherent pulses
    repetition_rate_hz: float = 10_000_000.0

    # HAP Relay parameters
    has_relay: bool = True
    relay_altitude_km: float = 20.0
    relay_efficiency: float = 0.85
    relay_aperture_m: float = 0.35

    # Ground Station (Bob) parameters
    receiver_aperture_m: float = 0.60
    detector_efficiency: float = 0.80
    dark_count_rate: float = 1e-6
    background_noise: float = 1e-6
    optical_error_rate: float = 0.015
    fec_efficiency: float = 1.16

    # Atmospheric & Environmental
    visibility_km: float = 20.0
    atmospheric_condition: str = "clear"  # clear, haze, light_fog, moderate_fog, heavy_fog, rain
    turbulence_level: str = "moderate"    # weak, moderate, strong
    cn2_ground: float = 1e-14
    pointing_level: str = "low"           # low, medium, high
    pointing_error_urad: float = 2.5

    # Simulation settings
    num_bits: int = 10000
    monte_carlo_iterations: int = 1000

    # Link distances (calculated)
    link1_distance_km: float = 0.0  # Satellite to Relay
    link2_distance_km: float = 0.0  # Relay to Ground
    total_link_distance_km: float = 0.0

    def calculate_distances(self, elevation_deg: float = 45.0,
                           ground_station_alt_m: float = 0.0):
        """Calculate slant range distances based on geometry"""
        import math

        # Satellite to Relay distance
        h_sat = self.satellite_altitude_km * 1000
        h_relay = self.relay_altitude_km * 1000
        h_ground = ground_station_alt_m

        # Elevation angle in radians
        el_rad = math.radians(elevation_deg)

        # Slant range from satellite to relay
        # Using law of cosines for Earth curvature
        R_earth = 6371000  # meters

        # Distance from satellite to relay (straight line)
        self.link1_distance_km = math.sqrt(
            (R_earth + h_sat)**2 + (R_earth + h_relay)**2 -
            2 * (R_earth + h_sat) * (R_earth + h_relay) * math.cos(el_rad)
        ) / 1000

        # Distance from relay to ground
        self.link2_distance_km = math.sqrt(
            (R_earth + h_relay)**2 + (R_earth + h_ground)**2 -
            2 * (R_earth + h_relay) * (R_earth + h_ground) * math.cos(el_rad)
        ) / 1000

        self.total_link_distance_km = self.link1_distance_km + self.link2_distance_km

        return self.link1_distance_km, self.link2_distance_km


# =============================================================================
# GROUND STATION PRESETS
# =============================================================================

@dataclass
class GroundStationConfig:
    """Ground station configuration"""
    name: str
    latitude: float
    longitude: float
    altitude_m: float
    min_elevation_deg: float = 10.0


PRESET_GROUND_STATIONS = [
    GroundStationConfig("Amaravati Quantum Communication Station", 16.7000, 80.4700, 33.0),
    GroundStationConfig("Delhi Master Hub", 28.6139, 77.2090, 216.0),
    GroundStationConfig("Bengaluru Quantum Lab", 12.9716, 77.5946, 920.0),
    GroundStationConfig("Rayalaseema OGS (NASA POWER)", 14.0000, 78.0000, 604.0),
    GroundStationConfig("Mumbai Optical Node", 19.0760, 72.8777, 14.0),
]


# =============================================================================
# SATELLITE PRESETS (from CelesTrak LEO data)
# =============================================================================

@dataclass
class SatelliteConfig:
    """Satellite configuration from TLE"""
    name: str
    norad_id: int
    altitude_km: float
    inclination_deg: float
    tle_line1: str = ""
    tle_line2: str = ""


# Key quantum satellites
QUANTUM_SATELLITES = [
    SatelliteConfig("Micius (QUESS)", 41740, 500.0, 97.4),
    SatelliteConfig("ISS", 25544, 408.0, 51.6),
    SatelliteConfig("HST", 20580, 540.0, 28.5),
    SatelliteConfig("Aeolus", 43600, 320.0, 96.7),
    SatelliteConfig("Sentinel-6A", 46984, 1336.0, 66.0),
]


# =============================================================================
# VISUALIZATION SETTINGS
# =============================================================================

@dataclass
class VisualizationConfig:
    """Visualization and plotting configuration"""
    # Output directories
    output_dir: Path = Path("quantum_ibm/outputs")
    circuits_dir: Path = Path("quantum_ibm/outputs/circuits")
    charts_dir: Path = Path("quantum_ibm/outputs/charts")
    reports_dir: Path = Path("quantum_ibm/outputs/reports")

    # Plot styling
    theme: str = "dark"  # dark, light, quantum
    dpi: int = 300
    figsize: tuple = (14, 8)
    font_family: str = "DejaVu Sans"

    # Color schemes
    quantum_colors = {
        "primary": "#0891b2",      # cyan-600
        "secondary": "#0e7490",    # cyan-700
        "accent": "#22d3ee",       # cyan-400
        "background": "#0f172a",   # slate-900
        "surface": "#1e293b",      # slate-800
        "text": "#f1f5f9",         # slate-100
        "text_muted": "#94a3b8",   # slate-400
        "success": "#22c55e",      # green-500
        "warning": "#f59e0b",      # amber-500
        "error": "#ef4444",        # red-500
        "alice": "#3b82f6",        # blue-500
        "bob": "#22c55e",          # green-500
        "eve": "#ef4444",          # red-500
        "satellite": "#8b5cf6",    # violet-500
        "relay": "#f97316",        # orange-500
    }

    # Circuit diagram settings
    circuit_style: dict = field(default_factory=lambda: {
        "background": "#0f172a",
        "line_color": "#22d3ee",
        "gate_color": "#8b5cf6",
        "measure_color": "#f59e0b",
        "wire_color": "#334155",
        "text_color": "#f1f5f9",
        "creg_color": "#22c55e",
    })

    # Animation settings
    animate_circuits: bool = True
    animation_duration: float = 2.0
    fps: int = 30


# =============================================================================
# SIMULATION MODES
# =============================================================================

class SimulationMode:
    STANDARD = "standard"      # Standard BB84 simulation
    REALISTIC = "realistic"    # With live TLE + weather
    QUANTUM_LAB = "quantum_lab"  # Full BB84 experiment with eavesdropping
    SWEEP = "sweep"            # Parameter sweeps


# =============================================================================
# DEFAULT INSTANCE
# =============================================================================

IBM_CONFIG = IBMQuantumConfig()
CHANNEL_PARAMS = ChannelParameters()
VIZ_CONFIG = VisualizationConfig()

# Create output directories
for dir_path in [VIZ_CONFIG.output_dir, VIZ_CONFIG.circuits_dir,
                 VIZ_CONFIG.charts_dir, VIZ_CONFIG.reports_dir]:
    dir_path.mkdir(parents=True, exist_ok=True)