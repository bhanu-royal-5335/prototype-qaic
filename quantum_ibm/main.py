#!/usr/bin/env python3
"""
QuantumSim IBM Quantum - Main Entry Point
==========================================
Complete BB84 QKD simulation with IBM Quantum integration.

This script provides a command-line interface to:
1. Run physics-based FSO QKD simulations
2. Execute quantum circuits on IBM Quantum hardware
3. Generate circuit diagrams and visualizations
4. Create interactive dashboards

Usage:
    python -m quantum_ibm.main --help
    python -m quantum_ibm.main simulate --bits 10000 --elevation 45
    python -m quantum_ibm.main ibm --circuit bb84 --qubits 10 --shots 10000
    python -m quantum_ibm.main visualize --input results.json --dashboard
"""

import argparse
import sys
import json
import os
from pathlib import Path
from typing import Optional, Dict, Any
import numpy as np

# Add parent directory to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent))

from quantum_ibm.config import (
    IBM_CONFIG, CHANNEL_PARAMS, VIZ_CONFIG,
    PRESET_GROUND_STATIONS, QUANTUM_SATELLITES,
    SimulationMode
)
from quantum_ibm.simulation import (
    QuantumChannelSimulator, AtmosphericCondition, TurbulenceLevel, PointingLevel
)
from quantum_ibm.circuits import (
    create_bb84_circuit, create_e91_circuit, create_decoy_state_circuit,
    BB84CircuitBuilder, Basis, EavesdropperConfig, ChannelNoiseConfig
)
from quantum_ibm.ibm_executor import IBMQuantumExecutor, run_on_ibm_quantum
from quantum_ibm.visualization import (
    save_all_visualizations, create_performance_dashboard,
    create_interactive_dashboard, plot_relay_comparison,
    plot_scenario_comparison, setup_plot_style
)


# =============================================================================
# COMMAND LINE INTERFACE
# =============================================================================

def create_parser() -> argparse.ArgumentParser:
    """Create argument parser"""
    parser = argparse.ArgumentParser(
        prog='quantum_ibm',
        description='QuantumSim IBM Quantum - BB84 QKD Simulation & Execution',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  # Run physics simulation
  python -m quantum_ibm.main simulate --bits 10000 --elevation 45 --relay

  # Run on IBM Quantum
  python -m quantum_ibm.main ibm --circuit bb84 --qubits 10 --shots 10000

  # Generate visualizations from results
  python -m quantum_ibm.main visualize --input results.json --dashboard

  # Compare scenarios
  python -m quantum_ibm.main compare --scenario clear --scenario fog --scenario rain

  # Full workflow: simulate + IBM + visualize
  python -m quantum_ibm.main workflow --bits 5000 --ibm --shots 5000
        """
    )

    subparsers = parser.add_subparsers(dest='command', help='Available commands')

    # =========================================================================
    # SIMULATE COMMAND
    # =========================================================================
    sim_parser = subparsers.add_parser('simulate', help='Run physics-based QKD simulation')
    sim_parser.add_argument('--bits', type=int, default=10000, help='Number of bits to simulate')
    sim_parser.add_argument('--elevation', type=float, default=45.0, help='Satellite elevation angle (degrees)')
    sim_parser.add_argument('--altitude', type=float, default=500.0, help='Satellite altitude (km)')
    sim_parser.add_argument('--relay', action='store_true', help='Use HAP relay')
    sim_parser.add_argument('--relay-alt', type=float, default=20.0, help='Relay altitude (km)')
    sim_parser.add_argument('--condition', choices=[c.value for c in AtmosphericCondition],
                           default='clear', help='Atmospheric condition')
    sim_parser.add_argument('--visibility', type=float, default=20.0, help='Visibility (km)')
    sim_parser.add_argument('--turbulence', choices=[t.value for t in TurbulenceLevel],
                           default='moderate', help='Turbulence level')
    sim_parser.add_argument('--cn2', type=float, default=1e-14, help='Cn^2 ground value')
    sim_parser.add_argument('--pointing', choices=[p.value for p in PointingLevel],
                           default='low', help='Pointing error level')
    sim_parser.add_argument('--pointing-error', type=float, default=2.5, help='Pointing error (µrad)')
    sim_parser.add_argument('--wavelength', type=float, default=1550.0, help='Wavelength (nm)')
    sim_parser.add_argument('--mu', type=float, default=0.6, help='Mean photon number')
    sim_parser.add_argument('--detector-eff', type=float, default=0.8, help='Detector efficiency')
    sim_parser.add_argument('--dark-count', type=float, default=1e-6, help='Dark count rate')
    sim_parser.add_argument('--ground-station', type=int, default=3,
                           help=f'Ground station index (0-{len(PRESET_GROUND_STATIONS)-1})')
    sim_parser.add_argument('--output', type=str, help='Output JSON file')
    sim_parser.add_argument('--viz', action='store_true', help='Generate visualizations')
    sim_parser.add_argument('--theme', choices=['dark', 'light'], default='dark', help='Visualization theme')

    # =========================================================================
    # IBM QUANTUM COMMAND
    # =========================================================================
    ibm_parser = subparsers.add_parser('ibm', help='Execute on IBM Quantum hardware')
    ibm_parser.add_argument('--circuit', choices=['bb84', 'e91', 'decoy'],
                           default='bb84', help='Circuit type')
    ibm_parser.add_argument('--qubits', type=int, default=10, help='Number of qubits')
    ibm_parser.add_argument('--shots', type=int, default=10000, help='Number of shots')
    ibm_parser.add_argument('--backend', type=str, help='Specific backend name')
    ibm_parser.add_argument('--simulator', action='store_true', help='Force simulator')
    ibm_parser.add_argument('--eve', action='store_true', help='Enable eavesdropper')
    ibm_parser.add_argument('--eve-prob', type=float, default=1.0, help='Eavesdropping probability')
    ibm_parser.add_argument('--noise', action='store_true', help='Add channel noise')
    ibm_parser.add_argument('--depolarizing', type=float, default=0.01, help='Depolarizing probability')
    ibm_parser.add_argument('--token', type=str, help='IBM Quantum API token')
    ibm_parser.add_argument('--instance', type=str, default='ibm-q/open/main', help='IBM Quantum instance')
    ibm_parser.add_argument('--draw', action='store_true', help='Draw circuit diagram')
    ibm_parser.add_argument('--output', type=str, help='Output JSON file')

    # =========================================================================
    # VISUALIZE COMMAND
    # =========================================================================
    viz_parser = subparsers.add_parser('visualize', help='Generate visualizations from results')
    viz_parser.add_argument('--input', type=str, required=True, help='Input JSON results file')
    viz_parser.add_argument('--output-dir', type=str, help='Output directory')
    viz_parser.add_argument('--dashboard', action='store_true', help='Create performance dashboard')
    viz_parser.add_argument('--interactive', action='store_true', help='Create interactive HTML dashboard')
    viz_parser.add_argument('--all', action='store_true', help='Generate all visualizations')
    viz_parser.add_argument('--theme', choices=['dark', 'light'], default='dark', help='Color theme')
    viz_parser.add_argument('--format', choices=['png', 'pdf', 'svg'], default='png', help='Output format')

    # =========================================================================
    # COMPARE COMMAND
    # =========================================================================
    comp_parser = subparsers.add_parser('compare', help='Compare multiple scenarios')
    comp_parser.add_argument('--scenario', action='append', required=True,
                            choices=[c.value for c in AtmosphericCondition],
                            help='Atmospheric conditions to compare')
    comp_parser.add_argument('--bits', type=int, default=5000, help='Bits per scenario')
    comp_parser.add_argument('--elevation', type=float, default=45.0, help='Elevation angle')
    comp_parser.add_argument('--relay', action='store_true', help='Use relay')
    comp_parser.add_argument('--output', type=str, help='Output JSON file')
    comp_parser.add_argument('--viz', action='store_true', help='Generate comparison plots')

    # =========================================================================
    # WORKFLOW COMMAND
    # =========================================================================
    wf_parser = subparsers.add_parser('workflow', help='Run complete workflow: simulate + IBM + visualize')
    wf_parser.add_argument('--bits', type=int, default=5000, help='Number of bits')
    wf_parser.add_argument('--elevation', type=float, default=45.0, help='Elevation angle')
    wf_parser.add_argument('--relay', action='store_true', help='Use relay')
    wf_parser.add_argument('--condition', default='clear', help='Atmospheric condition')
    wf_parser.add_argument('--ibm', action='store_true', help='Run on IBM Quantum')
    wf_parser.add_argument('--ibm-qubits', type=int, default=10, help='Qubits for IBM run')
    wf_parser.add_argument('--shots', type=int, default=5000, help='Shots for IBM run')
    wf_parser.add_argument('--viz', action='store_true', help='Generate visualizations')
    wf_parser.add_argument('--output-dir', type=str, help='Output directory')

    # =========================================================================
    # CIRCUIT COMMAND
    # =========================================================================
    circuit_parser = subparsers.add_parser('circuit', help='Generate and display quantum circuits')
    circuit_parser.add_argument('--type', choices=['bb84', 'e91', 'decoy'], default='bb84')
    circuit_parser.add_argument('--qubits', type=int, default=5)
    circuit_parser.add_argument('--output', type=str, help='Output image file')
    circuit_parser.add_argument('--format', choices=['png', 'pdf', 'svg', 'text', 'latex'], default='png')
    circuit_parser.add_argument('--theme', choices=['dark', 'light'], default='dark')

    return parser


# =============================================================================
# SIMULATION FUNCTIONS
# =============================================================================

def run_simulation(args: argparse.Namespace) -> Dict[str, Any]:
    """Run physics-based QKD simulation"""
    print("🔬 Running Quantum Channel Simulation")
    print("=" * 50)

    # Build parameters from args
    params = {
        'satellite_altitude_km': args.altitude,
        'wavelength_nm': args.wavelength,
        'transmitter_aperture_m': 0.25,
        'beam_divergence_urad': 10.0,
        'mean_photon_number': args.mu,
        'repetition_rate_hz': 10_000_000.0,
        'has_relay': args.relay,
        'relay_altitude_km': args.relay_alt,
        'relay_efficiency': 0.85,
        'relay_aperture_m': 0.35,
        'receiver_aperture_m': 0.60,
        'detector_efficiency': args.detector_eff,
        'dark_count_rate': args.dark_count,
        'background_noise': 1e-6,
        'optical_error_rate': 0.015,
        'fec_efficiency': 1.16,
        'visibility_km': args.visibility,
        'atmospheric_condition': args.condition,
        'turbulence_level': args.turbulence,
        'cn2_ground': args.cn2,
        'pointing_level': args.pointing,
        'pointing_error_urad': args.pointing_error,
        'num_bits': args.bits,
        'monte_carlo_iterations': 1000,
    }

    # Get ground station
    gs = PRESET_GROUND_STATIONS[args.ground_station]
    print(f"📍 Ground Station: {gs.name} ({gs.latitude}°N, {gs.longitude}°E, {gs.altitude_m}m)")

    # Run simulation
    sim = QuantumChannelSimulator(params)
    sim.set_geometry(args.elevation, gs.altitude_m)

    print(f"🛰️  Satellite Altitude: {params['satellite_altitude_km']} km")
    print(f"🔗 Link 1 (Sat→Relay): {sim.link1_distance_km:.1f} km")
    print(f"🔗 Link 2 (Relay→GS): {sim.link2_distance_km:.1f} km")
    print(f"🌤️  Condition: {args.condition} | Visibility: {args.visibility} km")
    print(f"🌊 Turbulence: {args.turbulence} | Cn²: {args.cn2:.1e}")
    print(f"🎯 Pointing: {args.pointing} | Error: {args.pointing_error} µrad")
    print(f"🔐 Relay: {'Yes' if args.relay else 'No'}" + (f" @ {args.relay_alt} km" if args.relay else ""))

    result = sim.simulate_bb84(args.bits)

    # Print key results
    print("\n📊 Simulation Results")
    print("-" * 30)
    print(f"QBER:              {result['qber_percent']:.3f}%")
    print(f"Channel Loss:      {result['channel_loss_db']:.2f} dB")
    print(f"Secret Key Rate:   {result['secret_key_rate']:.0f} bps")
    print(f"Secure Key Length: {result['secure_key_length']} bits")
    print(f"Detection Rate:    {result['detection_rate']*100:.2f}%")
    print(f"SNR:               {result['snr_db']:.1f} dB")
    print(f"Security:          {'✅ SECURE' if result['is_secure'] else '❌ INSECURE'}")

    # Link budget breakdown
    print("\n🔗 Link Budget Breakdown")
    print("-" * 30)
    print(f"  Geometric Loss:    {result.get('geometric_loss_db', 0):.2f} dB")
    print(f"  Atmospheric Loss:  {result.get('atmospheric_loss_db', 0):.2f} dB")
    print(f"  Pointing Loss:     {result.get('pointing_loss_db', 0):.2f} dB")
    print(f"  Relay Loss:        {result.get('relay_loss_db', 0):.2f} dB")
    print(f"  Detector Loss:     {result.get('detector_loss_db', 0):.2f} dB")

    # Relay comparison if available
    if 'relay_comparison' in result and result['relay_comparison']:
        rc = result['relay_comparison']
        print(f"\n📡 Relay Improvement")
        print("-" * 30)
        print(f"  Loss Reduction:    {rc.get('loss_reduction_db', 0):.2f} dB")
        print(f"  QBER Reduction:    {rc.get('qber_reduction_percent', 0):.1f}%")
        print(f"  Key Rate Gain:     {rc.get('key_rate_gain_factor', 0):.2f}x")
        print(f"  Summary:           {rc.get('improvement_summary', 'N/A')}")

    # Save results
    if args.output:
        output_data = {
            'parameters': params,
            'ground_station': {'name': gs.name, 'latitude': gs.latitude,
                             'longitude': gs.longitude, 'altitude_m': gs.altitude_m},
            'elevation_deg': args.elevation,
            'results': result
        }
        with open(args.output, 'w') as f:
            # Convert numpy types to native Python
            def convert(obj):
                if isinstance(obj, np.ndarray):
                    return obj.tolist()
                if isinstance(obj, (np.integer, np.floating)):
                    return float(obj)
                if isinstance(obj, dict):
                    return {k: convert(v) for k, v in obj.items()}
                if isinstance(obj, list):
                    return [convert(v) for v in obj]
                return obj

            json.dump(convert(output_data), f, indent=2)
        print(f"\n💾 Results saved to {args.output}")

    # Generate visualizations
    if args.viz or args.output:
        viz_dir = Path(args.output).parent if args.output else VIZ_CONFIG.charts_dir
        print(f"\n📊 Generating visualizations in {viz_dir}...")
        save_all_visualizations(result, str(viz_dir), args.theme)
        print("✅ Visualizations complete!")

    return result


def run_ibm_quantum(args: argparse.Namespace) -> Dict[str, Any]:
    """Execute circuit on IBM Quantum"""
    print("🖥️  IBM Quantum Execution")
    print("=" * 50)

    # Set token if provided
    if args.token:
        os.environ["IBM_QUANTUM_TOKEN"] = args.token
    IBM_CONFIG.instance = args.instance

    # Create circuit
    print(f"🔧 Building {args.circuit.upper()} circuit with {args.qubits} qubits...")

    if args.circuit == 'bb84':
        import numpy as np
        from quantum_ibm.circuits import Basis

        alice_bits = np.random.randint(0, 2, args.qubits).tolist()
        alice_bases = np.random.choice([Basis.Z, Basis.X], args.qubits).tolist()
        bob_bases = np.random.choice([Basis.Z, Basis.X], args.qubits).tolist()

        eve_config = None
        if args.eve:
            eve_config = EavesdropperConfig(
                enabled=True,
                attack_type="intercept_resend",
                probability=args.eve_prob
            )

        noise_config = None
        if args.noise:
            noise_config = ChannelNoiseConfig(
                depolarizing_prob=args.depolarizing,
                bit_flip_prob=0.005,
                phase_flip_prob=0.005
            )

        circuit = create_bb84_circuit(
            num_qubits=args.qubits,
            alice_bits=alice_bits,
            alice_bases=alice_bases,
            bob_bases=bob_bases,
            eve_config=eve_config,
            noise_config=noise_config
        )

    elif args.circuit == 'e91':
        from quantum_ibm.circuits import Basis
        import numpy as np

        alice_bases = np.random.choice([Basis.Z, Basis.X], args.qubits).tolist()
        bob_bases = np.random.choice([Basis.Z, Basis.X], args.qubits).tolist()

        noise_config = None
        if args.noise:
            noise_config = ChannelNoiseConfig(depolarizing_prob=args.depolarizing)

        circuit = create_e91_circuit(
            num_pairs=args.qubits,
            alice_bases=alice_bases,
            bob_bases=bob_bases,
            noise_config=noise_config
        )

    elif args.circuit == 'decoy':
        noise_config = None
        if args.noise:
            noise_config = ChannelNoiseConfig(depolarizing_prob=args.depolarizing)

        circuit = create_decoy_state_circuit(
            num_qubits=args.qubits,
            noise_config=noise_config
        )

    print(f"✅ Circuit built: {circuit.num_qubits} qubits, {circuit.depth()} depth")

    # Draw circuit if requested
    if args.draw or args.output:
        from quantum_ibm.visualization import draw_circuit
        draw_path = args.output or f"circuit_{args.circuit}_{args.qubits}q.png"
        draw_circuit(circuit, output='mpl', filename=draw_path, theme=args.theme if hasattr(args, 'theme') else 'dark')
        print(f"🎨 Circuit diagram saved to {draw_path}")

    # Execute on IBM Quantum
    if not args.simulator:
        print("\n☁️  Connecting to IBM Quantum...")
        executor = IBMQuantumExecutor()

        if executor.connect():
            print("🎯 Selecting backend...")
            backend = executor.select_backend(min_qubits=args.qubits, prefer_real=not args.simulator)

            if backend:
                print(f"🚀 Executing on {backend.name} ({args.shots} shots)...")
                executor.initialize_session(backend)
                result = executor.execute_circuit(circuit, shots=args.shots)
                executor.close_session()

                print(f"\n📊 Execution Results")
                print("-" * 30)
                print(f"Backend:           {result.backend_name}")
                print(f"Shots:             {result.shots}")
                print(f"Execution Time:    {result.execution_time:.1f}s")
                print(f"Job ID:            {result.job_id}")
                if result.error:
                    print(f"Error:             {result.error}")
                else:
                    print(f"Counts:            {len(result.counts)} outcomes")

                if args.output:
                    result_data = {
                        'circuit_type': args.circuit,
                        'num_qubits': args.qubits,
                        'shots': args.shots,
                        'backend': result.backend_name,
                        'execution_time': result.execution_time,
                        'job_id': result.job_id,
                        'counts': result.counts,
                        'qber': result.qber,
                        'error': result.error
                    }
                    with open(args.output, 'w') as f:
                        json.dump(result_data, f, indent=2)
                    print(f"💾 Results saved to {args.output}")
            else:
                print("❌ No suitable backend found")
        else:
            print("❌ Failed to connect to IBM Quantum")
            print("   Set IBM_QUANTUM_TOKEN environment variable or use --token")
    else:
        print("🔬 Running on local simulator...")
        from qiskit_aer import AerSimulator
        from qiskit import transpile

        simulator = AerSimulator()
        transpiled = transpile(circuit, simulator)
        job = simulator.run(transpiled, shots=args.shots)
        result = job.result()
        counts = result.get_counts()

        print(f"\n📊 Simulation Results")
        print("-" * 30)
        print(f"Shots:      {args.shots}")
        print(f"Outcomes:   {len(counts)}")

        if args.output:
            result_data = {
                'circuit_type': args.circuit,
                'num_qubits': args.qubits,
                'shots': args.shots,
                'backend': 'AerSimulator',
                'counts': counts
            }
            with open(args.output, 'w') as f:
                json.dump(result_data, f, indent=2)
            print(f"💾 Results saved to {args.output}")

    return {}


def run_visualize(args: argparse.Namespace) -> Dict[str, Any]:
    """Generate visualizations from saved results"""
    print("📊 Generating Visualizations")
    print("=" * 50)

    # Load results
    with open(args.input, 'r') as f:
        data = json.load(f)

    # Extract simulation result
    if 'results' in data:
        result = data['results']
    else:
        result = data

    output_dir = Path(args.output_dir) if args.output_dir else VIZ_CONFIG.charts_dir
    output_dir.mkdir(parents=True, exist_ok=True)

    print(f"📁 Output directory: {output_dir}")

    saved = []

    if args.dashboard or args.all:
        print("📈 Creating performance dashboard...")
        for fmt in ['png', 'pdf'] if args.format == 'png' else [args.format]:
            path = output_dir / f"dashboard.{fmt}"
            create_performance_dashboard(result, str(path), args.theme)
            saved.append(str(path))

    if args.interactive or args.all:
        print("🌐 Creating interactive dashboard...")
        path = output_dir / "dashboard_interactive.html"
        create_interactive_dashboard(result, str(path))
        saved.append(str(path))

    if args.all:
        print("📊 Generating all visualizations...")
        saved.extend(save_all_visualizations(result, str(output_dir), args.theme, [args.format]))

    print(f"\n✅ Generated {len(saved)} visualization files")
    for f in saved:
        print(f"   {f}")

    return {'generated_files': saved}


def run_compare(args: argparse.Namespace) -> Dict[str, Any]:
    """Compare multiple atmospheric scenarios"""
    print("⚖️  Scenario Comparison")
    print("=" * 50)

    scenarios = []
    base_params = {
        'satellite_altitude_km': 500.0,
        'wavelength_nm': 1550.0,
        'transmitter_aperture_m': 0.25,
        'beam_divergence_urad': 10.0,
        'mean_photon_number': 0.6,
        'repetition_rate_hz': 10_000_000.0,
        'has_relay': args.relay,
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
        'cn2_ground': 1e-14,
        'pointing_level': 'low',
        'pointing_error_urad': 2.5,
        'num_bits': args.bits,
        'monte_carlo_iterations': 500,
    }

    gs = PRESET_GROUND_STATIONS[3]  # Rayalaseema

    for condition in args.scenario:
        print(f"\n🔬 Simulating {condition}...")
        params = base_params.copy()
        params['atmospheric_condition'] = condition

        # Adjust visibility based on condition
        vis_map = {
            'clear': 20.0, 'haze': 10.0, 'light_fog': 2.0,
            'moderate_fog': 0.5, 'heavy_fog': 0.1,
            'light_rain': 5.0, 'moderate_rain': 2.0, 'heavy_rain': 0.5
        }
        params['visibility_km'] = vis_map.get(condition, 20.0)

        sim = QuantumChannelSimulator(params)
        sim.set_geometry(args.elevation, gs.altitude_m)
        result = sim.simulate_bb84(args.bits)
        result['scenario_name'] = condition.replace('_', ' ').title()
        scenarios.append(result)

        print(f"   QBER: {result['qber_percent']:.2f}% | Loss: {result['channel_loss_db']:.1f} dB | "
              f"SKR: {result['secret_key_rate']:.0f} bps | {'✅' if result['is_secure'] else '❌'}")

    # Comparison visualization
    if args.viz:
        from quantum_ibm.visualization import plot_scenario_comparison
        out_path = Path(args.output).parent if args.output else VIZ_CONFIG.charts_dir
        plot_scenario_comparison(scenarios, str(out_path / "scenario_comparison.png"), 'dark')
        print(f"\n📊 Comparison plot saved to {out_path / 'scenario_comparison.png'}")

    # Save results
    if args.output:
        output_data = {
            'base_parameters': base_params,
            'elevation_deg': args.elevation,
            'ground_station': gs.name,
            'scenarios': scenarios
        }
        with open(args.output, 'w') as f:
            def convert(obj):
                if isinstance(obj, np.ndarray):
                    return obj.tolist()
                if isinstance(obj, (np.integer, np.floating)):
                    return float(obj)
                if isinstance(obj, dict):
                    return {k: convert(v) for k, v in obj.items()}
                if isinstance(obj, list):
                    return [convert(v) for v in obj]
                return obj
            json.dump(convert(output_data), f, indent=2)
        print(f"💾 Comparison results saved to {args.output}")

    return {'scenarios': scenarios}


def run_workflow(args: argparse.Namespace) -> Dict[str, Any]:
    """Run complete workflow: simulate + IBM + visualize"""
    print("🚀 Complete Quantum QKD Workflow")
    print("=" * 50)

    # Step 1: Physics Simulation
    print("\n📋 Step 1: Physics Simulation")
    sim_args = argparse.Namespace(
        bits=args.bits,
        elevation=args.elevation,
        altitude=500.0,
        relay=args.relay,
        relay_alt=20.0,
        condition=args.condition,
        visibility=20.0,
        turbulence='moderate',
        cn2=1e-14,
        pointing='low',
        pointing_error=2.5,
        wavelength=1550.0,
        mu=0.6,
        detector_eff=0.8,
        dark_count=1e-6,
        ground_station=3,
        output=None,
        viz=args.viz,
        theme='dark'
    )
    sim_result = run_simulation(sim_args)

    # Save simulation results
    output_dir = Path(args.output_dir) if args.output_dir else VIZ_CONFIG.output_dir
    output_dir.mkdir(parents=True, exist_ok=True)
    sim_output = output_dir / "simulation_results.json"

    sim_args.output = str(sim_output)
    run_simulation(sim_args)

    # Step 2: IBM Quantum Execution
    ibm_result = None
    if args.ibm:
        print("\n📋 Step 2: IBM Quantum Execution")
        ibm_args = argparse.Namespace(
            circuit='bb84',
            qubits=args.ibm_qubits,
            shots=args.shots,
            backend=None,
            simulator=False,
            eve=False,
            eve_prob=1.0,
            noise=True,
            depolarizing=0.01,
            token=None,
            instance='ibm-q/open/main',
            draw=True,
            output=str(output_dir / "ibm_results.json"),
            theme='dark'
        )
        ibm_result = run_ibm_quantum(ibm_args)

    # Step 3: Visualizations
    if args.viz:
        print("\n📋 Step 3: Visualizations")
        viz_args = argparse.Namespace(
            input=str(sim_output),
            output_dir=str(output_dir),
            dashboard=True,
            interactive=True,
            all=True,
            theme='dark',
            format='png'
        )
        run_visualize(viz_args)

    print(f"\n✅ Workflow complete! Results in {output_dir}")
    return {
        'simulation': sim_result,
        'ibm': ibm_result,
        'output_dir': str(output_dir)
    }


def run_circuit(args: argparse.Namespace) -> Dict[str, Any]:
    """Generate and display quantum circuit"""
    from quantum_ibm.circuits import Basis, create_bb84_circuit, create_e91_circuit, create_decoy_state_circuit
    from quantum_ibm.visualization import draw_circuit
    import numpy as np

    print(f"🔧 Generating {args.type.upper()} circuit ({args.qubits} qubits)")

    if args.type == 'bb84':
        alice_bits = np.random.randint(0, 2, args.qubits).tolist()
        alice_bases = np.random.choice([Basis.Z, Basis.X], args.qubits).tolist()
        bob_bases = np.random.choice([Basis.Z, Basis.X], args.qubits).tolist()
        circuit = create_bb84_circuit(args.qubits, alice_bits, alice_bases, bob_bases)

    elif args.type == 'e91':
        alice_bases = np.random.choice([Basis.Z, Basis.X], args.qubits).tolist()
        bob_bases = np.random.choice([Basis.Z, Basis.X], args.qubits).tolist()
        circuit = create_e91_circuit(args.qubits, alice_bases, bob_bases)

    elif args.type == 'decoy':
        circuit = create_decoy_state_circuit(args.qubits)

    print(f"✅ Circuit: {circuit.num_qubits} qubits, {circuit.depth()} depth, {circuit.size()} gates")

    # Draw
    output = args.output or f"circuit_{args.type}_{args.qubits}q.{args.format}"
    fig = draw_circuit(circuit, output=args.format if args.format != 'text' else 'mpl',
                      filename=output if args.format != 'text' else None,
                      theme=args.theme)

    if args.format == 'text':
        from qiskit.visualization import circuit_drawer
        text = circuit_drawer(circuit, output='text')
        print("\n" + text)

    if args.output:
        print(f"💾 Circuit saved to {output}")

    return {'circuit': circuit}


# =============================================================================
# MAIN ENTRY POINT
# =============================================================================

def main():
    """Main entry point"""
    parser = create_parser()
    args = parser.parse_args()

    if not args.command:
        parser.print_help()
        return 1

    # Set up visualization style
    setup_plot_style(getattr(args, 'theme', 'dark'))

    try:
        if args.command == 'simulate':
            run_simulation(args)
        elif args.command == 'ibm':
            run_ibm_quantum(args)
        elif args.command == 'visualize':
            run_visualize(args)
        elif args.command == 'compare':
            run_compare(args)
        elif args.command == 'workflow':
            run_workflow(args)
        elif args.command == 'circuit':
            run_circuit(args)
        else:
            parser.print_help()
            return 1

    except KeyboardInterrupt:
        print("\n\n⚠️  Interrupted by user")
        return 130
    except Exception as e:
        print(f"\n❌ Error: {e}")
        import traceback
        traceback.print_exc()
        return 1

    return 0


if __name__ == '__main__':
    sys.exit(main())