"""
Visualization Module for Quantum QKD Simulation
================================================
Provides comprehensive visualization capabilities:
- Quantum circuit diagrams (matplotlib, latex, text)
- Bloch sphere visualizations
- Link budget charts
- QBER vs parameter sweeps
- Monte Carlo distributions
- Secret key rate plots
- Performance dashboards
- Interactive HTML dashboards (Plotly)
"""

import numpy as np
import matplotlib
matplotlib.use('Agg')  # Non-interactive backend
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
from matplotlib.gridspec import GridSpec
import matplotlib.colors as mcolors
from typing import Dict, List, Optional, Any, Tuple, Union
from dataclasses import dataclass
from pathlib import Path
import warnings
warnings.filterwarnings('ignore')

# Optional imports
try:
    import plotly.graph_objects as go
    import plotly.express as px
    from plotly.subplots import make_subplots
    PLOTLY_AVAILABLE = True
except ImportError:
    PLOTLY_AVAILABLE = False

try:
    from qiskit.visualization import circuit_drawer, plot_bloch_vector, plot_state_city
    from qiskit.visualization.bloch import Arrow3D
    from qiskit.quantum_info import Statevector
    QISKIT_VIZ_AVAILABLE = True
except ImportError:
    QISKIT_VIZ_AVAILABLE = False

# Local imports
from .config import VIZ_CONFIG, CHANNEL_PARAMS
from .simulation import QuantumChannelSimulator, AtmosphericCondition, TurbulenceLevel, PointingLevel


# =============================================================================
# COLOR SCHEMES & STYLING
# =============================================================================

QUANTUM_DARK = {
    'bg': '#0f172a',           # slate-900
    'surface': '#1e293b',      # slate-800
    'primary': '#0891b2',      # cyan-600
    'secondary': '#0e7490',    # cyan-700
    'accent': '#22d3ee',       # cyan-400
    'text': '#f1f5f9',         # slate-100
    'text_muted': '#94a3b8',   # slate-400
    'alice': '#3b82f6',        # blue-500
    'bob': '#22c55e',          # green-500
    'eve': '#ef4444',          # red-500
    'satellite': '#8b5cf6',    # violet-500
    'relay': '#f97316',        # orange-500
    'success': '#22c55e',      # green-500
    'warning': '#f59e0b',      # amber-500
    'error': '#ef4444',        # red-500
    'grid': '#334155',         # slate-700
}

QUANTUM_LIGHT = {
    'bg': '#f8fafc',           # slate-50
    'surface': '#ffffff',      # white
    'primary': '#0891b2',      # cyan-600
    'secondary': '#0e7490',    # cyan-700
    'accent': '#06b6d4',       # cyan-500
    'text': '#0f172a',         # slate-900
    'text_muted': '#64748b',   # slate-500
    'alice': '#3b82f6',        # blue-500
    'bob': '#22c55e',          # green-500
    'eve': '#ef4444',          # red-500
    'satellite': '#8b5cf6',    # violet-500
    'relay': '#f97316',        # orange-500
    'success': '#22c55e',      # green-500
    'warning': '#f59e0b',      # amber-500
    'error': '#ef4444',        # red-500
    'grid': '#e2e8f0',         # slate-200
}


def get_colors(theme: str = 'dark') -> Dict:
    """Get color scheme for theme"""
    return QUANTUM_DARK if theme == 'dark' else QUANTUM_LIGHT


def setup_plot_style(theme: str = 'dark'):
    """Configure matplotlib style"""
    colors = get_colors(theme)

    plt.style.use('dark_background' if theme == 'dark' else 'default')

    plt.rcParams.update({
        'figure.facecolor': colors['bg'],
        'axes.facecolor': colors['surface'],
        'axes.edgecolor': colors['grid'],
        'axes.labelcolor': colors['text'],
        'axes.titlecolor': colors['text'],
        'xtick.color': colors['text_muted'],
        'ytick.color': colors['text_muted'],
        'text.color': colors['text'],
        'grid.color': colors['grid'],
        'grid.alpha': 0.3,
        'font.family': 'DejaVu Sans',
        'font.size': 11,
        'axes.titlesize': 14,
        'axes.labelsize': 12,
        'legend.fontsize': 10,
        'figure.titlesize': 16,
    })


# =============================================================================
# CIRCUIT VISUALIZATION
# =============================================================================

def draw_circuit(circuit, output: str = 'mpl',
                 filename: str = None,
                 theme: str = 'dark',
                 **kwargs) -> Any:
    """
    Draw quantum circuit diagram.

    Args:
        circuit: Qiskit QuantumCircuit
        output: 'mpl', 'text', 'latex', 'latex_source'
        filename: Save to file if provided
        theme: 'dark' or 'light'
        **kwargs: Additional arguments for circuit_drawer

    Returns:
        Matplotlib figure or text/latex string
    """
    if not QISKIT_VIZ_AVAILABLE:
        raise ImportError("Qiskit visualization not available")

    colors = get_colors(theme)

    style = {
        'backgroundcolor': colors['bg'],
        'linecolor': colors['primary'],
        'gatefacecolor': colors['satellite'],
        'gateedgecolor': colors['primary'],
        'measurefacecolor': colors['relay'],
        'measureedgecolor': colors['primary'],
        'wirecolor': colors['grid'],
        'textcolor': colors['text'],
        'creglinecolor': colors['bob'],
        'creglinestyle': 'solid',
        'subgatefacecolor': colors['alice'],
        'subgateedgecolor': colors['primary'],
    }

    # Update with user kwargs
    style.update(kwargs.pop('style', {}))

    fig = circuit_drawer(circuit, output=output, filename=filename,
                         style=style, **kwargs)

    if output == 'mpl' and filename:
        fig.savefig(filename, dpi=VIZ_CONFIG.dpi, facecolor=colors['bg'],
                    bbox_inches='tight', edgecolor='none')
        plt.close(fig)

    return fig


def draw_circuit_comparison(circuits: Dict[str, Any],
                             filename: str = None,
                             theme: str = 'dark') -> plt.Figure:
    """
    Draw multiple circuits side by side for comparison.

    Args:
        circuits: Dict of {name: circuit}
        filename: Save path
        theme: Color theme

    Returns:
        Matplotlib figure
    """
    colors = get_colors(theme)
    n = len(circuits)

    fig, axes = plt.subplots(1, n, figsize=(6*n, 8), facecolor=colors['bg'])
    if n == 1:
        axes = [axes]

    for ax, (name, circuit) in zip(axes, circuits.items()):
        # Draw circuit on this axis
        circuit_drawer(circuit, output='mpl', ax=ax,
                       style={
                           'backgroundcolor': colors['bg'],
                           'linecolor': colors['primary'],
                           'gatefacecolor': colors['satellite'],
                           'measurefacecolor': colors['relay'],
                           'wirecolor': colors['grid'],
                           'textcolor': colors['text'],
                       })
        ax.set_title(name, color=colors['text'], fontsize=12, pad=10)

    plt.tight_layout()

    if filename:
        fig.savefig(filename, dpi=VIZ_CONFIG.dpi, facecolor=colors['bg'],
                    bbox_inches='tight', edgecolor='none')

    return fig


# =============================================================================
# BLOCH SPHERE VISUALIZATION
# =============================================================================

def plot_bloch_sphere(statevector, title: str = "Qubit State",
                       filename: str = None,
                       theme: str = 'dark') -> plt.Figure:
    """
    Plot Bloch sphere representation of qubit state.

    Args:
        statevector: Qiskit Statevector or numpy array
        title: Plot title
        filename: Save path
        theme: Color theme

    Returns:
        Matplotlib figure
    """
    if not QISKIT_VIZ_AVAILABLE:
        raise ImportError("Qiskit visualization not available")

    colors = get_colors(theme)

    fig = plot_bloch_vector(
        Statevector(statevector).data if hasattr(statevector, 'data') else statevector,
        title=title,
        ax=None
    )

    # Customize colors
    fig.patch.set_facecolor(colors['bg'])
    for ax in fig.axes:
        ax.set_facecolor(colors['bg'])

    if filename:
        fig.savefig(filename, dpi=VIZ_CONFIG.dpi, facecolor=colors['bg'],
                    bbox_inches='tight', edgecolor='none')

    return fig


def plot_bloch_evolution(states: List, labels: List[str] = None,
                          filename: str = None,
                          theme: str = 'dark') -> plt.Figure:
    """
    Plot multiple Bloch spheres showing state evolution.

    Args:
        states: List of statevectors
        labels: Labels for each state
        filename: Save path
        theme: Color theme
    """
    colors = get_colors(theme)
    n = len(states)

    fig = plt.figure(figsize=(4*n, 4), facecolor=colors['bg'])

    for i, state in enumerate(states):
        ax = fig.add_subplot(1, n, i+1, projection='3d')
        plot_bloch_vector(state, ax=ax)
        if labels:
            ax.set_title(labels[i], color=colors['text'])

    plt.tight_layout()

    if filename:
        fig.savefig(filename, dpi=VIZ_CONFIG.dpi, facecolor=colors['bg'],
                    bbox_inches='tight', edgecolor='none')

    return fig


# =============================================================================
# LINK BUDGET & CHANNEL VISUALIZATION
# =============================================================================

def plot_link_budget(link_budget: Dict[str, float],
                      filename: str = None,
                      theme: str = 'dark') -> plt.Figure:
    """
    Plot link budget breakdown as waterfall chart.

    Args:
        link_budget: Dict with loss components in dB
        filename: Save path
        theme: Color theme
    """
    colors = get_colors(theme)
    setup_plot_style(theme)

    # Components for waterfall
    components = [
        ('Transmitter', 0),
        ('Geometric Loss', link_budget.get('geometric_loss_db', 0)),
        ('Atmospheric Loss', link_budget.get('atmospheric_loss_db', 0)),
        ('Pointing Loss', link_budget.get('pointing_loss_db', 0)),
        ('Turbulence Loss', link_budget.get('turbulence_loss_db', 0)),
        ('Relay Loss', link_budget.get('relay_loss_db', 0)),
        ('Detector Loss', link_budget.get('detector_loss_db', 0)),
    ]

    fig, ax = plt.subplots(figsize=(10, 6), facecolor=colors['bg'])
    ax.set_facecolor(colors['surface'])

    cumulative = 0
    bars = []
    labels = []

    for i, (name, loss) in enumerate(components):
        if i == 0:
            # Starting point
            bars.append(0)
            labels.append(name)
        else:
            bars.append(loss)
            labels.append(name)

    # Waterfall bars
    x_pos = np.arange(len(labels))
    bottom = np.zeros(len(labels))
    bottom[0] = 0

    for i in range(1, len(bars)):
        bottom[i] = bottom[i-1] + bars[i-1]

    bar_colors = [colors['alice']] + [colors['error']]*5 + [colors['warning']]

    ax.bar(x_pos, bars, bottom=bottom, color=bar_colors, edgecolor=colors['primary'], linewidth=1.5)
    ax.axhline(y=0, color=colors['grid'], linewidth=0.5)

    # Add value labels
    for i, (bar, bot) in enumerate(zip(bars, bottom)):
        if i > 0:
            ax.text(i, bot + bar/2, f'{bar:.1f} dB',
                   ha='center', va='center', color=colors['text'], fontweight='bold')

    # Total loss line
    total_loss = link_budget.get('total_loss_db', sum(bars[1:]))
    ax.axhline(y=total_loss, color=colors['success'], linestyle='--',
               linewidth=2, label=f'Total: {total_loss:.1f} dB')

    ax.set_xticks(x_pos)
    ax.set_xticklabels(labels, rotation=15, ha='right')
    ax.set_ylabel('Loss (dB)', color=colors['text'])
    ax.set_title('Link Budget Breakdown', color=colors['text'], fontweight='bold', pad=20)
    ax.legend(facecolor=colors['surface'], edgecolor=colors['grid'])
    ax.grid(True, axis='y', alpha=0.3)

    plt.tight_layout()

    if filename:
        fig.savefig(filename, dpi=VIZ_CONFIG.dpi, facecolor=colors['bg'],
                    bbox_inches='tight', edgecolor='none')

    return fig


def plot_qber_vs_distance(results: List[Dict],
                           filename: str = None,
                           theme: str = 'dark') -> plt.Figure:
    """
    Plot QBER vs distance curve.

    Args:
        results: List of dicts with 'distance_km', 'qber_percent', 'channel_loss_db'
        filename: Save path
        theme: Color theme
    """
    colors = get_colors(theme)
    setup_plot_style(theme)

    distances = [r['distance_km'] for r in results]
    qber = [r['qber_percent'] for r in results]
    loss = [r.get('channel_loss_db', 0) for r in results]

    fig, ax1 = plt.subplots(figsize=(10, 6), facecolor=colors['bg'])
    ax1.set_facecolor(colors['surface'])

    # QBER on left axis
    color_qber = colors['alice']
    ax1.set_xlabel('Distance (km)', color=colors['text'])
    ax1.set_ylabel('QBER (%)', color=color_qber)
    ax1.plot(distances, qber, 'o-', color=color_qber, linewidth=2, markersize=6, label='QBER')
    ax1.tick_params(axis='y', labelcolor=color_qber)
    ax1.axhline(y=11, color=colors['error'], linestyle='--',
               label='Security Threshold (11%)', alpha=0.7)

    # Channel loss on right axis
    ax2 = ax1.twinx()
    color_loss = colors['relay']
    ax2.set_ylabel('Channel Loss (dB)', color=color_loss)
    ax2.plot(distances, loss, 's-', color=color_loss, linewidth=2, markersize=6, label='Channel Loss')
    ax2.tick_params(axis='y', labelcolor=color_loss)

    # Combined legend
    lines1, labels1 = ax1.get_legend_handles_labels()
    lines2, labels2 = ax2.get_legend_handles_labels()
    ax1.legend(lines1 + lines2, labels1 + labels2,
              loc='upper left', facecolor=colors['surface'], edgecolor=colors['grid'])

    ax1.set_title('QBER vs Distance', color=colors['text'], fontweight='bold', pad=20)
    ax1.grid(True, alpha=0.3)

    plt.tight_layout()

    if filename:
        fig.savefig(filename, dpi=VIZ_CONFIG.dpi, facecolor=colors['bg'],
                    bbox_inches='tight', edgecolor='none')

    return fig


def plot_qber_vs_turbulence(curve: List[Dict],
                             filename: str = None,
                             theme: str = 'dark') -> plt.Figure:
    """Plot QBER vs turbulence (Cn^2)"""
    colors = get_colors(theme)
    setup_plot_style(theme)

    cn2 = [c['cn2'] for c in curve]
    qber = [c['qber_percent'] for c in curve]
    rytov = [c['rytov_variance'] for c in curve]
    scint = [c['scintillation_index'] for c in curve]

    fig, axes = plt.subplots(1, 3, figsize=(15, 5), facecolor=colors['bg'])

    for ax in axes:
        ax.set_facecolor(colors['surface'])

    # QBER vs Cn^2
    axes[0].loglog(cn2, qber, 'o-', color=colors['alice'], linewidth=2)
    axes[0].set_xlabel('Cn² (m⁻²ᐟ³)', color=colors['text'])
    axes[0].set_ylabel('QBER (%)', color=colors['text'])
    axes[0].set_title('QBER vs Turbulence Strength', color=colors['text'])
    axes[0].grid(True, alpha=0.3)

    # Rytov variance
    axes[1].loglog(cn2, rytov, 's-', color=colors['satellite'], linewidth=2)
    axes[1].set_xlabel('Cn² (m⁻²ᐟ³)', color=colors['text'])
    axes[1].set_ylabel('Rytov Variance', color=colors['text'])
    axes[1].set_title('Rytov Variance', color=colors['text'])
    axes[1].grid(True, alpha=0.3)

    # Scintillation index
    axes[2].loglog(cn2, scint, '^-', color=colors['relay'], linewidth=2)
    axes[2].set_xlabel('Cn² (m⁻²ᐟ³)', color=colors['text'])
    axes[2].set_ylabel('Scintillation Index', color=colors['text'])
    axes[2].set_title('Scintillation Index', color=colors['text'])
    axes[2].grid(True, alpha=0.3)

    plt.tight_layout()

    if filename:
        fig.savefig(filename, dpi=VIZ_CONFIG.dpi, facecolor=colors['bg'],
                    bbox_inches='tight', edgecolor='none')

    return fig


def plot_qber_vs_pointing(curve: List[Dict],
                           filename: str = None,
                           theme: str = 'dark') -> plt.Figure:
    """Plot QBER vs pointing error"""
    colors = get_colors(theme)
    setup_plot_style(theme)

    pointing = [c['pointing_jitter_urad'] for c in curve]
    qber = [c['qber_percent'] for c in curve]
    pointing_loss = [c['pointing_loss_db'] for c in curve]

    fig, ax1 = plt.subplots(figsize=(10, 6), facecolor=colors['bg'])
    ax1.set_facecolor(colors['surface'])

    color_qber = colors['alice']
    ax1.set_xlabel('Pointing Jitter (µrad)', color=colors['text'])
    ax1.set_ylabel('QBER (%)', color=color_qber)
    ax1.plot(pointing, qber, 'o-', color=color_qber, linewidth=2, label='QBER')
    ax1.tick_params(axis='y', labelcolor=color_qber)
    ax1.axhline(y=11, color=colors['error'], linestyle='--', alpha=0.7, label='Threshold')

    ax2 = ax1.twinx()
    color_loss = colors['relay']
    ax2.set_ylabel('Pointing Loss (dB)', color=color_loss)
    ax2.plot(pointing, pointing_loss, 's-', color=color_loss, linewidth=2, label='Pointing Loss')
    ax2.tick_params(axis='y', labelcolor=color_loss)

    lines1, labels1 = ax1.get_legend_handles_labels()
    lines2, labels2 = ax2.get_legend_handles_labels()
    ax1.legend(lines1 + lines2, labels1 + labels2,
              loc='upper left', facecolor=colors['surface'], edgecolor=colors['grid'])

    ax1.set_title('QBER vs Pointing Error', color=colors['text'], fontweight='bold', pad=20)
    ax1.grid(True, alpha=0.3)

    plt.tight_layout()

    if filename:
        fig.savefig(filename, dpi=VIZ_CONFIG.dpi, facecolor=colors['bg'],
                    bbox_inches='tight', edgecolor='none')

    return fig


def plot_key_rate_vs_conditions(curve: List[Dict],
                                 filename: str = None,
                                 theme: str = 'dark') -> plt.Figure:
    """Plot secret key rate vs atmospheric conditions"""
    colors = get_colors(theme)
    setup_plot_style(theme)

    conditions = [c['condition'] for c in curve]
    skr = [c['secret_key_rate_kbps'] for c in curve]
    qber = [c['qber_percent'] for c in curve]
    secure = [c['is_secure'] for c in curve]

    fig, ax = plt.subplots(figsize=(12, 6), facecolor=colors['bg'])
    ax.set_facecolor(colors['surface'])

    x_pos = np.arange(len(conditions))
    bar_colors = [colors['success'] if s else colors['error'] for s in secure]

    bars = ax.bar(x_pos, skr, color=bar_colors, edgecolor=colors['primary'],
                 linewidth=1.5, alpha=0.8)

    # Add QBER as line on secondary axis
    ax2 = ax.twinx()
    ax2.plot(x_pos, qber, 'o-', color=colors['alice'], linewidth=2, markersize=8, label='QBER')
    ax2.set_ylabel('QBER (%)', color=colors['alice'])
    ax2.tick_params(axis='y', labelcolor=colors['alice'])
    ax2.axhline(y=11, color=colors['error'], linestyle='--', alpha=0.5)

    ax.set_xticks(x_pos)
    ax.set_xticklabels(conditions, rotation=30, ha='right')
    ax.set_ylabel('Secret Key Rate (kbps)', color=colors['text'])
    ax.set_title('Secret Key Rate vs Atmospheric Conditions', color=colors['text'], fontweight='bold', pad=20)

    # Legend
    secure_patch = mpatches.Patch(color=colors['success'], label='Secure')
    insecure_patch = mpatches.Patch(color=colors['error'], label='Insecure')
    ax.legend(handles=[secure_patch, insecure_patch],
             facecolor=colors['surface'], edgecolor=colors['grid'])

    ax.grid(True, axis='y', alpha=0.3)

    plt.tight_layout()

    if filename:
        fig.savefig(filename, dpi=VIZ_CONFIG.dpi, facecolor=colors['bg'],
                    bbox_inches='tight', edgecolor='none')

    return fig


# =============================================================================
# MONTE CARLO & STATISTICAL VISUALIZATION
# =============================================================================

def plot_monte_carlo_distribution(mc_stats: Dict,
                                   filename: str = None,
                                   theme: str = 'dark') -> plt.Figure:
    """
    Plot Monte Carlo simulation results distribution.

    Args:
        mc_stats: Dict with histogram_qber and statistics
        filename: Save path
        theme: Color theme
    """
    colors = get_colors(theme)
    setup_plot_style(theme)

    hist_data = mc_stats.get('histogram_qber', [])
    if not hist_data:
        return None

    bins = [h['bin_center_percent'] for h in hist_data]
    freqs = [h['relative_frequency'] for h in hist_data]
    counts = [h['count'] for h in hist_data]

    fig, axes = plt.subplots(2, 2, figsize=(12, 10), facecolor=colors['bg'])

    for ax in axes.flat:
        ax.set_facecolor(colors['surface'])

    # 1. QBER Histogram
    ax = axes[0, 0]
    ax.bar(bins, freqs, width=np.diff(bins).mean() if len(bins) > 1 else 0.5,
           color=colors['alice'], edgecolor=colors['primary'], alpha=0.8)
    ax.axvline(mc_stats['mean_qber']*100, color=colors['success'], linestyle='--',
               linewidth=2, label=f"Mean: {mc_stats['mean_qber']*100:.2f}%")
    ax.axvline(mc_stats['ci_95_lower']*100, color=colors['warning'], linestyle=':',
               linewidth=1.5, label=f"95% CI: [{mc_stats['ci_95_lower']*100:.2f}%, {mc_stats['ci_95_upper']*100:.2f}%]")
    ax.axvline(mc_stats['ci_95_upper']*100, color=colors['warning'], linestyle=':', linewidth=1.5)
    ax.axvline(11, color=colors['error'], linestyle='-', linewidth=2, label='Security Threshold')
    ax.set_xlabel('QBER (%)', color=colors['text'])
    ax.set_ylabel('Frequency', color=colors['text'])
    ax.set_title('Monte Carlo QBER Distribution', color=colors['text'], fontweight='bold')
    ax.legend(facecolor=colors['surface'], edgecolor=colors['grid'])
    ax.grid(True, alpha=0.3)

    # 2. Secret Key Rate Distribution
    ax = axes[0, 1]
    # Simulated SKR histogram (would need actual data)
    ax.text(0.5, 0.5, 'SKR Distribution\n(requires raw samples)',
           ha='center', va='center', transform=ax.transAxes, color=colors['text_muted'])
    ax.set_title('Secret Key Rate Distribution', color=colors['text'], fontweight='bold')

    # 3. Channel Loss Distribution
    ax = axes[1, 0]
    ax.text(0.5, 0.5, 'Channel Loss Distribution\n(requires raw samples)',
           ha='center', va='center', transform=ax.transAxes, color=colors['text_muted'])
    ax.set_title('Channel Loss Distribution', color=colors['text'], fontweight='bold')

    # 4. Summary Statistics
    ax = axes[1, 1]
    ax.axis('off')

    stats_text = f"""
    Monte Carlo Statistics ({mc_stats['iterations']} iterations)

    QBER:
      Mean: {mc_stats['mean_qber']*100:.3f}%
      Std:  {mc_stats['std_qber']*100:.3f}%
      Min:  {mc_stats['min_qber']*100:.3f}%
      Max:  {mc_stats['max_qber']*100:.3f}%
      95% CI: [{mc_stats['ci_95_lower']*100:.3f}%, {mc_stats['ci_95_upper']*100:.3f}%]

    Secret Key Rate:
      Mean: {mc_stats['mean_secret_key_rate']:.0f} bps
      Std:  {mc_stats['std_secret_key_rate']:.0f} bps

    Channel Loss:
      Mean: {mc_stats['mean_channel_loss_db']:.2f} dB
      Std:  {mc_stats['std_channel_loss_db']:.2f} dB
    """

    ax.text(0.05, 0.95, stats_text, transform=ax.transAxes,
           fontsize=11, verticalalignment='top', fontfamily='monospace',
           color=colors['text'],
           bbox=dict(boxstyle='round', facecolor=colors['surface'], edgecolor=colors['grid']))

    plt.tight_layout()

    if filename:
        fig.savefig(filename, dpi=VIZ_CONFIG.dpi, facecolor=colors['bg'],
                    bbox_inches='tight', edgecolor='none')

    return fig


# =============================================================================
# PERFORMANCE DASHBOARD
# =============================================================================

def create_performance_dashboard(simulation_result: Dict,
                                  filename: str = None,
                                  theme: str = 'dark') -> plt.Figure:
    """
    Create comprehensive performance dashboard.

    Args:
        simulation_result: Full simulation result dict
        filename: Save path
        theme: Color theme
    """
    colors = get_colors(theme)
    setup_plot_style(theme)

    fig = plt.figure(figsize=(16, 12), facecolor=colors['bg'])
    gs = GridSpec(3, 4, figure=fig, hspace=0.3, wspace=0.3)

    # 1. Key Metrics (top row, spanning)
    ax_kpi = fig.add_subplot(gs[0, :])
    ax_kpi.axis('off')

    kpis = [
        ('QBER', f"{simulation_result['qber_percent']:.2f}%",
         colors['success'] if simulation_result['qber'] < 0.11 else colors['error']),
        ('Channel Loss', f"{simulation_result['channel_loss_db']:.1f} dB", colors['primary']),
        ('Secret Key Rate', f"{simulation_result['secret_key_rate']:.0f} bps", colors['bob']),
        ('Secure Key Length', f"{simulation_result['secure_key_length']} bits", colors['satellite']),
        ('Detection Rate', f"{simulation_result['detection_rate']*100:.2f}%", colors['relay']),
        ('SNR', f"{simulation_result['snr_db']:.1f} dB", colors['alice']),
    ]

    for i, (label, value, color) in enumerate(kpis):
        x = 0.05 + i * 0.155
        # Background box
        rect = mpatches.FancyBboxPatch((x, 0.2), 0.14, 0.6,
                                       boxstyle="round,pad=0.01",
                                       facecolor=colors['surface'],
                                       edgecolor=color, linewidth=2,
                                       transform=ax_kpi.transAxes)
        ax_kpi.add_patch(rect)
        ax_kpi.text(x + 0.07, 0.65, label, ha='center', va='center',
                   fontsize=10, color=colors['text_muted'], transform=ax_kpi.transAxes)
        ax_kpi.text(x + 0.07, 0.35, value, ha='center', va='center',
                   fontsize=16, fontweight='bold', color=color, transform=ax_kpi.transAxes)

    # Security status
    status = simulation_result['security_status_message']
    status_color = colors['success'] if simulation_result['is_secure'] else colors['error']
    ax_kpi.text(0.95, 0.5, status, ha='right', va='center',
               fontsize=14, fontweight='bold', color=status_color, transform=ax_kpi.transAxes)

    # 2. Link Budget Breakdown
    ax_lb = fig.add_subplot(gs[1, :2])
    ax_lb.set_facecolor(colors['surface'])

    link_components = [
        ('Geometric', simulation_result.get('geometric_loss_db', 0)),
        ('Atmospheric', simulation_result.get('atmospheric_loss_db', 0)),
        ('Pointing', simulation_result.get('pointing_loss_db', 0)),
        ('Relay', simulation_result.get('relay_loss_db', 0)),
        ('Detector', simulation_result.get('detector_loss_db', 0)),
    ]

    names = [c[0] for c in link_components]
    values = [c[1] for c in link_components]
    bar_colors = [colors['alice'], colors['satellite'], colors['relay'], colors['bob'], colors['warning']]

    x_pos = np.arange(len(names))
    ax_lb.bar(x_pos, values, color=bar_colors, edgecolor=colors['primary'])
    ax_lb.set_xticks(x_pos)
    ax_lb.set_xticklabels(names, rotation=15)
    ax_lb.set_ylabel('Loss (dB)', color=colors['text'])
    ax_lb.set_title('Link Budget Breakdown', color=colors['text'], fontweight='bold')
    ax_lb.grid(True, axis='y', alpha=0.3)

    # 3. QBER vs Distance Curve
    ax_qd = fig.add_subplot(gs[1, 2:])
    ax_qd.set_facecolor(colors['surface'])

    curve = simulation_result.get('loss_vs_distance_curve', [])
    if curve:
        dists = [c['distance_km'] for c in curve]
        losses = [c['channel_loss_db'] for c in curve]
        ax_qd.plot(dists, losses, 'o-', color=colors['primary'], linewidth=2)
        ax_qd.set_xlabel('Distance (km)', color=colors['text'])
        ax_qd.set_ylabel('Channel Loss (dB)', color=colors['text'])
        ax_qd.set_title('Loss vs Distance', color=colors['text'], fontweight='bold')
        ax_qd.grid(True, alpha=0.3)

    # 4. Turbulence Analysis
    ax_turb = fig.add_subplot(gs[2, :2])
    ax_turb.set_facecolor(colors['surface'])

    turb_curve = simulation_result.get('qber_vs_turbulence_curve', [])
    if turb_curve:
        cn2 = [c['cn2'] for c in turb_curve]
        qber_t = [c['qber_percent'] for c in turb_curve]
        ax_turb.loglog(cn2, qber_t, 'o-', color=colors['satellite'], linewidth=2)
        ax_turb.axhline(y=11, color=colors['error'], linestyle='--', alpha=0.7)
        ax_turb.set_xlabel('Cn² (m⁻²ᐟ³)', color=colors['text'])
        ax_turb.set_ylabel('QBER (%)', color=colors['text'])
        ax_turb.set_title('QBER vs Turbulence', color=colors['text'], fontweight='bold')
        ax_turb.grid(True, alpha=0.3)

    # 5. Pointing Analysis
    ax_point = fig.add_subplot(gs[2, 2:])
    ax_point.set_facecolor(colors['surface'])

    point_curve = simulation_result.get('qber_vs_pointing_curve', [])
    if point_curve:
        pe = [c['pointing_jitter_urad'] for c in point_curve]
        qber_p = [c['qber_percent'] for c in point_curve]
        ax_point.plot(pe, qber_p, 's-', color=colors['relay'], linewidth=2)
        ax_point.axhline(y=11, color=colors['error'], linestyle='--', alpha=0.7)
        ax_point.set_xlabel('Pointing Jitter (µrad)', color=colors['text'])
        ax_point.set_ylabel('QBER (%)', color=colors['text'])
        ax_point.set_title('QBER vs Pointing Error', color=colors['text'], fontweight='bold')
        ax_point.grid(True, alpha=0.3)

    # Overall title
    fig.suptitle('Quantum QKD Performance Dashboard',
                 fontsize=18, fontweight='bold', color=colors['text'], y=0.98)

    if filename:
        fig.savefig(filename, dpi=VIZ_CONFIG.dpi, facecolor=colors['bg'],
                    bbox_inches='tight', edgecolor='none')

    return fig


# =============================================================================
# INTERACTIVE PLOTLY DASHBOARDS
# =============================================================================

def create_interactive_dashboard(simulation_result: Dict,
                                  filename: str = None) -> Optional[go.Figure]:
    """
    Create interactive Plotly dashboard.

    Args:
        simulation_result: Full simulation result dict
        filename: Save as HTML file

    Returns:
        Plotly Figure or None if Plotly not available
    """
    if not PLOTLY_AVAILABLE:
        print("Plotly not available. Install with: pip install plotly")
        return None

    colors = QUANTUM_DARK

    # Create subplots
    fig = make_subplots(
        rows=3, cols=2,
        subplot_titles=('Link Budget', 'QBER vs Distance',
                        'QBER vs Turbulence', 'QBER vs Pointing',
                        'Key Rate vs Conditions', 'Monte Carlo QBER'),
        specs=[[{'type': 'bar'}, {'type': 'scatter'}],
               [{'type': 'scatter'}, {'type': 'scatter'}],
               [{'type': 'bar'}, {'type': 'histogram'}]],
        vertical_spacing=0.1,
        horizontal_spacing=0.1
    )

    # 1. Link Budget
    link_components = [
        ('Geometric', simulation_result.get('geometric_loss_db', 0)),
        ('Atmospheric', simulation_result.get('atmospheric_loss_db', 0)),
        ('Pointing', simulation_result.get('pointing_loss_db', 0)),
        ('Relay', simulation_result.get('relay_loss_db', 0)),
        ('Detector', simulation_result.get('detector_loss_db', 0)),
    ]
    fig.add_trace(
        go.Bar(x=[c[0] for c in link_components],
               y=[c[1] for c in link_components],
               marker_color=['#3b82f6', '#8b5cf6', '#f97316', '#22c55e', '#f59e0b'],
               name='Loss (dB)'),
        row=1, col=1
    )

    # 2. QBER vs Distance
    curve = simulation_result.get('loss_vs_distance_curve', [])
    if curve:
        fig.add_trace(
            go.Scatter(x=[c['distance_km'] for c in curve],
                      y=[c['channel_loss_db'] for c in curve],
                      mode='lines+markers', name='Channel Loss',
                      line=dict(color='#0891b2', width=3)),
            row=1, col=2
        )

    # 3. QBER vs Turbulence
    turb = simulation_result.get('qber_vs_turbulence_curve', [])
    if turb:
        fig.add_trace(
            go.Scatter(x=[c['cn2'] for c in turb],
                      y=[c['qber_percent'] for c in turb],
                      mode='lines+markers', name='QBER',
                      line=dict(color='#8b5cf6', width=3)),
            row=2, col=1
        )
        # Security threshold
        fig.add_hline(y=11, line_dash="dash", line_color="#ef4444",
                      row=2, col=1)

    # 4. QBER vs Pointing
    point = simulation_result.get('qber_vs_pointing_curve', [])
    if point:
        fig.add_trace(
            go.Scatter(x=[c['pointing_jitter_urad'] for c in point],
                      y=[c['qber_percent'] for c in point],
                      mode='lines+markers', name='QBER',
                      line=dict(color='#f97316', width=3)),
            row=2, col=2
        )
        fig.add_hline(y=11, line_dash="dash", line_color="#ef4444",
                      row=2, col=2)

    # 5. Key Rate vs Conditions
    cond = simulation_result.get('key_rate_vs_conditions_curve', [])
    if cond:
        fig.add_trace(
            go.Bar(x=[c['condition'] for c in cond],
                  y=[c['secret_key_rate_kbps'] for c in cond],
                  marker_color=['#22c55e' if c['is_secure'] else '#ef4444' for c in cond],
                  name='SKR (kbps)'),
            row=3, col=1
        )

    # 6. Monte Carlo Histogram
    mc = simulation_result.get('monte_carlo', {})
    hist = mc.get('histogram_qber', [])
    if hist:
        fig.add_trace(
            go.Histogram(x=[h['bin_center_percent'] for h in hist],
                        weights=[h['relative_frequency'] for h in hist],
                        marker_color='#0891b2', name='QBER Distribution'),
            row=3, col=2
        )
        # Threshold line
        fig.add_vline(x=11, line_dash="dash", line_color="#ef4444",
                      row=3, col=2)

    # Update layout
    fig.update_layout(
        title=dict(text='Quantum QKD Interactive Dashboard',
                  font=dict(size=20, color=colors['text'])),
        template='plotly_dark',
        paper_bgcolor=colors['bg'],
        plot_bgcolor=colors['surface'],
        font=dict(color=colors['text'], family='Arial'),
        showlegend=False,
        height=1000,
    )

    # Update axes
    fig.update_xaxes(gridcolor=colors['grid'])
    fig.update_yaxes(gridcolor=colors['grid'])

    if filename:
        fig.write_html(filename)
        print(f"📊 Interactive dashboard saved to {filename}")

    return fig


# =============================================================================
# COMPARISON VISUALIZATIONS
# =============================================================================

def plot_scenario_comparison(scenarios: List[Dict],
                              filename: str = None,
                              theme: str = 'dark') -> plt.Figure:
    """
    Compare multiple scenarios side by side.

    Args:
        scenarios: List of simulation result dicts
        filename: Save path
        theme: Color theme
    """
    colors = get_colors(theme)
    setup_plot_style(theme)

    n = len(scenarios)
    fig, axes = plt.subplots(2, 2, figsize=(14, 10), facecolor=colors['bg'])

    for ax in axes.flat:
        ax.set_facecolor(colors['surface'])

    names = [s.get('scenario_name', f'Scenario {i+1}') for i, s in enumerate(scenarios)]
    x_pos = np.arange(n)
    width = 0.35

    # QBER comparison
    ax = axes[0, 0]
    qbers = [s['qber_percent'] for s in scenarios]
    bars = ax.bar(x_pos, qbers, width, color=colors['alice'], edgecolor=colors['primary'])
    ax.axhline(y=11, color=colors['error'], linestyle='--', label='Threshold')
    ax.set_xticks(x_pos)
    ax.set_xticklabels(names, rotation=15, ha='right')
    ax.set_ylabel('QBER (%)', color=colors['text'])
    ax.set_title('QBER Comparison', color=colors['text'], fontweight='bold')
    ax.legend(facecolor=colors['surface'], edgecolor=colors['grid'])
    ax.grid(True, axis='y', alpha=0.3)

    # Channel Loss comparison
    ax = axes[0, 1]
    losses = [s['channel_loss_db'] for s in scenarios]
    bars = ax.bar(x_pos, losses, width, color=colors['satellite'], edgecolor=colors['primary'])
    ax.set_xticks(x_pos)
    ax.set_xticklabels(names, rotation=15, ha='right')
    ax.set_ylabel('Channel Loss (dB)', color=colors['text'])
    ax.set_title('Channel Loss Comparison', color=colors['text'], fontweight='bold')
    ax.grid(True, axis='y', alpha=0.3)

    # Secret Key Rate comparison
    ax = axes[1, 0]
    skrs = [s['secret_key_rate']/1000 for s in scenarios]  # kbps
    secure = [s['is_secure'] for s in scenarios]
    bar_colors = [colors['success'] if s else colors['error'] for s in secure]
    bars = ax.bar(x_pos, skrs, width, color=bar_colors, edgecolor=colors['primary'])
    ax.set_xticks(x_pos)
    ax.set_xticklabels(names, rotation=15, ha='right')
    ax.set_ylabel('Secret Key Rate (kbps)', color=colors['text'])
    ax.set_title('Secret Key Rate Comparison', color=colors['text'], fontweight='bold')
    ax.grid(True, axis='y', alpha=0.3)

    # Secure Key Length comparison
    ax = axes[1, 1]
    skl = [s['secure_key_length'] for s in scenarios]
    bars = ax.bar(x_pos, skl, width, color=colors['relay'], edgecolor=colors['primary'])
    ax.set_xticks(x_pos)
    ax.set_xticklabels(names, rotation=15, ha='right')
    ax.set_ylabel('Secure Key Length (bits)', color=colors['text'])
    ax.set_title('Secure Key Length Comparison', color=colors['text'], fontweight='bold')
    ax.grid(True, axis='y', alpha=0.3)

    plt.tight_layout()

    if filename:
        fig.savefig(filename, dpi=VIZ_CONFIG.dpi, facecolor=colors['bg'],
                    bbox_inches='tight', edgecolor='none')

    return fig


# =============================================================================
# RELAY COMPARISON VISUALIZATION
# =============================================================================

def plot_relay_comparison(relay_comparison: Dict,
                           filename: str = None,
                           theme: str = 'dark') -> plt.Figure:
    """
    Plot before/after relay comparison.

    Args:
        relay_comparison: Dict with before_relay and after_relay metrics
        filename: Save path
        theme: Color theme
    """
    colors = get_colors(theme)
    setup_plot_style(theme)

    before = relay_comparison.get('before_relay', {})
    after = relay_comparison.get('after_relay', {})

    fig, axes = plt.subplots(2, 2, figsize=(12, 10), facecolor=colors['bg'])

    for ax in axes.flat:
        ax.set_facecolor(colors['surface'])

    metrics = [
        ('Total Loss (dB)', 'total_loss_db'),
        ('QBER (%)', 'qber_percent'),
        ('Secret Key Rate (bps)', 'secret_key_rate_bps'),
        ('Scintillation Index', 'scintillation_index'),
    ]

    for ax, (label, key) in zip(axes.flat, metrics):
        before_val = before.get(key, 0)
        after_val = after.get(key, 0)

        # Handle percentage for QBER
        if key == 'qber_percent':
            before_val = before.get('qber', 0) * 100
            after_val = after.get('qber', 0) * 100

        bars = ax.bar(['Before Relay', 'After Relay'], [before_val, after_val],
                     color=[colors['error'], colors['success']],
                     edgecolor=colors['primary'], linewidth=1.5)

        # Add value labels
        for bar, val in zip(bars, [before_val, after_val]):
            ax.text(bar.get_x() + bar.get_width()/2, bar.get_height() + max(before_val, after_val)*0.02,
                   f'{val:.2f}', ha='center', va='bottom', color=colors['text'], fontweight='bold')

        # Improvement annotation
        if before_val > 0:
            improvement = (before_val - after_val) / before_val * 100
            color = colors['success'] if improvement > 0 else colors['error']
            ax.annotate(f'{improvement:+.1f}%', xy=(0.5, 0.9), xycoords='axes fraction',
                       ha='center', fontsize=12, fontweight='bold', color=color)

        ax.set_ylabel(label, color=colors['text'])
        ax.set_title(f'{label} Comparison', color=colors['text'], fontweight='bold')
        ax.grid(True, axis='y', alpha=0.3)

    # Summary text
    summary = relay_comparison.get('improvement_summary', '')
    fig.text(0.5, 0.02, summary, ha='center', fontsize=11,
            color=colors['text'], wrap=True,
            bbox=dict(boxstyle='round', facecolor=colors['surface'], edgecolor=colors['grid']))

    plt.tight_layout()
    plt.subplots_adjust(bottom=0.15)

    if filename:
        fig.savefig(filename, dpi=VIZ_CONFIG.dpi, facecolor=colors['bg'],
                    bbox_inches='tight', edgecolor='none')

    return fig


# =============================================================================
# UTILITY FUNCTIONS
# =============================================================================

def save_all_visualizations(simulation_result: Dict,
                            output_dir: str = None,
                            theme: str = 'dark',
                            formats: List[str] = ['png']) -> List[str]:
    """
    Generate and save all standard visualizations.

    Args:
        simulation_result: Full simulation result dict
        output_dir: Output directory (default from config)
        theme: Color theme
        formats: Output formats ('png', 'pdf', 'svg')

    Returns:
        List of saved file paths
    """
    if output_dir is None:
        output_dir = VIZ_CONFIG.charts_dir
    else:
        output_dir = Path(output_dir)
        output_dir.mkdir(parents=True, exist_ok=True)

    saved_files = []

    # Performance dashboard
    for fmt in formats:
        filepath = output_dir / f"dashboard.{fmt}"
        create_performance_dashboard(simulation_result, str(filepath), theme)
        saved_files.append(str(filepath))

    # Individual plots
    plots = [
        ('link_budget', lambda: plot_link_budget(simulation_result)),
        ('qber_vs_distance', lambda: plot_qber_vs_distance(simulation_result.get('loss_vs_distance_curve', []))),
        ('qber_vs_turbulence', lambda: plot_qber_vs_turbulence(simulation_result.get('qber_vs_turbulence_curve', []))),
        ('qber_vs_pointing', lambda: plot_qber_vs_pointing(simulation_result.get('qber_vs_pointing_curve', []))),
        ('key_rate_vs_conditions', lambda: plot_key_rate_vs_conditions(simulation_result.get('key_rate_vs_conditions_curve', []))),
        ('monte_carlo', lambda: plot_monte_carlo_distribution(simulation_result.get('monte_carlo', {}))),
    ]

    for name, plot_func in plots:
        try:
            for fmt in formats:
                filepath = output_dir / f"{name}.{fmt}"
                plot_func().savefig(str(filepath), dpi=VIZ_CONFIG.dpi,
                                  facecolor=get_colors(theme)['bg'],
                                  bbox_inches='tight', edgecolor='none')
                saved_files.append(str(filepath))
            plt.close('all')
        except Exception as e:
            print(f"Warning: Could not generate {name}: {e}")

    # Interactive dashboard
    if PLOTLY_AVAILABLE:
        try:
            html_path = output_dir / "dashboard_interactive.html"
            create_interactive_dashboard(simulation_result, str(html_path))
            saved_files.append(str(html_path))
        except Exception as e:
            print(f"Warning: Could not generate interactive dashboard: {e}")

    print(f"📊 Saved {len(saved_files)} visualizations to {output_dir}")
    return saved_files