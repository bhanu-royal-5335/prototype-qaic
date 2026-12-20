"""
Quantum Channel Physics Simulation
===================================
Implements the full physics model for FSO QKD including:
- Atmospheric attenuation (Beer-Lambert law)
- Turbulence effects (Rytov variance, scintillation index)
- Pointing jitter losses
- Geometric loss
- Detector characteristics
- Dark counts and background noise
- BB84 secret key rate calculation
"""

import numpy as np
import math
from dataclasses import dataclass, field
from typing import Optional, Tuple, List, Dict, Any
from enum import Enum
import warnings

# Suppress scipy warnings for cleaner output
warnings.filterwarnings("ignore", category=RuntimeWarning)


class AtmosphericCondition(Enum):
    CLEAR = "clear"
    HAZE = "haze"
    LIGHT_FOG = "light_fog"
    MODERATE_FOG = "moderate_fog"
    HEAVY_FOG = "heavy_fog"
    LIGHT_RAIN = "light_rain"
    MODERATE_RAIN = "moderate_rain"
    HEAVY_RAIN = "heavy_rain"


class TurbulenceLevel(Enum):
    WEAK = "weak"
    MODERATE = "moderate"
    STRONG = "strong"


class PointingLevel(Enum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"


@dataclass
class AtmosphericModel:
    """Atmospheric attenuation models"""
    # Extinction coefficients (dB/km) at 1550 nm for different conditions
    EXTINCTION_COEFFICIENTS = {
        AtmosphericCondition.CLEAR: 0.2,
        AtmosphericCondition.HAZE: 1.0,
        AtmosphericCondition.LIGHT_FOG: 5.0,
        AtmosphericCondition.MODERATE_FOG: 20.0,
        AtmosphericCondition.HEAVY_FOG: 100.0,
        AtmosphericCondition.LIGHT_RAIN: 3.0,
        AtmosphericCondition.MODERATE_RAIN: 10.0,
        AtmosphericCondition.HEAVY_RAIN: 30.0,
    }

    # Visibility to extinction conversion (Koschmieder's law)
    # beta = 3.912 / visibility (km) for 1550 nm

    @classmethod
    def get_extinction_coefficient(cls, condition: AtmosphericCondition,
                                    visibility_km: float = None,
                                    wavelength_nm: float = 1550.0) -> float:
        """Get atmospheric extinction coefficient in dB/km"""
        base_coeff = cls.EXTINCTION_COEFFICIENTS.get(condition, 0.2)

        if visibility_km is not None and visibility_km > 0:
            # Use Koschmieder's law for more accurate model
            # beta (1/km) = 3.912 / V(km)
            # Convert to dB/km: 10 * log10(exp(beta)) ≈ 4.343 * beta
            koschmieder_coeff = 4.343 * (3.912 / visibility_km)
            return max(base_coeff, koschmieder_coeff)

        return base_coeff

    @classmethod
    def atmospheric_loss_db(cls, distance_km: float, condition: AtmosphericCondition,
                            visibility_km: float = None, wavelength_nm: float = 1550.0) -> float:
        """Calculate atmospheric loss in dB"""
        coeff = cls.get_extinction_coefficient(condition, visibility_km, wavelength_nm)
        return coeff * distance_km


@dataclass
class TurbulenceModel:
    """Optical turbulence models for FSO channels"""

    # Cn^2 profiles (m^(-2/3)) for different turbulence levels at ground
    CN2_PROFILES = {
        TurbulenceLevel.WEAK: 1e-15,
        TurbulenceLevel.MODERATE: 1e-14,
        TurbulenceLevel.STRONG: 1e-13,
    }

    @classmethod
    def hufnagel_valley_cn2(cls, altitude_m: float,
                             cn2_ground: float = 1.7e-14,
                             wind_speed: float = 21.0) -> float:
        """Hufnagel-Valley Cn^2 profile"""
        # Simplified HV model
        A = cn2_ground
        h = altitude_m / 1000.0  # km

        # Daytime profile
        cn2 = A * np.exp(-h / 0.1) + \
              2.7e-16 * np.exp(-h / 1.5) + \
              1.3e-13 * np.exp(-h / 0.1)  # Boundary layer

        return cn2

    @classmethod
    def rytov_variance(cls, cn2: float, distance_km: float,
                       wavelength_nm: float = 1550.0) -> float:
        """
        Calculate Rytov variance for plane wave.
        sigma_R^2 = 1.23 * Cn^2 * k^(7/6) * L^(11/6)
        where k = 2π/λ
        """
        k = 2 * np.pi / (wavelength_nm * 1e-9)  # wave number (rad/m)
        L = distance_km * 1000  # meters

        sigma_r2 = 1.23 * cn2 * (k ** (7/6)) * (L ** (11/6))
        return float(sigma_r2)

    @classmethod
    def scintillation_index(cls, rytov_variance: float) -> float:
        """
        Calculate scintillation index (SI) for plane wave.
        SI = exp(sigma_R^2) - 1 for weak turbulence
        For stronger turbulence, use more complex models.
        """
        if rytov_variance < 0.3:
            # Weak turbulence
            return float(np.exp(rytov_variance) - 1)
        elif rytov_variance < 1.0:
            # Moderate turbulence - Andrews model
            return float(np.exp(rytov_variance / (1 + 1.1 * rytov_variance**(6/5))**(5/6)) - 1)
        else:
            # Strong turbulence - saturation
            return float(np.exp(1) - 1)  # ~1.718 (saturation)

    @classmethod
    def fade_probability(cls, scintillation_index: float,
                         threshold_db: float = 3.0) -> float:
        """
        Probability of fade exceeding threshold (log-normal model).
        """
        if scintillation_index <= 0:
            return 0.0

        # Log-normal parameters
        sigma_ln = np.sqrt(np.log(1 + scintillation_index))
        mu_ln = -0.5 * sigma_ln**2

        # Convert threshold to linear scale
        threshold_linear = 10**(-threshold_db / 10)

        # Probability I < threshold_linear
        from scipy.stats import norm
        prob = norm.cdf(np.log(threshold_linear), loc=mu_ln, scale=sigma_ln)
        return float(prob)


@dataclass
class PointingModel:
    """Pointing error and jitter models"""

    # Pointing error (µrad) for different levels
    POINTING_ERRORS = {
        PointingLevel.LOW: 1.0,      # µrad
        PointingLevel.MEDIUM: 5.0,   # µrad
        PointingLevel.HIGH: 20.0,    # µrad
    }

    @classmethod
    def pointing_loss_db(cls, pointing_error_urad: float,
                         beam_waist_receiver_m: float,
                         wavelength_nm: float = 1550.0,
                         distance_km: float = 500.0) -> float:
        """
        Calculate pointing loss in dB.
        L_point = (2 * σ_s / w)^2 where σ_s = θ * L, w = beam radius at receiver
        """
        theta = pointing_error_urad * 1e-6  # radians
        L = distance_km * 1000  # meters

        # Beam radius at receiver
        # w = θ_div * L / 2 (for Gaussian beam)
        # More accurately: w(z) = w0 * sqrt(1 + (z/zR)^2)
        # For simplicity, use far-field approximation
        beam_radius = beam_waist_receiver_m

        if beam_radius <= 0:
            return 100.0  # Very high loss

        # Pointing displacement standard deviation
        sigma_s = theta * L

        # Pointing loss (fraction of power captured)
        # For Gaussian beam: η = exp(-2 * (σ_s / w)^2)
        pointing_loss_fraction = np.exp(-2 * (sigma_s / beam_radius)**2)

        if pointing_loss_fraction <= 0:
            return 100.0

        return float(-10 * np.log10(pointing_loss_fraction))

    @classmethod
    def beam_waist_at_receiver(cls, transmitter_aperture_m: float,
                                beam_divergence_urad: float,
                                distance_km: float,
                                wavelength_nm: float = 1550.0) -> float:
        """Calculate beam waist radius at receiver"""
        theta = beam_divergence_urad * 1e-6  # radians
        L = distance_km * 1000  # meters

        # Far-field beam radius
        w = theta * L / 2

        # Diffraction-limited component
        w_diff = 1.22 * (wavelength_nm * 1e-9) * L / transmitter_aperture_m

        # Combined (RSS)
        return float(np.sqrt(w**2 + w_diff**2))


@dataclass
class GeometricLossModel:
    """Geometric loss due to beam spreading and aperture truncation"""

    @classmethod
    def geometric_loss_db(cls, transmitter_aperture_m: float,
                          receiver_aperture_m: float,
                          beam_divergence_urad: float,
                          distance_km: float,
                          wavelength_nm: float = 1550.0) -> float:
        """
        Calculate geometric loss in dB.
        Accounts for beam spreading beyond receiver aperture.
        """
        # Beam radius at receiver
        theta = beam_divergence_urad * 1e-6
        L = distance_km * 1000

        # Far-field beam radius
        beam_radius = theta * L / 2

        # Diffraction limit
        w_diff = 1.22 * (wavelength_nm * 1e-9) * L / transmitter_aperture_m

        # Effective beam radius
        w_eff = np.sqrt(beam_radius**2 + w_diff**2)

        # Fraction captured by receiver aperture
        receiver_radius = receiver_aperture_m / 2

        if w_eff <= 0:
            return 0.0

        # For Gaussian beam: fraction = 1 - exp(-2 * (a/w)^2)
        # where a = receiver radius
        fraction = 1 - np.exp(-2 * (receiver_radius / w_eff)**2)

        if fraction <= 0:
            return 100.0

        return float(-10 * np.log10(fraction))


@dataclass
class DetectorModel:
    """Detector characteristics and noise models"""

    efficiency: float = 0.80          # Quantum efficiency
    dark_count_rate: float = 1e-6     # Dark counts per gate
    background_noise: float = 1e-6    # Background counts per gate
    dead_time_ns: float = 10.0        # Detector dead time
    timing_jitter_ps: float = 100.0   # Timing jitter

    @classmethod
    def detection_probability(cls, mean_photon_number: float,
                              efficiency: float,
                              dark_count_rate: float,
                              background_noise: float) -> Tuple[float, float]:
        """
        Calculate detection probabilities for signal and noise.

        Returns:
            (p_detect_signal, p_detect_noise)
        """
        # Signal detection probability (Poisson statistics)
        # p_detect = 1 - exp(-μ * η)
        p_signal = 1 - np.exp(-mean_photon_number * efficiency)

        # Noise detection probability
        p_noise = dark_count_rate + background_noise

        return float(p_signal), float(p_noise)

    @classmethod
    def qber_from_noise(cls, p_signal: float, p_noise: float,
                        optical_error_rate: float = 0.015) -> float:
        """
        Calculate QBER from noise contributions.
        QBER = (optical_errors + noise_errors) / (signal + noise)
        """
        # Optical errors (misalignment, etc.)
        optical_errors = p_signal * optical_error_rate

        # Noise errors (random, 50% error rate)
        noise_errors = p_noise * 0.5

        total_detections = p_signal + p_noise
        total_errors = optical_errors + noise_errors

        if total_detections <= 0:
            return 0.5

        return float(total_errors / total_detections)


@dataclass
class RelayModel:
    """Trusted relay / HAP node model"""

    altitude_km: float = 20.0
    efficiency: float = 0.85
    aperture_m: float = 0.35

    # Additional relay losses (dB)
    coupling_loss_db: float = 1.0
    processing_loss_db: float = 0.5

    @classmethod
    def relay_loss_db(cls, efficiency: float = 0.85) -> float:
        """Total relay loss in dB"""
        return float(-10 * np.log10(efficiency))

    @classmethod
    def relay_qber(cls, link1_qber: float, link2_qber: float) -> float:
        """
        Calculate combined QBER after trusted relay.
        For trusted relay, QBER is approximately average of both links.
        """
        return float((link1_qber + link2_qber) / 2)


class QuantumChannelSimulator:
    """
    Full quantum channel simulator for FSO QKD.
    Combines all physics models to compute end-to-end performance.
    """

    def __init__(self, params: Optional[Any] = None):
        """
        Initialize with channel parameters.

        Args:
            params: ChannelParameters object or dict with parameters
        """
        if params is None:
            # Use defaults
            self.params = self._default_params()
        elif isinstance(params, dict):
            self.params = params
        else:
            self.params = params

        # Calculated values
        self.link1_distance_km = 0.0
        self.link2_distance_km = 0.0
        self.elevation_deg = 45.0

    def _default_params(self) -> Dict:
        return {
            'satellite_altitude_km': 500.0,
            'wavelength_nm': 1550.0,
            'transmitter_aperture_m': 0.25,
            'beam_divergence_urad': 10.0,
            'mean_photon_number': 0.6,
            'repetition_rate_hz': 10_000_000.0,
            'has_relay': True,
            'relay_altitude_km': 20.0,
            'relay_efficiency': 0.85,
            'relay_aperture_m': 0.35,
            'receiver_aperture_m': 0.60,
            'detector_efficiency': 0.80,
            'dark_count_rate': 1e-6,
            'background_noise': 1e-6,
            'optical_error_rate': 0.015,
            'fec_efficiency': 1.16,
            'visibility_km': 20.0,
            'atmospheric_condition': 'clear',
            'turbulence_level': 'moderate',
            'cn2_ground': 1e-14,
            'pointing_level': 'low',
            'pointing_error_urad': 2.5,
        }

    def set_geometry(self, elevation_deg: float = 45.0,
                     ground_station_alt_m: float = 0.0):
        """Calculate link distances based on geometry"""
        import math
        R_earth = 6371.0  # km

        h_sat = self.params['satellite_altitude_km']
        h_relay = self.params['relay_altitude_km']
        h_ground = ground_station_alt_m / 1000.0

        el_rad = math.radians(elevation_deg)

        # Satellite to Relay
        self.link1_distance_km = math.sqrt(
            (R_earth + h_sat)**2 + (R_earth + h_relay)**2 -
            2 * (R_earth + h_sat) * (R_earth + h_relay) * math.cos(el_rad)
        )

        # Relay to Ground
        self.link2_distance_km = math.sqrt(
            (R_earth + h_relay)**2 + (R_earth + h_ground)**2 -
            2 * (R_earth + h_relay) * (R_earth + h_ground) * math.cos(el_rad)
        )

        self.elevation_deg = elevation_deg

    def calculate_link_budget(self, distance_km: float,
                               is_uplink: bool = True) -> Dict[str, float]:
        """Calculate complete link budget for a single hop"""
        p = self.params

        # Atmospheric condition enum
        condition_map = {
            'clear': AtmosphericCondition.CLEAR,
            'haze': AtmosphericCondition.HAZE,
            'light_fog': AtmosphericCondition.LIGHT_FOG,
            'moderate_fog': AtmosphericCondition.MODERATE_FOG,
            'heavy_fog': AtmosphericCondition.HEAVY_FOG,
            'light_rain': AtmosphericCondition.LIGHT_RAIN,
            'moderate_rain': AtmosphericCondition.MODERATE_RAIN,
            'heavy_rain': AtmosphericCondition.HEAVY_RAIN,
        }
        condition = condition_map.get(p['atmospheric_condition'], AtmosphericCondition.CLEAR)

        turbulence_map = {
            'weak': TurbulenceLevel.WEAK,
            'moderate': TurbulenceLevel.MODERATE,
            'strong': TurbulenceLevel.STRONG,
        }
        turbulence = turbulence_map.get(p['turbulence_level'], TurbulenceLevel.MODERATE)

        pointing_map = {
            'low': PointingLevel.LOW,
            'medium': PointingLevel.MEDIUM,
            'high': PointingLevel.HIGH,
        }
        pointing = pointing_map.get(p['pointing_level'], PointingLevel.LOW)

        # 1. Geometric loss
        geometric_loss = GeometricLossModel.geometric_loss_db(
            p['transmitter_aperture_m'],
            p['receiver_aperture_m'] if not is_uplink else p['relay_aperture_m'],
            p['beam_divergence_urad'],
            distance_km,
            p['wavelength_nm']
        )

        # 2. Atmospheric loss
        atmospheric_loss = AtmosphericModel.atmospheric_loss_db(
            distance_km, condition, p['visibility_km'], p['wavelength_nm']
        )

        # 3. Pointing loss
        # Beam waist at receiver
        beam_waist = PointingModel.beam_waist_at_receiver(
            p['transmitter_aperture_m'],
            p['beam_divergence_urad'],
            distance_km,
            p['wavelength_nm']
        )
        pointing_loss = PointingModel.pointing_loss_db(
            p['pointing_error_urad'],
            beam_waist,
            p['wavelength_nm'],
            distance_km
        )

        # 4. Turbulence
        cn2 = p['cn2_ground']  # Simplified - use ground value
        rytov = TurbulenceModel.rytov_variance(cn2, distance_km, p['wavelength_nm'])
        scintillation = TurbulenceModel.scintillation_index(rytov)

        # Turbulence-induced fading loss (approximate)
        turbulence_loss = 10 * np.log10(1 + scintillation) if scintillation > 0 else 0.0

        # Total channel loss
        total_loss = geometric_loss + atmospheric_loss + pointing_loss + turbulence_loss

        # Transmittance
        transmittance = 10**(-total_loss / 10)

        return {
            'distance_km': distance_km,
            'geometric_loss_db': geometric_loss,
            'atmospheric_loss_db': atmospheric_loss,
            'pointing_loss_db': pointing_loss,
            'turbulence_loss_db': turbulence_loss,
            'rytov_variance': rytov,
            'scintillation_index': scintillation,
            'total_loss_db': total_loss,
            'transmittance': transmittance,
            'beam_waist_m': beam_waist,
        }

    def simulate_bb84(self, num_bits: int = None) -> Dict[str, Any]:
        """
        Run full BB84 simulation with physics model.

        Returns:
            Dictionary with all simulation results
        """
        p = self.params
        if num_bits is None:
            num_bits = p['num_bits']

        # Calculate link budgets
        if p['has_relay']:
            # Two-hop: Satellite -> Relay -> Ground
            link1 = self.calculate_link_budget(self.link1_distance_km, is_uplink=True)
            link2 = self.calculate_link_budget(self.link2_distance_km, is_uplink=False)

            # Relay loss
            relay_loss = RelayModel.relay_loss_db(p['relay_efficiency'])

            # Total transmittance
            total_transmittance = link1['transmittance'] * link2['transmittance'] * (10**(-relay_loss/10))
            total_loss_db = -10 * np.log10(total_transmittance)

            # QBER for each link
            p_signal1, p_noise1 = DetectorModel.detection_probability(
                p['mean_photon_number'], p['detector_efficiency'],
                p['dark_count_rate'], p['background_noise']
            )
            # Account for channel loss
            p_signal1 *= link1['transmittance']
            p_signal2 = p_signal1 * link2['transmittance'] * p['relay_efficiency']

            qber1 = DetectorModel.qber_from_noise(p_signal1, p_noise1, p['optical_error_rate'])
            qber2 = DetectorModel.qber_from_noise(p_signal2, p_noise1, p['optical_error_rate'])

            # Combined QBER (trusted relay)
            qber = RelayModel.relay_qber(qber1, qber2)

            # Detection rate
            detection_rate = p_signal2 + p_noise1

        else:
            # Direct link: Satellite -> Ground
            total_distance = self.link1_distance_km + self.link2_distance_km
            link = self.calculate_link_budget(total_distance, is_uplink=False)

            total_transmittance = link['transmittance']
            total_loss_db = link['total_loss_db']
            relay_loss = 0.0

            p_signal, p_noise = DetectorModel.detection_probability(
                p['mean_photon_number'], p['detector_efficiency'],
                p['dark_count_rate'], p['background_noise']
            )
            p_signal *= total_transmittance

            qber = DetectorModel.qber_from_noise(p_signal, p_noise, p['optical_error_rate'])
            detection_rate = p_signal + p_noise

        # Secret key rate calculation (GLLP formula with finite-size effects)
        # R = q * [1 - h(QBER) - f * h(QBER)] * detection_rate * repetition_rate
        # where q = 1/2 for BB84 (basis sifting), f = FEC efficiency

        # Binary entropy function
        def h2(x):
            if x <= 0 or x >= 1:
                return 0.0
            return -x * np.log2(x) - (1-x) * np.log2(1-x)

        # Sifting factor (1/2 for BB84)
        q = 0.5

        # Error correction leakage
        leak_ec = p['fec_efficiency'] * h2(qber)

        # Secret key fraction per sifted bit
        skr_fraction = max(0, q * (1 - h2(qber) - leak_ec))

        # Raw key rate
        raw_key_rate = detection_rate * p['repetition_rate_hz']

        # Sifted key rate
        sifted_key_rate = raw_key_rate * q

        # Secret key rate (bps)
        secret_key_rate = sifted_key_rate * skr_fraction

        # Secure key length for given number of bits
        secure_key_length = int(secret_key_rate * (num_bits / p['repetition_rate_hz']))

        # SNR
        if detection_rate > 0:
            snr_db = 10 * np.log10(p_signal / p_noise) if p_noise > 0 else 100.0
        else:
            snr_db = 0.0

        # Monte Carlo statistics
        mc_stats = self._monte_carlo_analysis(num_bits)

        return {
            'num_bits': num_bits,
            'photons_transmitted': int(num_bits * p['mean_photon_number']),
            'photons_detected': int(detection_rate * num_bits),
            'detection_rate': detection_rate,
            'raw_key_length': int(raw_key_rate * (num_bits / p['repetition_rate_hz'])),
            'sifted_key_length': int(sifted_key_rate * (num_bits / p['repetition_rate_hz'])),
            'sifting_ratio': q,
            'error_bits': int(qber * sifted_key_rate * (num_bits / p['repetition_rate_hz'])),
            'qber': qber,
            'qber_percent': qber * 100,
            'secret_key_rate': secret_key_rate,
            'secure_key_length': secure_key_length,
            'is_secure': qber < 0.11,  # BB84 security threshold
            'security_status_message': 'Secure' if qber < 0.11 else 'Insecure - QBER > 11%',
            'channel_loss_db': total_loss_db,
            'snr_db': snr_db,

            # Link budget breakdown
            'link1_loss_db': link1['total_loss_db'] if p['has_relay'] else total_loss_db,
            'link2_loss_db': link2['total_loss_db'] if p['has_relay'] else 0.0,
            'geometric_loss_db': link1['geometric_loss_db'] + (link2['geometric_loss_db'] if p['has_relay'] else 0),
            'atmospheric_loss_db': link1['atmospheric_loss_db'] + (link2['atmospheric_loss_db'] if p['has_relay'] else 0),
            'pointing_loss_db': link1['pointing_loss_db'] + (link2['pointing_loss_db'] if p['has_relay'] else 0),
            'relay_loss_db': relay_loss,
            'detector_loss_db': -10 * np.log10(p['detector_efficiency']),
            'total_transmittance': total_transmittance,

            # Turbulence & Pointing
            'effective_cn2': p['cn2_ground'],
            'rytov_variance': link1['rytov_variance'] + (link2['rytov_variance'] if p['has_relay'] else 0),
            'scintillation_index': max(link1['scintillation_index'], link2['scintillation_index'] if p['has_relay'] else 0),
            'pointing_jitter_urad': p['pointing_error_urad'],
            'beam_waist_receiver_m': link1['beam_waist_m'],

            # Monte Carlo
            'monte_carlo': mc_stats,

            # Curves for plotting
            'loss_vs_distance_curve': self._generate_loss_curve(),
            'qber_vs_turbulence_curve': self._generate_qber_vs_turbulence(),
            'qber_vs_pointing_curve': self._generate_qber_vs_pointing(),
            'key_rate_vs_conditions_curve': self._generate_key_rate_vs_conditions(),
        }

    def _monte_carlo_analysis(self, num_bits: int, iterations: int = None) -> Dict:
        """Run Monte Carlo simulation for statistical analysis"""
        p = self.params
        if iterations is None:
            iterations = min(p['monte_carlo_iterations'], 1000)

        qber_samples = []
        skr_samples = []
        loss_samples = []

        for _ in range(iterations):
            # Add random fluctuations
            # Turbulence fluctuation
            cn2_fluct = p['cn2_ground'] * np.random.lognormal(0, 0.3)
            pointing_fluct = p['pointing_error_urad'] * np.random.lognormal(0, 0.2)

            # Temporarily modify params
            orig_cn2 = p['cn2_ground']
            orig_pointing = p['pointing_error_urad']
            p['cn2_ground'] = cn2_fluct
            p['pointing_error_urad'] = pointing_fluct

            result = self.simulate_bb84(1000)  # Smaller sample for MC

            qber_samples.append(result['qber'])
            skr_samples.append(result['secret_key_rate'])
            loss_samples.append(result['channel_loss_db'])

            # Restore
            p['cn2_ground'] = orig_cn2
            p['pointing_error_urad'] = orig_pointing

        qber_samples = np.array(qber_samples)
        skr_samples = np.array(skr_samples)
        loss_samples = np.array(loss_samples)

        # Histogram
        hist, bin_edges = np.histogram(qber_samples * 100, bins=20, density=True)
        bin_centers = (bin_edges[:-1] + bin_edges[1:]) / 2

        return {
            'iterations': iterations,
            'mean_qber': float(np.mean(qber_samples)),
            'std_qber': float(np.std(qber_samples)),
            'ci_95_lower': float(np.percentile(qber_samples, 2.5)),
            'ci_95_upper': float(np.percentile(qber_samples, 97.5)),
            'min_qber': float(np.min(qber_samples)),
            'max_qber': float(np.max(qber_samples)),
            'mean_secret_key_rate': float(np.mean(skr_samples)),
            'std_secret_key_rate': float(np.std(skr_samples)),
            'min_secret_key_rate': float(np.min(skr_samples)),
            'max_secret_key_rate': float(np.max(skr_samples)),
            'mean_channel_loss_db': float(np.mean(loss_samples)),
            'std_channel_loss_db': float(np.std(loss_samples)),
            'histogram_qber': [
                {'bin_center_percent': float(c), 'count': int(h * iterations),
                 'relative_frequency': float(h / iterations)}
                for c, h in zip(bin_centers, hist)
            ],
            'confidence_interval_percent': 95.0,
        }

    def _generate_loss_curve(self, max_distance: float = 1000.0, points: int = 50) -> List[Dict]:
        """Generate loss vs distance curve"""
        distances = np.linspace(10, max_distance, points)
        curve = []

        for d in distances:
            link = self.calculate_link_budget(d)
            curve.append({
                'distance_km': float(d),
                'channel_loss_db': link['total_loss_db'],
                'atmospheric_loss_db': link['atmospheric_loss_db'],
                'geometric_loss_db': link['geometric_loss_db'],
            })

        return curve

    def _generate_qber_vs_turbulence(self, points: int = 20) -> List[Dict]:
        """Generate QBER vs turbulence curve"""
        cn2_values = np.logspace(-16, -12, points)
        curve = []

        orig_cn2 = self.params['cn2_ground']

        for cn2 in cn2_values:
            self.params['cn2_ground'] = cn2
            result = self.simulate_bb84(1000)
            curve.append({
                'cn2': float(cn2),
                'rytov_variance': result['rytov_variance'],
                'scintillation_index': result['scintillation_index'],
                'qber_percent': result['qber_percent'],
                'snr_db': result['snr_db'],
            })

        self.params['cn2_ground'] = orig_cn2
        return curve

    def _generate_qber_vs_pointing(self, points: int = 20) -> List[Dict]:
        """Generate QBER vs pointing error curve"""
        pointing_values = np.linspace(0.1, 50, points)
        curve = []

        orig_pointing = self.params['pointing_error_urad']

        for pe in pointing_values:
            self.params['pointing_error_urad'] = pe
            result = self.simulate_bb84(1000)

            # Calculate pointing loss
            link1 = self.calculate_link_budget(self.link1_distance_km)
            pointing_loss = PointingModel.pointing_loss_db(
                pe, link1['beam_waist_m'], self.params['wavelength_nm'], self.link1_distance_km
            )

            curve.append({
                'pointing_jitter_urad': float(pe),
                'pointing_loss_db': pointing_loss,
                'qber_percent': result['qber_percent'],
                'snr_db': result['snr_db'],
            })

        self.params['pointing_error_urad'] = orig_pointing
        return curve

    def _generate_key_rate_vs_conditions(self) -> List[Dict]:
        """Generate key rate vs atmospheric conditions curve"""
        conditions = [
            ('Clear', AtmosphericCondition.CLEAR, 20.0),
            ('Haze', AtmosphericCondition.HAZE, 10.0),
            ('Light Fog', AtmosphericCondition.LIGHT_FOG, 2.0),
            ('Moderate Fog', AtmosphericCondition.MODERATE_FOG, 0.5),
            ('Heavy Fog', AtmosphericCondition.HEAVY_FOG, 0.1),
            ('Light Rain', AtmosphericCondition.LIGHT_RAIN, 5.0),
            ('Moderate Rain', AtmosphericCondition.MODERATE_RAIN, 2.0),
            ('Heavy Rain', AtmosphericCondition.HEAVY_RAIN, 0.5),
        ]

        curve = []
        orig_condition = self.params['atmospheric_condition']
        orig_vis = self.params['visibility_km']

        for name, cond, vis in conditions:
            self.params['atmospheric_condition'] = cond.value
            self.params['visibility_km'] = vis
            result = self.simulate_bb84(1000)

            curve.append({
                'condition': name,
                'qber_percent': result['qber_percent'],
                'channel_loss_db': result['channel_loss_db'],
                'secret_key_rate_kbps': result['secret_key_rate'] / 1000,
                'is_secure': result['is_secure'],
            })

        self.params['atmospheric_condition'] = orig_condition
        self.params['visibility_km'] = orig_vis
        return curve


# Convenience function
def simulate_quantum_channel(params: Dict, elevation_deg: float = 45.0) -> Dict:
    """Quick simulation function"""
    sim = QuantumChannelSimulator(params)
    sim.set_geometry(elevation_deg)
    return sim.simulate_bb84()