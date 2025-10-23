"""
OFDM Simulator - Main Simulation Engine
Implements simplified 802.11a-style OFDM PHY layer
"""

import numpy as np
import sys
import os

# Add src directory to path
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from modulation import Modulator, calculate_ber
from channel_models import (friis_received_power, two_ray_received_power,
                            add_awgn_per_subcarrier, calculate_thermal_noise_power)
from image_processing import image_to_bits, bits_to_image, calculate_image_metrics


class OFDMSimulator:
    """
    802.11a-style OFDM Simulator

    Parameters:
        - Total subcarriers: 64
        - Data subcarriers: 48 (pilots and DC are unused)
        - Bandwidth: 20 MHz
        - Subcarrier spacing: 20 MHz / 64 = 312.5 kHz
    """

    def __init__(self, params=None):
        """
        Initialize OFDM simulator with parameters

        Args:
            params: Dictionary containing simulation parameters
        """
        # Default parameters (802.11a-like)
        self.params = {
            # OFDM parameters
            'num_subcarriers_total': 64,
            'num_subcarriers_data': 48,
            'bandwidth': 20e6,  # 20 MHz

            # RF parameters
            'carrier_frequency': 5.8e9,  # 5.8 GHz
            'tx_power_dbm': 20,  # 20 dBm
            'tx_antenna_gain': 1.0,  # Linear (0 dBi)
            'rx_antenna_gain': 1.0,  # Linear (0 dBi)

            # Channel parameters
            'channel_model': 'friis',  # 'friis' or 'two-ray'
            'distance': 10,  # meters
            'tx_height': 1.5,  # meters (for two-ray)
            'rx_height': 1.5,  # meters (for two-ray)

            # Noise parameters
            'temperature': 290,  # Kelvin
            'noise_figure_db': 6,  # dB

            # Modulation
            'modulation_scheme': 'QPSK',  # 'BPSK', 'QPSK', '8-PSK', '16-QAM'

            # Simulation
            'random_seed': 42
        }

        # Update with user parameters
        if params:
            self.params.update(params)

        # Set random seed for reproducibility
        np.random.seed(self.params['random_seed'])

        # Initialize modulator
        self.modulator = Modulator(self.params['modulation_scheme'])

        # Calculate subcarrier spacing
        self.subcarrier_spacing = self.params['bandwidth'] / self.params['num_subcarriers_total']

    def simulate_transmission(self, input_bits):
        """
        Simulate end-to-end OFDM transmission

        Pipeline:
        1. Bit stream → Modulation → OFDM symbols
        2. Channel (path loss + AWGN)
        3. OFDM symbols → Demodulation → Bit stream

        Args:
            input_bits: Input bit sequence (numpy array)

        Returns:
            results: Dictionary containing:
                - transmitted_bits
                - received_bits
                - transmitted_symbols
                - received_symbols
                - noisy_symbols
                - snr_db
                - ber
                - metrics
        """
        # Step 1: Modulation
        transmitted_symbols = self.modulator.modulate(input_bits)
        num_symbols = len(transmitted_symbols)

        # Calculate number of OFDM symbols needed
        # Each OFDM symbol carries 48 data subcarriers
        symbols_per_ofdm = self.params['num_subcarriers_data']
        num_ofdm_symbols = int(np.ceil(num_symbols / symbols_per_ofdm))

        # Pad if necessary
        total_slots = num_ofdm_symbols * symbols_per_ofdm
        if num_symbols < total_slots:
            padding = np.zeros(total_slots - num_symbols, dtype=complex)
            transmitted_symbols = np.concatenate([transmitted_symbols, padding])

        # Step 2: Map to OFDM subcarriers (simplified - just use data subcarriers)
        # In reality, symbols would be mapped to specific subcarrier indices
        # Here we simulate the transmission directly

        # Step 3: Channel - Calculate received power
        if self.params['channel_model'] == 'friis':
            path_loss_db, rx_power_total_dbm, rx_power_per_sub_dbm = friis_received_power(
                self.params['tx_power_dbm'],
                self.params['distance'],
                self.params['carrier_frequency'],
                self.params['num_subcarriers_total'],
                self.params['tx_antenna_gain'],
                self.params['rx_antenna_gain']
            )
        else:  # two-ray
            path_loss_db, rx_power_total_dbm, rx_power_per_sub_dbm = two_ray_received_power(
                self.params['tx_power_dbm'],
                self.params['distance'],
                self.params['carrier_frequency'],
                self.params['num_subcarriers_total'],
                self.params['tx_antenna_gain'],
                self.params['rx_antenna_gain'],
                self.params['tx_height'],
                self.params['rx_height']
            )

        # Step 4: Calculate noise power
        noise_total_dbm, noise_per_sub_dbm = calculate_thermal_noise_power(
            self.params['temperature'],
            self.params['bandwidth'],
            self.params['num_subcarriers_total'],
            self.params['noise_figure_db']
        )

        # Step 5: Add AWGN
        noisy_symbols, snr_db = add_awgn_per_subcarrier(
            transmitted_symbols,
            rx_power_per_sub_dbm,
            noise_per_sub_dbm
        )

        # Step 6: Demodulation
        received_bits = self.modulator.demodulate(noisy_symbols)

        # Truncate to original length
        received_bits = received_bits[:len(input_bits)]

        # Step 7: Calculate BER
        ber = calculate_ber(input_bits, received_bits)

        # Compile results
        results = {
            'transmitted_bits': input_bits,
            'received_bits': received_bits,
            'transmitted_symbols': transmitted_symbols,
            'received_symbols': transmitted_symbols,  # Before noise
            'noisy_symbols': noisy_symbols,
            'snr_db': snr_db,
            'ber': ber,
            'path_loss_db': path_loss_db,
            'rx_power_total_dbm': rx_power_total_dbm,
            'rx_power_per_sub_dbm': rx_power_per_sub_dbm,
            'noise_per_sub_dbm': noise_per_sub_dbm,
            'num_ofdm_symbols': num_ofdm_symbols,
            'modulation_scheme': self.params['modulation_scheme'],
            'channel_model': self.params['channel_model'],
            'distance': self.params['distance']
        }

        return results

    def simulate_image_transmission(self, image_path, output_dir='output'):
        """
        Simulate transmission of an image

        Args:
            image_path: Path to input image
            output_dir: Directory to save output image

        Returns:
            results: Transmission results including image metrics
        """
        # Create output directory
        os.makedirs(output_dir, exist_ok=True)

        # Step 1: Convert image to bits
        print(f"Converting image to bits...")
        transmitted_bits, metadata = image_to_bits(image_path)
        print(f"  Image shape: {metadata['shape']}")
        print(f"  Total bits: {len(transmitted_bits)}")

        # Step 2: Simulate transmission
        print(f"Simulating transmission...")
        print(f"  Modulation: {self.params['modulation_scheme']}")
        print(f"  Channel: {self.params['channel_model']}")
        print(f"  Distance: {self.params['distance']} m")

        results = self.simulate_transmission(transmitted_bits)

        # Step 3: Convert received bits back to image
        print(f"Reconstructing image...")
        output_path = os.path.join(output_dir, 'received_image.png')
        received_image = bits_to_image(results['received_bits'], metadata, output_path)

        # Step 4: Calculate image metrics
        image_metrics = calculate_image_metrics(transmitted_bits, results['received_bits'])

        # Add to results
        results['metadata'] = metadata
        results['image_metrics'] = image_metrics
        results['output_image_path'] = output_path

        # Print summary
        print(f"\nTransmission Summary:")
        print(f"  SNR: {results['snr_db']:.2f} dB")
        print(f"  BER: {results['ber']:.6f}")
        print(f"  Error bits: {image_metrics['error_bits']}/{image_metrics['total_bits']}")
        print(f"  Output image saved to: {output_path}")

        return results

    def sweep_snr(self, input_bits, snr_range_db):
        """
        Sweep over SNR values to generate BER vs SNR curve

        Args:
            input_bits: Input bit sequence
            snr_range_db: Array of SNR values (dB)

        Returns:
            ber_values: Array of BER values
            snr_values: Array of actual SNR values
        """
        ber_values = []
        snr_values = []

        print(f"SNR Sweep: {len(snr_range_db)} points")

        for target_snr_db in snr_range_db:
            # Modulate
            symbols = self.modulator.modulate(input_bits)

            # Add noise at target SNR
            signal_power = np.mean(np.abs(symbols) ** 2)
            snr_linear = 10 ** (target_snr_db / 10)
            noise_variance = signal_power / snr_linear

            # Generate noise
            noise_real = np.random.normal(0, np.sqrt(noise_variance / 2), len(symbols))
            noise_imag = np.random.normal(0, np.sqrt(noise_variance / 2), len(symbols))
            noise = noise_real + 1j * noise_imag

            noisy_symbols = symbols + noise

            # Demodulate
            received_bits = self.modulator.demodulate(noisy_symbols)
            received_bits = received_bits[:len(input_bits)]

            # Calculate BER
            ber = calculate_ber(input_bits, received_bits)

            ber_values.append(ber)
            snr_values.append(target_snr_db)

            if (len(snr_values)) % 5 == 0:
                print(f"  Progress: {len(snr_values)}/{len(snr_range_db)}")

        return np.array(snr_values), np.array(ber_values)


def simulate_ofdm(params):
    """
    Main function to run OFDM simulation

    Args:
        params: Simulation parameters dictionary

    Returns:
        results: Simulation results
    """
    # Create simulator
    sim = OFDMSimulator(params)

    # Check if image path provided
    if 'image_path' in params and params['image_path']:
        # Image transmission mode
        results = sim.simulate_image_transmission(
            params['image_path'],
            params.get('output_dir', 'output')
        )
    else:
        # Bit sequence mode (for testing)
        num_bits = params.get('num_bits', 10000)
        input_bits = np.random.randint(0, 2, num_bits)
        results = sim.simulate_transmission(input_bits)

    return results


if __name__ == "__main__":
    print("="*70)
    print("OFDM PHY Layer Simulator Test")
    print("="*70)

    # Test parameters
    test_params = {
        'modulation_scheme': 'QPSK',
        'channel_model': 'friis',
        'distance': 10,
        'tx_power_dbm': 20,
        'num_bits': 10000,
        'random_seed': 42
    }

    print("\nTest 1: Bit sequence transmission")
    print("-" * 70)
    results = simulate_ofdm(test_params)
    print(f"\nResults:")
    print(f"  Modulation: {results['modulation_scheme']}")
    print(f"  SNR: {results['snr_db']:.2f} dB")
    print(f"  BER: {results['ber']:.6f}")
    print(f"  Path Loss: {results['path_loss_db']:.2f} dB")

    print("\n" + "="*70)
    print("Test Complete!")
    print("="*70)
