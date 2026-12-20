"""
BB84 Quantum Circuit Builder
=============================
Constructs quantum circuits for BB84 QKD protocol with support for:
- Standard BB84 (prepare & measure)
- Entanglement-based BB84 (E91)
- Decoy-state BB84
- Eavesdropping attacks (intercept-resend, photon-number-splitting)
- Relay-based hierarchical QKD (Alice -> Satellite -> HAP -> Bob)
"""

from typing import List, Tuple, Optional, Dict, Any, Literal, TYPE_CHECKING
from dataclasses import dataclass, field
from enum import Enum
import numpy as np

# Qiskit imports
if TYPE_CHECKING:
    from qiskit import QuantumCircuit, QuantumRegister, ClassicalRegister
    from qiskit.circuit import Parameter, ParameterVector
    from qiskit.circuit.library import RYGate, RXGate, RZGate, HGate, XGate, ZGate, SGate, TGate
    from qiskit.visualization import circuit_drawer, HAS_MATPLOTLIB
    from qiskit.quantum_info import Statevector, DensityMatrix, random_statevector
    from qiskit.visualization.bloch import Arrow3D
    QISKIT_AVAILABLE = True
else:
    try:
        from qiskit import QuantumCircuit, QuantumRegister, ClassicalRegister
        from qiskit.circuit import Parameter, ParameterVector
        from qiskit.circuit.library import RYGate, RXGate, RZGate, HGate, XGate, ZGate, SGate, TGate
        from qiskit.visualization import circuit_drawer, HAS_MATPLOTLIB
        from qiskit.quantum_info import Statevector, DensityMatrix, random_statevector
        from qiskit.visualization.bloch import Arrow3D
        QISKIT_AVAILABLE = True
    except ImportError:
        QISKIT_AVAILABLE = False
        QuantumCircuit = None
        QuantumRegister = None
        ClassicalRegister = None


class Basis(Enum):
    """Measurement basis for BB84"""
    Z = "Z"      # Computational basis (|0>, |1>)
    X = "X"      # Hadamard basis (|+>, |->)


class BitValue(Enum):
    """Bit values"""
    ZERO = 0
    ONE = 1


@dataclass
class BB84Qubit:
    """Represents a single qubit in BB84 protocol"""
    bit: int              # 0 or 1
    basis: Basis          # Z or X basis
    qubit_index: int      # Position in the sequence

    def __post_init__(self):
        if self.bit not in (0, 1):
            raise ValueError("Bit must be 0 or 1")
        if not isinstance(self.basis, Basis):
            raise ValueError("Basis must be Basis.Z or Basis.X")


@dataclass
class EavesdropperConfig:
    """Configuration for eavesdropping attacks"""
    enabled: bool = False
    attack_type: Literal["intercept_resend", "photon_number_splitting",
                         "measure_resend", "coherent_attack"] = "intercept_resend"
    probability: float = 1.0  # Fraction of qubits attacked
    eve_basis: Optional[Basis] = None  # If None, Eve chooses randomly


@dataclass
class ChannelNoiseConfig:
    """Quantum channel noise parameters"""
    depolarizing_prob: float = 0.0
    amplitude_damping_prob: float = 0.0
    phase_damping_prob: float = 0.0
    bit_flip_prob: float = 0.0
    phase_flip_prob: float = 0.0
    thermal_relaxation_t1: Optional[float] = None  # microseconds
    thermal_relaxation_t2: Optional[float] = None  # microseconds


class BB84CircuitBuilder:
    """
    Builds BB84 quantum circuits for IBM Quantum execution.

    Supports multiple protocols:
    - prepare_measure: Standard BB84 (Alice prepares, Bob measures)
    - entanglement_based: E91 protocol (entangled pairs)
    - decoy_state: Decoy-state BB84 with multiple intensities
    """

    def __init__(self, num_qubits: int = 1, protocol: str = "prepare_measure"):
        if not QISKIT_AVAILABLE:
            raise ImportError(
                "Qiskit not installed. Run: pip install "
                '"qiskit[visualization]" qiskit-ibm-runtime'
            )

        self.num_qubits = num_qubits
        self.protocol = protocol
        self.circuit: Optional[QuantumCircuit] = None
        self.alice_bits: List[int] = []
        self.alice_bases: List[Basis] = []
        self.bob_bases: List[Basis] = []
        self.eve_config: Optional[EavesdropperConfig] = None
        self.noise_config: Optional[ChannelNoiseConfig] = None

    def set_alice_preparation(self, bits: List[int], bases: List[Basis]):
        """Set Alice's bit and basis choices"""
        if len(bits) != len(bases):
            raise ValueError("Bits and bases must have same length")
        if len(bits) != self.num_qubits:
            raise ValueError(f"Expected {self.num_qubits} qubits, got {len(bits)}")
        self.alice_bits = bits
        self.alice_bases = bases

    def set_bob_measurement(self, bases: List[Basis]):
        """Set Bob's measurement basis choices"""
        if len(bases) != self.num_qubits:
            raise ValueError(f"Expected {self.num_qubits} bases, got {len(bases)}")
        self.bob_bases = bases

    def set_eavesdropper(self, config: EavesdropperConfig):
        """Configure eavesdropping attack"""
        self.eve_config = config

    def set_channel_noise(self, config: ChannelNoiseConfig):
        """Configure channel noise"""
        self.noise_config = config

    def _prepare_qubit(self, qc: QuantumCircuit, qubit_idx: int, bit: int, basis: Basis):
        """Prepare a single qubit in the specified state"""
        if basis == Basis.Z:
            # Z basis: |0> or |1>
            if bit == 1:
                qc.x(qubit_idx)
        else:  # Basis.X
            # X basis: |+> or |->
            qc.h(qubit_idx)
            if bit == 1:
                qc.z(qubit_idx)

    def _measure_qubit(self, qc: QuantumCircuit, qubit_idx: int, clbit_idx: int, basis: Basis):
        """Measure a single qubit in the specified basis"""
        if basis == Basis.X:
            qc.h(qubit_idx)
        qc.measure(qubit_idx, clbit_idx)

    def _apply_eavesdropping(self, qc: QuantumCircuit, qubit_idx: int, eve_basis: Basis):
        """Apply intercept-resend attack by Eve"""
        # Eve measures in her basis
        eve_clbit = qc.num_clbits
        qc.add_register(ClassicalRegister(1, f"eve_{qubit_idx}"))

        if eve_basis == Basis.X:
            qc.h(qubit_idx)
        qc.measure(qubit_idx, eve_clbit)

        # Eve re-prepares based on her measurement
        # This is a simplified model - in reality, she'd need classical feedforward
        # For simulation, we apply conditional operations
        with qc.if_test((eve_clbit, 1)):
            if eve_basis == Basis.Z:
                qc.x(qubit_idx)
            else:
                qc.h(qubit_idx)
                qc.z(qubit_idx)
                qc.h(qubit_idx)

    def _apply_channel_noise(self, qc: QuantumCircuit, qubit_idx: int):
        """Apply noise channels to simulate decoherence"""
        if not self.noise_config:
            return

        nc = self.noise_config

        # Add noise using Kraus operators or built-in noise
        if nc.depolarizing_prob > 0:
            # Depolarizing channel approximation
            p = nc.depolarizing_prob
            qc.rx(np.arccos(1 - 2*p), qubit_idx)  # Approximation

        if nc.bit_flip_prob > 0:
            # Bit flip channel
            from qiskit.circuit.library import XGate
            qc.append(XGate().power(nc.bit_flip_prob), [qubit_idx])

        if nc.phase_flip_prob > 0:
            # Phase flip channel
            from qiskit.circuit.library import ZGate
            qc.append(ZGate().power(nc.phase_flip_prob), [qubit_idx])

    def build_prepare_measure_circuit(self) -> QuantumCircuit:
        """
        Build standard BB84 prepare-and-measure circuit.

        Circuit structure:
        Alice: prepares qubits in random bases
        Channel: noise + optional eavesdropping
        Bob: measures in random bases
        """
        qr = QuantumRegister(self.num_qubits, "q")
        cr_alice = ClassicalRegister(self.num_qubits, "alice_basis")
        cr_bob = ClassicalRegister(self.num_qubits, "bob_result")
        cr_bob_basis = ClassicalRegister(self.num_qubits, "bob_basis")

        qc = QuantumCircuit(qr, cr_alice, cr_bob, cr_bob_basis, name="BB84_PrepareMeasure")

        # Record Alice's basis choices (for sifting later)
        for i, basis in enumerate(self.alice_bases):
            if basis == Basis.X:
                qc.x(cr_alice[i])  # Mark X basis with 1

        # Alice prepares qubits
        for i in range(self.num_qubits):
            self._prepare_qubit(qc, i, self.alice_bits[i], self.alice_bases[i])

        qc.barrier(label="Channel")

        # Apply channel noise
        for i in range(self.num_qubits):
            self._apply_channel_noise(qc, i)

        # Apply eavesdropping if configured
        if self.eve_config and self.eve_config.enabled:
            for i in range(self.num_qubits):
                if np.random.random() < self.eve_config.probability:
                    eve_basis = self.eve_config.eve_basis or np.random.choice([Basis.Z, Basis.X])
                    self._apply_eavesdropping(qc, i, eve_basis)

        qc.barrier(label="Bob Measurement")

        # Bob measures in his chosen bases
        for i in range(self.num_qubits):
            # Record Bob's basis
            if self.bob_bases[i] == Basis.X:
                qc.x(cr_bob_basis[i])
            self._measure_qubit(qc, i, i, self.bob_bases[i])

        self.circuit = qc
        return qc

    def build_entanglement_based_circuit(self) -> QuantumCircuit:
        """
        Build E91 entanglement-based QKD circuit.

        Alice and Bob share entangled pairs (Bell states).
        They measure in randomly chosen bases.
        """
        qr = QuantumRegister(2 * self.num_qubits, "q")
        cr_alice = ClassicalRegister(self.num_qubits, "alice_result")
        cr_bob = ClassicalRegister(self.num_qubits, "bob_result")
        cr_alice_basis = ClassicalRegister(self.num_qubits, "alice_basis")
        cr_bob_basis = ClassicalRegister(self.num_qubits, "bob_basis")

        qc = QuantumCircuit(qr, cr_alice, cr_bob, cr_alice_basis, cr_bob_basis,
                           name="E91_EntanglementBased")

        # Create Bell pairs (|Φ+> = (|00> + |11>)/√2)
        for i in range(self.num_qubits):
            qc.h(2*i)
            qc.cx(2*i, 2*i + 1)

        qc.barrier(label="Distribution")

        # Apply channel noise to both qubits
        for i in range(2 * self.num_qubits):
            self._apply_channel_noise(qc, i)

        qc.barrier(label="Measurement")

        # Alice and Bob measure in random bases
        for i in range(self.num_qubits):
            # Alice's basis
            if self.alice_bases[i] == Basis.X:
                qc.x(cr_alice_basis[i])
                qc.h(2*i)
            qc.measure(2*i, i)

            # Bob's basis
            if self.bob_bases[i] == Basis.X:
                qc.x(cr_bob_basis[i])
                qc.h(2*i + 1)
            qc.measure(2*i + 1, i + self.num_qubits)

        self.circuit = qc
        return qc

    def build_decoy_state_circuit(self, intensities: List[float] = None) -> QuantumCircuit:
        """
        Build decoy-state BB84 circuit with multiple intensities.

        Args:
            intensities: List of mean photon numbers [signal, decoy1, decoy2, ...]
                        Default: [0.6, 0.1, 0.01] (signal, decoy, vacuum)
        """
        if intensities is None:
            intensities = [0.6, 0.1, 0.01]  # signal, decoy, vacuum

        num_intensities = len(intensities)
        total_qubits = self.num_qubits * num_intensities

        qr = QuantumRegister(total_qubits, "q")
        cr_bob = ClassicalRegister(total_qubits, "bob_result")
        cr_bob_basis = ClassicalRegister(total_qubits, "bob_basis")
        cr_intensity = ClassicalRegister(total_qubits, "intensity")

        qc = QuantumCircuit(qr, cr_bob, cr_bob_basis, cr_intensity, name="BB84_DecoyState")

        qubit_idx = 0
        for intensity_idx, intensity in enumerate(intensities):
            # Generate random bits for this intensity
            bits = np.random.randint(0, 2, self.num_qubits)
            bases = np.random.choice([Basis.Z, Basis.X], self.num_qubits)

            # Mark intensity
            for i in range(self.num_qubits):
                # Encode intensity in classical register (simplified)
                if intensity_idx == 1:  # decoy
                    qc.x(cr_intensity[qubit_idx])
                elif intensity_idx == 2:  # vacuum
                    qc.x(cr_intensity[qubit_idx])
                    qc.x(cr_intensity[qubit_idx + 1]) if qubit_idx + 1 < total_qubits else None

            # Prepare qubits with given intensity
            # Note: True decoy-state requires photon number control
            # This simulates the protocol structure
            for i in range(self.num_qubits):
                self._prepare_qubit(qc, qubit_idx, bits[i], bases[i])
                qubit_idx += 1

        qc.barrier(label="Channel")

        # Channel noise
        for i in range(total_qubits):
            self._apply_channel_noise(qc, i)

        qc.barrier(label="Measurement")

        # Bob measures all
        qubit_idx = 0
        for intensity_idx in range(num_intensities):
            bases = np.random.choice([Basis.Z, Basis.X], self.num_qubits)
            for i in range(self.num_qubits):
                if bases[i] == Basis.X:
                    qc.x(cr_bob_basis[qubit_idx])
                self._measure_qubit(qc, qubit_idx, qubit_idx, bases[i])
                qubit_idx += 1

        self.circuit = qc
        return qc

    def build_relay_circuit(self, num_relays: int = 1) -> QuantumCircuit:
        """
        Build hierarchical QKD circuit with trusted relays.

        Architecture: Alice -> Relay1 -> Relay2 -> ... -> Bob
        Each hop performs BB84, then classical key relay.
        """
        # For quantum circuit, we model one hop at a time
        # The full protocol is classical post-processing of multiple BB84 runs
        return self.build_prepare_measure_circuit()

    def get_circuit(self) -> Optional[QuantumCircuit]:
        """Get the built circuit"""
        return self.circuit

    def draw_circuit(self, output: str = "mpl", filename: str = None,
                     style: dict = None, **kwargs) -> Any:
        """
        Draw the circuit diagram.

        Args:
            output: 'mpl' (matplotlib), 'text', 'latex', 'latex_source'
            filename: Save to file if provided
            style: Custom style dictionary
            **kwargs: Additional arguments to circuit_drawer
        """
        if self.circuit is None:
            raise ValueError("No circuit built yet. Call build_*_circuit() first.")

        if style is None:
            style = {
                "backgroundcolor": "#0f172a",
                "linecolor": "#22d3ee",
                "gatefacecolor": "#8b5cf6",
                "measurefacecolor": "#f59e0b",
                "wirecolor": "#334155",
                "textcolor": "#f1f5f9",
                "creglinecolor": "#22c55e",
                "creglinestyle": "solid",
            }

        return circuit_drawer(self.circuit, output=output, filename=filename,
                             style=style, **kwargs)


def create_bb84_circuit(num_qubits: int = 10,
                        alice_bits: List[int] = None,
                        alice_bases: List[Basis] = None,
                        bob_bases: List[Basis] = None,
                        eve_config: EavesdropperConfig = None,
                        noise_config: ChannelNoiseConfig = None) -> QuantumCircuit:
    """
    Convenience function to create a complete BB84 circuit.

    Args:
        num_qubits: Number of qubits to simulate
        alice_bits: Alice's bit choices (random if None)
        alice_bases: Alice's basis choices (random if None)
        bob_bases: Bob's basis choices (random if None)
        eve_config: Eavesdropper configuration
        noise_config: Channel noise configuration

    Returns:
        Configured QuantumCircuit ready for execution
    """
    if alice_bits is None:
        alice_bits = np.random.randint(0, 2, num_qubits).tolist()
    if alice_bases is None:
        alice_bases = np.random.choice([Basis.Z, Basis.X], num_qubits).tolist()
    if bob_bases is None:
        bob_bases = np.random.choice([Basis.Z, Basis.X], num_qubits).tolist()

    builder = BB84CircuitBuilder(num_qubits, "prepare_measure")
    builder.set_alice_preparation(alice_bits, alice_bases)
    builder.set_bob_measurement(bob_bases)

    if eve_config:
        builder.set_eavesdropper(eve_config)
    if noise_config:
        builder.set_channel_noise(noise_config)

    return builder.build_prepare_measure_circuit()


def create_e91_circuit(num_pairs: int = 10,
                       alice_bases: List[Basis] = None,
                       bob_bases: List[Basis] = None,
                       noise_config: ChannelNoiseConfig = None) -> QuantumCircuit:
    """Create E91 entanglement-based QKD circuit"""
    if alice_bases is None:
        alice_bases = np.random.choice([Basis.Z, Basis.X], num_pairs).tolist()
    if bob_bases is None:
        bob_bases = np.random.choice([Basis.Z, Basis.X], num_pairs).tolist()

    builder = BB84CircuitBuilder(num_pairs, "entanglement_based")
    builder.set_alice_preparation([0]*num_pairs, alice_bases)  # Bits don't matter for prep
    builder.set_bob_measurement(bob_bases)

    if noise_config:
        builder.set_channel_noise(noise_config)

    return builder.build_entanglement_based_circuit()


def create_decoy_state_circuit(num_qubits: int = 10,
                               intensities: List[float] = None,
                               noise_config: ChannelNoiseConfig = None) -> QuantumCircuit:
    """Create decoy-state BB84 circuit"""
    builder = BB84CircuitBuilder(num_qubits, "decoy_state")
    if noise_config:
        builder.set_channel_noise(noise_config)
    return builder.build_decoy_state_circuit(intensities)