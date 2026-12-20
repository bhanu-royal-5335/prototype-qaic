# QuantumSim IBM Quantum
## BB84 QKD Simulation with IBM Quantum Integration

A complete Python implementation of hierarchical Free-Space Optical (FSO) Quantum Key Distribution (QKD) with:
- **Physics-based channel modeling** (atmospheric attenuation, turbulence, pointing jitter)
- **IBM Quantum hardware execution** (real quantum computers & simulators)
- **Rich visualizations** (circuit diagrams, link budgets, performance dashboards)
- **Interactive Plotly dashboards** for exploration

---

## 🏗️ Architecture

```
Alice (Satellite) ──FSO──► HAP Relay ──FSO──► Bob (Ground Station)
     │                        │                    │
  BB84 prep              Trusted              Measurement
  Weak coherent          Relay                BB84 measure
  pulses                                                      │
                                                          Classical
                                                          Post-processing
                                                          (sifting, EC, PA)
```

### Channel Model
- **Geometric loss**: Beam spreading & aperture truncation
- **Atmospheric loss**: Beer-Lambert law with visibility (Koschmieder)
- **Turbulence**: Rytov variance, scintillation index (Hufnagel-Valley Cn² profile)
- **Pointing jitter**: Gaussian displacement loss model
- **Relay**: Trusted node with coupling/processing losses
- **Detectors**: Efficiency, dark counts, background noise

### QKD Metrics
- **QBER** (Quantum Bit Error Rate)
- **Secret Key Rate** (GLLP formula with finite-size effects)
- **Secure Key Length**
- **SNR**, Detection Rate, Sifting Ratio

---

## 🚀 Quick Start

### Installation

```bash
cd quantum_ibm
pip install -r requirements.txt
```

### IBM Quantum Setup

1. Get your API token from [IBM Quantum Platform](https://quantum-computing.ibm.com/)
2. Set environment variable:
```bash
export IBM_QUANTUM_TOKEN="your_token_here"
# Optional: custom instance
export IBM_QUANTUM_INSTANCE="ibm-q/open/main"
```

---

## 📖 Usage

### 1. Physics Simulation (No IBM Quantum Required)

```bash
# Basic simulation
python -m quantum_ibm.main simulate --bits 10000 --elevation 45

# With relay and custom conditions
python -m quantum_ibm.main simulate \
  --bits 20000 \
  --elevation 60 \
  --relay \
  --relay-alt 20 \
  --condition moderate_fog \
  --visibility 2 \
  --turbulence strong \
  --pointing medium \
  --output results.json \
  --viz
```

### 2. Execute on IBM Quantum Hardware

```bash
# BB84 on real hardware
python -m quantum_ibm.main ibm --circuit bb84 --qubits 10 --shots 10000

# With eavesdropper simulation
python -m quantum_ibm.main ibm --circuit bb84 --qubits 10 --shots 10000 --eve --eve-prob 0.5

# With channel noise
python -m quantum_ibm.main ibm --circuit bb84 --qubits 10 --shots 10000 --noise --depolarizing 0.01

# Force simulator
python -m quantum_ibm.main ibm --circuit bb84 --qubits 10 --shots 10000 --simulator
```

### 3. Generate Visualizations

```bash
# From saved results
python -m quantum_ibm.main visualize --input results.json --dashboard --interactive --all

# Specific format
python -m quantum_ibm.main visualize --input results.json --format pdf
```

### 4. Compare Scenarios

```bash
python -m quantum_ibm.main compare \
  --scenario clear \
  --scenario haze \
  --scenario light_fog \
  --scenario moderate_fog \
  --scenario heavy_fog \
  --bits 5000 \
  --relay \
  --viz
```

### 5. Complete Workflow

```bash
python -m quantum_ibm.main workflow \
  --bits 5000 \
  --elevation 45 \
  --relay \
  --condition clear \
  --ibm \
  --ibm-qubits 10 \
  --shots 5000 \
  --viz
```

### 6. Circuit Diagrams

```bash
# Generate circuit diagram
python -m quantum_ibm.main circuit --type bb84 --qubits 5 --output circuit.png

# Text output
python -m quantum_ibm.main circuit --type bb84 --qubits 5 --format text
```

---

## 🐍 Python API

### Physics Simulation

```python
from quantum_ibm.config import CHANNEL_PARAMS, PRESET_GROUND_STATIONS
from quantum_ibm.simulation import QuantumChannelSimulator

# Configure parameters
params = CHANNEL_PARAMS
params.satellite_altitude_km = 500.0
params.has_relay = True
params.relay_altitude_km = 20.0
params.atmospheric_condition = "clear"
params.visibility_km = 20.0
params.turbulence_level = "moderate"
params.num_bits = 10000

# Select ground station
gs = PRESET_GROUND_STATIONS[3]  # Rayalaseema

# Run simulation
sim = QuantumChannelSimulator(params)
sim.set_geometry(elevation_deg=45.0, ground_station_alt_m=gs.altitude_m)
result = sim.simulate_bb84(10000)

print(f"QBER: {result['qber_percent']:.2f}%")
print(f"Secret Key Rate: {result['secret_key_rate']:.0f} bps")
print(f"Secure: {result['is_secure']}")
```

### IBM Quantum Execution

```python
from quantum_ibm.circuits import create_bb84_circuit, Basis, EavesdropperConfig
from quantum_ibm.ibm_executor import IBMQuantumExecutor
import numpy as np

# Create BB84 circuit
alice_bits = np.random.randint(0, 2, 10).tolist()
alice_bases = np.random.choice([Basis.Z, Basis.X], 10).tolist()
bob_bases = np.random.choice([Basis.Z, Basis.X], 10).tolist()

circuit = create_bb84_circuit(10, alice_bits, alice_bases, bob_bases)

# Execute on IBM Quantum
executor = IBMQuantumExecutor()
if executor.connect():
    executor.initialize_session()
    result = executor.execute_circuit(circuit, shots=10000)
    executor.close_session()

    print(f"Job ID: {result.job_id}")
    print(f"Counts: {result.counts}")
```

### Visualizations

```python
from quantum_ibm.visualization import (
    save_all_visualizations,
    create_performance_dashboard,
    create_interactive_dashboard
)

# Generate all visualizations
save_all_visualizations(result, "outputs/charts", "dark")

# Or create specific ones
create_performance_dashboard(result, "dashboard.png", "dark")
create_interactive_dashboard(result, "dashboard.html")
```

---

## 📁 Project Structure

```
quantum_ibm/
├── __init__.py              # Package init
├── config.py                # Configuration (IBM, channel params, viz)
├── circuits.py              # BB84/E91/Decoy circuit builders
├── simulation.py            # Physics-based channel simulation
├── ibm_executor.py          # IBM Quantum execution engine
├── visualization.py         # Matplotlib + Plotly visualizations
├── main.py                  # CLI entry point
├── requirements.txt         # Dependencies
└── README.md               # This file
```

---

## 🎨 Visualization Examples

The package generates:

1. **Circuit Diagrams** - Publication-quality quantum circuits
2. **Link Budget Waterfall** - Component-by-component loss breakdown
3. **QBER vs Distance** - Performance across link distances
4. **QBER vs Turbulence** - Impact of atmospheric turbulence (Cn²)
5. **QBER vs Pointing** - Pointing jitter sensitivity
6. **Key Rate vs Conditions** - Performance in different weather
7. **Monte Carlo Distributions** - Statistical confidence intervals
8. **Performance Dashboard** - Comprehensive KPI overview
9. **Interactive HTML Dashboard** - Plotly-based exploration
10. **Scenario Comparison** - Side-by-side condition analysis
11. **Relay Comparison** - Before/after relay improvement

---

## 🔬 Scientific Background

### BB84 Protocol
- Alice prepares qubits in random bases (Z/X)
- Bob measures in random bases
- Basis reconciliation (sifting) keeps matching bases
- Error correction + privacy amplification → secret key

### Security Threshold
- **QBER < 11%**: Secure (BB84 with one-way post-processing)
- **QBER < 20%**: Secure with two-way post-processing
- **QBER ≥ 25%**: Insecure (Eve can extract full key)

### Channel Physics
- **Geometric loss**: `L_geo = -10 log₁₀(1 - exp(-2(a/w)²))`
- **Atmospheric loss**: `L_atm = β × d` (Beer-Lambert)
- **Turbulence**: Rytov variance `σ²_R = 1.23 Cn² k^(7/6) L^(11/6)`
- **Pointing loss**: `L_point = -10 log₁₀(exp(-2(σ_s/w)²))`

---

## 📊 Example Output

```
🔬 Running Quantum Channel Simulation
==================================================
📍 Ground Station: Rayalaseema OGS (NASA POWER) (14.0°N, 78.0°E, 604m)
🛰️  Satellite Altitude: 500 km
🔗 Link 1 (Sat→Relay): 512.3 km
🔗 Link 2 (Relay→GS): 245.7 km
🌤️  Condition: clear | Visibility: 20.0 km
🌊 Turbulence: moderate | Cn²: 1.0e-14
🎯 Pointing: low | Error: 2.5 µrad
🔐 Relay: Yes @ 20.0 km

📊 Simulation Results
------------------------------
QBER:              4.23%
Channel Loss:      38.52 dB
Secret Key Rate:   124,500 bps
Secure Key Length: 1245 bits
Detection Rate:    12.34%
SNR:               18.7 dB
Security:          ✅ SECURE

🔗 Link Budget Breakdown
------------------------------
  Geometric Loss:    12.3 dB
  Atmospheric Loss:  8.2 dB
  Pointing Loss:     3.1 dB
  Relay Loss:        0.7 dB
  Detector Loss:     1.0 dB
  Total:             38.5 dB

📡 Relay Improvement
------------------------------
  Loss Reduction:    15.2 dB
  QBER Reduction:    45.3%
  Key Rate Gain:     32.1x
  Summary: Relay reduces total loss by 15.2 dB, enabling secure key generation
```

---

## 🛠️ Development

```bash
# Install dev dependencies
pip install pytest black ruff

# Run tests
pytest tests/

# Format code
black quantum_ibm/
ruff check quantum_ibm/
```

---

## 📝 License

MIT License - See LICENSE file for details.

---

## 🤝 Contributing

1. Fork the repository
2. Create feature branch
3. Add tests for new functionality
4. Ensure all tests pass
5. Submit pull request

---

## 📚 References

1. Bennett & Brassard, "Quantum Cryptography: Public Key Distribution and Coin Tossing" (1984)
2. Lo et al., "Decoy State Quantum Key Distribution" (2005)
3. Scarani et al., "The Security of Practical Quantum Key Distribution" (2009)
4. Andrews & Phillips, "Laser Beam Scintillation with Applications" (2005)
5. NASA POWER Project - Meteorological Data
6. CelesTrak - Satellite Orbital Elements
7. Qiskit Documentation - IBM Quantum SDK