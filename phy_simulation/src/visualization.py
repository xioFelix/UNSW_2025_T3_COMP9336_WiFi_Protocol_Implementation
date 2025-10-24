"""
Visualization Module
Generate all required plots for the PHY layer simulation
"""

import numpy as np
import matplotlib.pyplot as plt
import matplotlib
matplotlib.use('Agg')  # Use non-interactive backend
import os
from PIL import Image


def plot_constellation_diagram(symbols, title="Constellation Diagram",
                               ideal_constellation=None, save_path=None):
    """
    Plot constellation diagram

    Args:
        symbols: Received symbols (complex numbers)
        title: Plot title
        ideal_constellation: Ideal constellation points (optional)
        save_path: Path to save figure
    """
    plt.figure(figsize=(8, 8))

    # Plot received symbols
    plt.scatter(symbols.real, symbols.imag, alpha=0.3, s=20, c='blue',
               label='Received Symbols')

    # Plot ideal constellation if provided
    if ideal_constellation is not None:
        plt.scatter(ideal_constellation.real, ideal_constellation.imag,
                   s=200, c='red', marker='x', linewidths=3,
                   label='Ideal Constellation', zorder=10)

    plt.xlabel('In-Phase (I)', fontsize=12)
    plt.ylabel('Quadrature (Q)', fontsize=12)
    plt.title(title, fontsize=14)
    plt.grid(True, alpha=0.3)
    plt.axis('equal')
    plt.legend()

    # Set axis limits
    max_val = max(np.max(np.abs(symbols.real)), np.max(np.abs(symbols.imag))) * 1.2
    plt.xlim(-max_val, max_val)
    plt.ylim(-max_val, max_val)

    if save_path:
        plt.savefig(save_path, dpi=300, bbox_inches='tight')
        print(f"Constellation diagram saved to: {save_path}")

    plt.close()


def plot_ber_vs_snr(snr_db_list, ber_list, labels, title="BER vs. SNR",
                    save_path=None):
    """
    Plot BER vs SNR curves for multiple modulation schemes

    Args:
        snr_db_list: List of SNR arrays (one per scheme)
        ber_list: List of BER arrays (one per scheme)
        labels: List of labels for each curve
        title: Plot title
        save_path: Path to save figure
    """
    plt.figure(figsize=(10, 7))

    # Define colors and markers
    colors = ['blue', 'red', 'green', 'purple', 'orange', 'brown']
    markers = ['o', 's', '^', 'D', 'v', '*']

    for i, (snr_db, ber, label) in enumerate(zip(snr_db_list, ber_list, labels)):
        color = colors[i % len(colors)]
        marker = markers[i % len(markers)]

        # Clip BER to minimum value to avoid log(0) causing vertical lines
        ber_clipped = np.maximum(ber, 1e-7)

        plt.semilogy(snr_db, ber_clipped, marker=marker, linestyle='-',
                    linewidth=2, markersize=8, label=label, color=color)

    plt.xlabel('Average SNR (dB)', fontsize=12)
    plt.ylabel('Bit Error Rate (BER)', fontsize=12)
    plt.title(title, fontsize=14)
    plt.grid(True, which='both', alpha=0.3)
    plt.legend(fontsize=11)
    plt.ylim(1e-7, 1)

    if save_path:
        plt.savefig(save_path, dpi=300, bbox_inches='tight')
        print(f"BER vs SNR plot saved to: {save_path}")

    plt.close()


def plot_images_comparison(original_path, received_paths, snr_values,
                           save_path=None):
    """
    Plot comparison of original and received images at different SNRs

    Args:
        original_path: Path to original image
        received_paths: List of paths to received images
        snr_values: List of SNR values corresponding to received images
        save_path: Path to save figure
    """
    num_images = len(received_paths) + 1  # +1 for original
    cols = min(4, num_images)
    rows = int(np.ceil(num_images / cols))

    fig, axes = plt.subplots(rows, cols, figsize=(4*cols, 4*rows))

    if num_images == 1:
        axes = np.array([axes])

    axes = axes.flatten()

    # Plot original image
    original_img = Image.open(original_path)
    axes[0].imshow(original_img)
    axes[0].set_title('Original Image', fontsize=12)
    axes[0].axis('off')

    # Plot received images
    for i, (rec_path, snr) in enumerate(zip(received_paths, snr_values)):
        rec_img = Image.open(rec_path)
        axes[i+1].imshow(rec_img)
        axes[i+1].set_title(f'SNR = {snr:.2f} dB', fontsize=12)
        axes[i+1].axis('off')

    # Hide unused axes
    for i in range(num_images, len(axes)):
        axes[i].axis('off')

    plt.tight_layout()

    if save_path:
        plt.savefig(save_path, dpi=300, bbox_inches='tight')
        print(f"Image comparison saved to: {save_path}")

    plt.close()


def plot_multiple_constellations(symbols_list, snr_list, modulation_scheme,
                                ideal_constellation, save_path=None):
    """
    Plot multiple constellation diagrams side by side

    Args:
        symbols_list: List of symbol arrays
        snr_list: List of SNR values
        modulation_scheme: Modulation scheme name
        ideal_constellation: Ideal constellation points
        save_path: Path to save figure
    """
    num_plots = len(symbols_list)
    cols = min(4, num_plots)
    rows = int(np.ceil(num_plots / cols))

    fig, axes = plt.subplots(rows, cols, figsize=(5*cols, 5*rows))

    if num_plots == 1:
        axes = np.array([axes])

    axes = axes.flatten()

    for i, (symbols, snr) in enumerate(zip(symbols_list, snr_list)):
        ax = axes[i]

        # Plot received symbols
        ax.scatter(symbols.real, symbols.imag, alpha=0.3, s=10, c='blue')

        # Plot ideal constellation
        ax.scatter(ideal_constellation.real, ideal_constellation.imag,
                  s=100, c='red', marker='x', linewidths=2, zorder=10)

        ax.set_xlabel('In-Phase (I)')
        ax.set_ylabel('Quadrature (Q)')
        ax.set_title(f'SNR = {snr:.2f} dB')
        ax.grid(True, alpha=0.3)
        ax.axis('equal')

        # Set consistent axis limits
        max_val = max(np.max(np.abs(symbols.real)), np.max(np.abs(symbols.imag))) * 1.2
        ax.set_xlim(-max_val, max_val)
        ax.set_ylim(-max_val, max_val)

    # Hide unused axes
    for i in range(num_plots, len(axes)):
        axes[i].axis('off')

    fig.suptitle(f'{modulation_scheme} Constellation Diagrams', fontsize=16, y=1.00)
    plt.tight_layout()

    if save_path:
        plt.savefig(save_path, dpi=300, bbox_inches='tight')
        print(f"Multiple constellations saved to: {save_path}")

    plt.close()


def plot_adaptive_modulation_performance(results, save_path=None):
    """
    Plot adaptive modulation performance over time

    Args:
        results: Results from adaptive modulation simulation
        save_path: Path to save figure
    """
    fig, axes = plt.subplots(3, 1, figsize=(12, 10))

    # Convert scheme names to numeric values for plotting
    scheme_map = {'BPSK': 1, 'QPSK': 2, '8-PSK': 3, '16-QAM': 4}
    scheme_values = [scheme_map[s] for s in results['scheme_history']]

    chunk_indices = np.arange(len(results['scheme_history']))

    # Plot 1: SNR over time
    axes[0].plot(chunk_indices, results['snr_sequence'], 'b-', linewidth=2)
    axes[0].set_ylabel('SNR (dB)', fontsize=12)
    axes[0].set_title('Channel SNR over Time', fontsize=14)
    axes[0].grid(True, alpha=0.3)

    # Plot 2: Selected modulation scheme
    axes[1].step(chunk_indices, scheme_values, 'r-', linewidth=2, where='post')
    axes[1].set_ylabel('Modulation Scheme', fontsize=12)
    axes[1].set_yticks([1, 2, 3, 4])
    axes[1].set_yticklabels(['BPSK', 'QPSK', '8-PSK', '16-QAM'])
    axes[1].set_title('Adaptive Modulation Selection', fontsize=14)
    axes[1].grid(True, alpha=0.3)

    # Plot 3: BER over time
    axes[2].semilogy(chunk_indices, results['ber_history'], 'g-', linewidth=2)
    axes[2].set_ylabel('BER', fontsize=12)
    axes[2].set_xlabel('Chunk Index', fontsize=12)
    axes[2].set_title('Bit Error Rate over Time', fontsize=14)
    axes[2].grid(True, alpha=0.3, which='both')

    plt.tight_layout()

    if save_path:
        plt.savefig(save_path, dpi=300, bbox_inches='tight')
        print(f"Adaptive modulation performance saved to: {save_path}")

    plt.close()


def plot_channel_model_comparison(distances, friis_pl, tworay_pl, save_path=None):
    """
    Compare Friis and Two-Ray path loss models

    Args:
        distances: Array of distances
        friis_pl: Friis path loss values
        tworay_pl: Two-ray path loss values
        save_path: Path to save figure
    """
    plt.figure(figsize=(10, 7))

    # Plot path loss curves with reduced marker density for clarity
    marker_step = max(1, len(distances) // 20)  # Show ~20 markers
    plt.plot(distances, friis_pl, 'b-', linewidth=2.5,
            label='Friis Free-Space', zorder=2)
    plt.plot(distances[::marker_step], friis_pl[::marker_step], 'bo',
            markersize=4, zorder=3)

    plt.plot(distances, tworay_pl, 'r--', linewidth=2.5,
            label='Two-Ray Ground Reflection', zorder=2)
    plt.plot(distances[::marker_step], tworay_pl[::marker_step], 'rs',
            markersize=4, zorder=3)

    # Calculate and mark critical distance (where Two-Ray transitions from Friis)
    # For f=5.8GHz, h_t=h_r=1.5m: d_c = 4π*h_t*h_r/λ = 546m
    frequency = 5.8e9  # Hz
    wavelength = 3e8 / frequency
    h_t = 1.5
    h_r = 1.5
    critical_distance = (4 * np.pi * h_t * h_r) / wavelength

    plt.axvline(x=critical_distance, color='green', linestyle=':',
                linewidth=2, label=f'Critical Distance ({critical_distance:.0f} m)', zorder=1)

    plt.xlabel('Distance (m)', fontsize=12)
    plt.ylabel('Path Loss (dB)', fontsize=12)
    plt.title('Path Loss: Friis vs Two-Ray Model', fontsize=14)
    plt.grid(True, alpha=0.3)
    plt.legend(fontsize=11, loc='lower right')

    if save_path:
        plt.savefig(save_path, dpi=300, bbox_inches='tight')
        print(f"Channel model comparison saved to: {save_path}")

    plt.close()


def generate_all_visualizations(output_dir='output/figures'):
    """
    Generate all required visualizations for the report

    Args:
        output_dir: Directory to save all figures
    """
    os.makedirs(output_dir, exist_ok=True)
    print(f"Generating visualizations in: {output_dir}")
    print("="*70)

    # This function would be called by main simulation script
    # to generate all required plots

    print("Visualization generation complete!")
    return output_dir


if __name__ == "__main__":
    print("Testing Visualization Module")
    print("="*70)

    output_dir = "test_figures"
    os.makedirs(output_dir, exist_ok=True)

    # Test 1: Constellation diagram
    print("\nTest 1: Constellation Diagram")
    # Generate QPSK symbols with noise
    ideal_qpsk = np.array([1+1j, -1+1j, 1-1j, -1-1j]) / np.sqrt(2)
    noisy_symbols = []
    for _ in range(200):
        sym = ideal_qpsk[np.random.randint(0, 4)]
        noise = (np.random.normal(0, 0.2) + 1j * np.random.normal(0, 0.2))
        noisy_symbols.append(sym + noise)

    noisy_symbols = np.array(noisy_symbols)

    plot_constellation_diagram(
        noisy_symbols,
        title="QPSK Constellation (SNR = 10 dB)",
        ideal_constellation=ideal_qpsk,
        save_path=os.path.join(output_dir, "test_constellation.png")
    )

    # Test 2: BER vs SNR plot
    print("\nTest 2: BER vs SNR Plot")
    snr_range = np.arange(-5, 25, 2)
    ber_bpsk = 0.5 * np.exp(-snr_range/2)  # Dummy data
    ber_qpsk = 0.5 * np.exp(-snr_range/4)

    plot_ber_vs_snr(
        [snr_range, snr_range],
        [ber_bpsk, ber_qpsk],
        ['BPSK', 'QPSK'],
        save_path=os.path.join(output_dir, "test_ber_snr.png")
    )

    print("\n" + "="*70)
    print(f"Test figures saved in: {output_dir}")
    print("Testing complete!")

    # Clean up
    import shutil
    if os.path.exists(output_dir):
        shutil.rmtree(output_dir)
        print(f"Cleaned up test directory: {output_dir}")
