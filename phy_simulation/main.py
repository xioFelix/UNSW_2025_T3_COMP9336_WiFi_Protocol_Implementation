"""
Main Execution Script for PHY Layer Simulation
Generates all required results and visualizations for the assignment
"""

import numpy as np
import os
import sys

# Add src to path
sys.path.append(os.path.join(os.path.dirname(__file__), 'src'))

from src.ofdm_simulator import OFDMSimulator
from src.modulation import Modulator
from src.channel_models import ChannelModel, friis_received_power, two_ray_received_power
from src.image_processing import create_sample_image, image_to_bits, bits_to_image
from src.adaptive_modulation import AdaptiveOFDMSimulator, compare_adaptive_vs_fixed
from src.visualization import (plot_constellation_diagram, plot_ber_vs_snr,
                               plot_images_comparison, plot_multiple_constellations,
                               plot_adaptive_modulation_performance,
                               plot_channel_model_comparison)


def run_complete_simulation():
    """
    Run complete PHY layer simulation and generate all required outputs
    """
    print("="*80)
    print(" WiFi PHY Layer Simulation - Complete Execution")
    print("="*80)

    # Create output directories
    output_base = 'output'
    fig_dir = os.path.join(output_base, 'figures')
    img_dir = os.path.join(output_base, 'images')
    data_dir = os.path.join(output_base, 'data')

    for dir_path in [output_base, fig_dir, img_dir, data_dir]:
        os.makedirs(dir_path, exist_ok=True)

    # =========================================================================
    # PART 1: Image Transmission with Different SNRs
    # =========================================================================
    print("\n" + "="*80)
    print("PART 1: Image Transmission Analysis")
    print("="*80)

    # Create or use existing test image
    print("\n1.1 Preparing test image...")
    test_image_path = os.path.join(img_dir, 'original_image.png')

    if not os.path.exists(test_image_path):
        # Create a more complex test pattern
        create_sample_image(640, 480, test_image_path)
        print(f"  Created test image: {test_image_path}")
    else:
        print(f"  Using existing image: {test_image_path}")

    # Convert image to bits
    transmitted_bits, metadata = image_to_bits(test_image_path)
    print(f"  Image size: {metadata['shape']}")
    print(f"  Total bits: {len(transmitted_bits):,}")

    # Test at different distances (different SNRs)
    print("\n1.2 Simulating transmission at different distances...")
    distances = [10, 50, 100, 200]  # meters
    modulation_scheme = 'QPSK'

    received_image_paths = []
    snr_values = []

    for distance in distances:
        print(f"\n  Testing at distance = {distance} m")

        # Create simulator
        params = {
            'modulation_scheme': modulation_scheme,
            'channel_model': 'friis',
            'distance': distance,
            'tx_power_dbm': 0,
            'random_seed': 42
        }

        sim = OFDMSimulator(params)

        # Simulate transmission
        results = sim.simulate_transmission(transmitted_bits)

        # Reconstruct image
        output_path = os.path.join(img_dir, f'received_d{distance}m.png')
        bits_to_image(results['received_bits'], metadata, output_path)

        received_image_paths.append(output_path)
        snr_values.append(results['snr_db'])

        print(f"    SNR: {results['snr_db']:.2f} dB")
        print(f"    BER: {results['ber']:.6f}")

    # Plot image comparison
    print("\n1.3 Generating image comparison figure...")
    plot_images_comparison(
        test_image_path,
        received_image_paths,
        snr_values,
        save_path=os.path.join(fig_dir, 'image_comparison.png')
    )

    # =========================================================================
    # PART 2: BER vs SNR Curves for Multiple Modulation Schemes
    # =========================================================================
    print("\n" + "="*80)
    print("PART 2: BER vs SNR Analysis")
    print("="*80)

    schemes = ['BPSK', 'QPSK', '8-PSK', '16-QAM']
    snr_range = np.arange(-5, 26, 2)  # -5 to 25 dB
    num_test_bits = 10000

    snr_results = {}

    for scheme in schemes:
        print(f"\n2.1 Testing {scheme}...")

        # Generate test bits
        test_bits = np.random.randint(0, 2, num_test_bits)

        # Create simulator
        params = {
            'modulation_scheme': scheme,
            'random_seed': 42
        }
        sim = OFDMSimulator(params)

        # SNR sweep
        snr_values, ber_values = sim.sweep_snr(test_bits, snr_range)

        snr_results[scheme] = {
            'snr': snr_values,
            'ber': ber_values
        }

        print(f"    Completed SNR sweep: {len(snr_values)} points")

    # Plot BER vs SNR
    print("\n2.2 Generating BER vs SNR plot...")
    snr_list = [snr_results[s]['snr'] for s in schemes]
    ber_list = [snr_results[s]['ber'] for s in schemes]

    plot_ber_vs_snr(
        snr_list,
        ber_list,
        schemes,
        title="BER vs. SNR for Different Modulations",
        save_path=os.path.join(fig_dir, 'ber_vs_snr_all_schemes.png')
    )

    # Save data to file
    np.savez(os.path.join(data_dir, 'ber_snr_data.npz'), **snr_results)

    # =========================================================================
    # PART 3: Constellation Diagrams
    # =========================================================================
    print("\n" + "="*80)
    print("PART 3: Constellation Diagrams")
    print("="*80)

    test_snrs = [-5, 0, 5, 10, 15, 20]

    for scheme in schemes:
        print(f"\n3.1 Generating constellations for {scheme}...")

        modulator = Modulator(scheme)
        ideal_const = modulator.get_ideal_constellation()

        # Generate symbols at different SNRs
        test_bits = np.random.randint(0, 2, 1000)
        symbols_list = []
        actual_snrs = []

        for target_snr in test_snrs:
            # Modulate
            symbols = modulator.modulate(test_bits)

            # Add noise
            signal_power = np.mean(np.abs(symbols) ** 2)
            snr_linear = 10 ** (target_snr / 10)
            noise_var = signal_power / snr_linear

            noise = (np.random.normal(0, np.sqrt(noise_var/2), len(symbols)) +
                    1j * np.random.normal(0, np.sqrt(noise_var/2), len(symbols)))

            noisy_symbols = symbols + noise
            symbols_list.append(noisy_symbols)
            actual_snrs.append(target_snr)

        # Plot multiple constellations
        plot_multiple_constellations(
            symbols_list,
            actual_snrs,
            scheme,
            ideal_const,
            save_path=os.path.join(fig_dir, f'constellation_{scheme}.png')
        )

        print(f"    Saved constellation diagram")

    # =========================================================================
    # PART 4: Channel Model Comparison
    # =========================================================================
    print("\n" + "="*80)
    print("PART 4: Channel Model Comparison (Friis vs Two-Ray)")
    print("="*80)

    distance_range = np.linspace(1, 1000, 1000)  # 1 to 1000 meters (shows critical distance)
    friis_pl_values = []
    tworay_pl_values = []

    channel_friis = ChannelModel('friis')
    channel_tworay = ChannelModel('two-ray')

    frequency = 5.8e9  # 5.8 GHz

    for d in distance_range:
        friis_pl = channel_friis.calculate_path_loss(d, frequency)
        tworay_pl = channel_tworay.calculate_path_loss(d, frequency,
                                                       tx_height=1.5, rx_height=1.5)
        friis_pl_values.append(friis_pl)
        tworay_pl_values.append(tworay_pl)

    plot_channel_model_comparison(
        distance_range,
        np.array(friis_pl_values),
        np.array(tworay_pl_values),
        save_path=os.path.join(fig_dir, 'channel_model_comparison.png')
    )

    print("  Channel model comparison plot generated")

    # =========================================================================
    # PART 5: Adaptive Modulation
    # =========================================================================
    print("\n" + "="*80)
    print("PART 5: Adaptive Modulation")
    print("="*80)

    # Generate test data
    num_bits_adaptive = 50000
    test_bits_adaptive = np.random.randint(0, 2, num_bits_adaptive)

    # Simulate fading channel
    print("\n5.1 Simulating adaptive modulation over fading channel...")
    adaptive_sim = AdaptiveOFDMSimulator()
    adaptive_results = adaptive_sim.simulate_fading_channel(
        test_bits_adaptive,
        avg_snr_db=15,
        snr_std_db=5,
        num_samples=100,
        chunk_size=500
    )

    # Plot adaptive performance
    print("\n5.2 Generating adaptive modulation performance plot...")
    plot_adaptive_modulation_performance(
        adaptive_results,
        save_path=os.path.join(fig_dir, 'adaptive_modulation_performance.png')
    )

    # Save adaptive results
    np.savez(os.path.join(data_dir, 'adaptive_results.npz'),
             overall_ber=adaptive_results['overall_ber'],
             scheme_history=adaptive_results['scheme_history'],
             ber_history=adaptive_results['ber_history'],
             snr_sequence=adaptive_results['snr_sequence'])

    # =========================================================================
    # PART 6: Generate Summary Report
    # =========================================================================
    print("\n" + "="*80)
    print("PART 6: Generating Summary Report")
    print("="*80)

    summary_path = os.path.join(output_base, 'simulation_summary.txt')
    with open(summary_path, 'w') as f:
        f.write("="*80 + "\n")
        f.write("WiFi PHY Layer Simulation - Summary Report\n")
        f.write("="*80 + "\n\n")

        f.write("1. IMAGE TRANSMISSION RESULTS\n")
        f.write("-"*80 + "\n")
        f.write(f"Test Image: {metadata['shape']}\n")
        f.write(f"Total Bits: {len(transmitted_bits):,}\n")
        f.write(f"Modulation: {modulation_scheme}\n\n")

        f.write("Results at different distances:\n")
        for dist, snr in zip(distances, snr_values):
            f.write(f"  Distance: {dist:3d} m | SNR: {snr:6.2f} dB\n")

        f.write("\n2. BER vs SNR RESULTS\n")
        f.write("-"*80 + "\n")
        for scheme in schemes:
            min_ber = np.min(snr_results[scheme]['ber'])
            f.write(f"{scheme:8s}: Min BER = {min_ber:.2e}\n")

        f.write("\n3. ADAPTIVE MODULATION RESULTS\n")
        f.write("-"*80 + "\n")
        f.write(f"Overall BER: {adaptive_results['overall_ber']:.6f}\n")
        f.write(f"Schemes used: {set(adaptive_results['scheme_history'])}\n")

        from collections import Counter
        scheme_counts = Counter(adaptive_results['scheme_history'])
        f.write("\nScheme usage:\n")
        for scheme, count in scheme_counts.items():
            pct = (count / len(adaptive_results['scheme_history'])) * 100
            f.write(f"  {scheme:8s}: {count:4d} times ({pct:5.1f}%)\n")

        f.write("\n" + "="*80 + "\n")
        f.write("All results saved in: output/\n")
        f.write("  - Figures: output/figures/\n")
        f.write("  - Images: output/images/\n")
        f.write("  - Data: output/data/\n")
        f.write("="*80 + "\n")

    print(f"\nSummary report saved to: {summary_path}")

    # =========================================================================
    # COMPLETION
    # =========================================================================
    print("\n" + "="*80)
    print("SIMULATION COMPLETE!")
    print("="*80)
    print(f"\nAll outputs saved to: {output_base}/")
    print(f"  Figures: {len(os.listdir(fig_dir))} files")
    print(f"  Images: {len(os.listdir(img_dir))} files")
    print(f"  Data: {len(os.listdir(data_dir))} files")
    print("\nGenerated visualizations:")
    for f in sorted(os.listdir(fig_dir)):
        print(f"  ✓ {f}")

    print("\n" + "="*80)

    return {
        'output_dir': output_base,
        'figures': fig_dir,
        'summary': summary_path
    }


if __name__ == "__main__":
    # Set random seed for reproducibility
    np.random.seed(42)

    # Run complete simulation
    results = run_complete_simulation()

    print("\nReady for report writing!")
    print("Use the generated figures and data for your assignment report.")
