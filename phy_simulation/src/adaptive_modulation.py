"""
Adaptive Modulation Module
Dynamically selects modulation scheme based on channel conditions (SNR)
"""

import numpy as np
from modulation import Modulator, calculate_ber


class AdaptiveModulation:
    """
    Adaptive Modulation Controller

    Selects optimal modulation scheme based on measured SNR
    """

    def __init__(self):
        """Initialize adaptive modulation with SNR thresholds"""

        # SNR thresholds for each modulation scheme (dB)
        # These are typical values for target BER ~ 10^-3
        self.snr_thresholds = {
            'BPSK': 0,      # Use BPSK for very low SNR
            'QPSK': 7,      # Switch to QPSK at ~7 dB SNR
            '8-PSK': 14,    # Switch to 8-PSK at ~14 dB SNR
            '16-QAM': 18    # Switch to 16-QAM at ~18 dB SNR
        }

        # Ordered list of schemes (lowest to highest rate)
        self.schemes_ordered = ['BPSK', 'QPSK', '8-PSK', '16-QAM']

        # Data rate per symbol (bits/symbol)
        self.bits_per_symbol = {
            'BPSK': 1,
            'QPSK': 2,
            '8-PSK': 3,
            '16-QAM': 4
        }

    def select_modulation(self, snr_db):
        """
        Select modulation scheme based on SNR

        Args:
            snr_db: Measured SNR in dB

        Returns:
            scheme: Selected modulation scheme name
        """
        # Start from highest rate and work down
        for scheme in reversed(self.schemes_ordered):
            if snr_db >= self.snr_thresholds[scheme]:
                return scheme

        # If SNR is below all thresholds, use BPSK
        return 'BPSK'

    def get_data_rate(self, scheme, symbol_rate):
        """
        Calculate data rate for given scheme

        Args:
            scheme: Modulation scheme
            symbol_rate: Symbol rate (symbols/second)

        Returns:
            data_rate: Data rate (bits/second)
        """
        return self.bits_per_symbol[scheme] * symbol_rate

    def get_spectral_efficiency(self, scheme):
        """
        Get spectral efficiency (bits/s/Hz)

        Args:
            scheme: Modulation scheme

        Returns:
            efficiency: Spectral efficiency
        """
        return self.bits_per_symbol[scheme]


class AdaptiveOFDMSimulator:
    """
    OFDM Simulator with Adaptive Modulation

    Dynamically adjusts modulation based on channel conditions
    """

    def __init__(self, adaptive_controller=None):
        """
        Initialize adaptive OFDM simulator

        Args:
            adaptive_controller: AdaptiveModulation controller
        """
        if adaptive_controller is None:
            self.adaptive_controller = AdaptiveModulation()
        else:
            self.adaptive_controller = adaptive_controller

        self.transmission_log = []

    def transmit_with_adaptation(self, bits, snr_db_sequence, chunk_size=1000):
        """
        Transmit data with adaptive modulation

        Args:
            bits: Input bit sequence
            snr_db_sequence: Sequence of SNR values (time-varying channel)
            chunk_size: Number of bits per adaptation period

        Returns:
            results: Dictionary with transmission results
        """
        # Divide bits into chunks
        num_chunks = int(np.ceil(len(bits) / chunk_size))

        received_bits_all = []
        scheme_history = []
        ber_history = []

        print(f"Adaptive Transmission: {num_chunks} chunks")

        for i in range(num_chunks):
            # Get chunk
            start_idx = i * chunk_size
            end_idx = min((i + 1) * chunk_size, len(bits))
            chunk_bits = bits[start_idx:end_idx]

            # Get current SNR
            if len(snr_db_sequence) > 1:
                current_snr = snr_db_sequence[i % len(snr_db_sequence)]
            else:
                current_snr = snr_db_sequence[0]

            # Select modulation
            scheme = self.adaptive_controller.select_modulation(current_snr)
            scheme_history.append(scheme)

            # Create modulator for this chunk
            modulator = Modulator(scheme)

            # Modulate
            symbols = modulator.modulate(chunk_bits)

            # Add noise at current SNR
            signal_power = np.mean(np.abs(symbols) ** 2)
            snr_linear = 10 ** (current_snr / 10)
            noise_variance = signal_power / snr_linear

            noise_real = np.random.normal(0, np.sqrt(noise_variance / 2), len(symbols))
            noise_imag = np.random.normal(0, np.sqrt(noise_variance / 2), len(symbols))
            noise = noise_real + 1j * noise_imag

            noisy_symbols = symbols + noise

            # Demodulate
            received_chunk = modulator.demodulate(noisy_symbols)
            received_chunk = received_chunk[:len(chunk_bits)]

            # Calculate chunk BER
            chunk_ber = calculate_ber(chunk_bits, received_chunk)
            ber_history.append(chunk_ber)

            # Accumulate
            received_bits_all.extend(received_chunk)

            # Log
            self.transmission_log.append({
                'chunk_id': i,
                'snr_db': current_snr,
                'scheme': scheme,
                'ber': chunk_ber,
                'num_bits': len(chunk_bits)
            })

            if (i + 1) % max(1, num_chunks // 10) == 0:
                print(f"  Progress: {i+1}/{num_chunks} chunks")

        # Overall statistics
        received_bits_all = np.array(received_bits_all[:len(bits)])
        overall_ber = calculate_ber(bits, received_bits_all)

        results = {
            'transmitted_bits': bits,
            'received_bits': received_bits_all,
            'overall_ber': overall_ber,
            'scheme_history': scheme_history,
            'ber_history': ber_history,
            'snr_sequence': snr_db_sequence[:num_chunks],
            'transmission_log': self.transmission_log
        }

        print(f"\nAdaptive Transmission Complete:")
        print(f"  Overall BER: {overall_ber:.6f}")
        print(f"  Schemes used: {set(scheme_history)}")

        return results

    def simulate_fading_channel(self, bits, avg_snr_db=15, snr_std_db=5,
                               num_samples=100, chunk_size=1000):
        """
        Simulate transmission over a time-varying fading channel

        Args:
            bits: Input bits
            avg_snr_db: Average SNR
            snr_std_db: SNR standard deviation (models fading depth)
            num_samples: Number of SNR samples
            chunk_size: Bits per chunk

        Returns:
            results: Transmission results
        """
        # Generate time-varying SNR sequence (log-normal fading)
        snr_db_sequence = np.random.normal(avg_snr_db, snr_std_db, num_samples)

        print(f"\nSimulating Fading Channel:")
        print(f"  Average SNR: {avg_snr_db} dB")
        print(f"  SNR std dev: {snr_std_db} dB")
        print(f"  SNR range: [{snr_db_sequence.min():.1f}, {snr_db_sequence.max():.1f}] dB")

        # Transmit with adaptation
        results = self.transmit_with_adaptation(bits, snr_db_sequence, chunk_size)

        return results


def compare_adaptive_vs_fixed(bits, snr_sequence, fixed_scheme='QPSK', chunk_size=1000):
    """
    Compare adaptive modulation vs fixed modulation

    Args:
        bits: Input bits
        snr_sequence: SNR sequence
        fixed_scheme: Fixed modulation scheme for comparison
        chunk_size: Chunk size

    Returns:
        comparison: Dictionary with results for both methods
    """
    print("="*70)
    print("Comparing Adaptive vs Fixed Modulation")
    print("="*70)

    # Adaptive transmission
    print("\n1. Adaptive Modulation:")
    adaptive_sim = AdaptiveOFDMSimulator()
    adaptive_results = adaptive_sim.transmit_with_adaptation(bits, snr_sequence, chunk_size)

    # Fixed modulation
    print(f"\n2. Fixed Modulation ({fixed_scheme}):")
    fixed_modulator = Modulator(fixed_scheme)
    num_chunks = int(np.ceil(len(bits) / chunk_size))

    received_bits_fixed = []
    for i in range(num_chunks):
        start_idx = i * chunk_size
        end_idx = min((i + 1) * chunk_size, len(bits))
        chunk_bits = bits[start_idx:end_idx]

        # Use SNR sequence
        current_snr = snr_sequence[i % len(snr_sequence)]

        # Modulate
        symbols = fixed_modulator.modulate(chunk_bits)

        # Add noise
        signal_power = np.mean(np.abs(symbols) ** 2)
        snr_linear = 10 ** (current_snr / 10)
        noise_variance = signal_power / snr_linear

        noise = (np.random.normal(0, np.sqrt(noise_variance / 2), len(symbols)) +
                1j * np.random.normal(0, np.sqrt(noise_variance / 2), len(symbols)))

        noisy_symbols = symbols + noise

        # Demodulate
        received_chunk = fixed_modulator.demodulate(noisy_symbols)
        received_bits_fixed.extend(received_chunk[:len(chunk_bits)])

    received_bits_fixed = np.array(received_bits_fixed[:len(bits)])
    fixed_ber = calculate_ber(bits, received_bits_fixed)

    print(f"  BER: {fixed_ber:.6f}")

    # Comparison
    print("\n" + "="*70)
    print("Comparison Results:")
    print("="*70)
    print(f"Adaptive Modulation BER: {adaptive_results['overall_ber']:.6f}")
    print(f"Fixed Modulation BER:    {fixed_ber:.6f}")
    print(f"Improvement factor:      {fixed_ber / max(adaptive_results['overall_ber'], 1e-10):.2f}x")

    return {
        'adaptive': adaptive_results,
        'fixed_ber': fixed_ber,
        'fixed_scheme': fixed_scheme
    }


if __name__ == "__main__":
    print("Testing Adaptive Modulation Module")
    print("="*70)

    # Test 1: SNR threshold selection
    print("\nTest 1: SNR Threshold Selection")
    print("-"*70)
    adaptive_mod = AdaptiveModulation()

    test_snrs = [0, 5, 10, 15, 20, 25]
    for snr in test_snrs:
        scheme = adaptive_mod.select_modulation(snr)
        print(f"  SNR = {snr:2d} dB → {scheme}")

    # Test 2: Adaptive transmission over fading channel
    print("\nTest 2: Fading Channel Transmission")
    print("-"*70)

    # Generate test data
    num_bits = 10000
    test_bits = np.random.randint(0, 2, num_bits)

    # Simulate
    adaptive_sim = AdaptiveOFDMSimulator()
    results = adaptive_sim.simulate_fading_channel(
        test_bits,
        avg_snr_db=15,
        snr_std_db=5,
        num_samples=50,
        chunk_size=200
    )

    print("\nScheme usage statistics:")
    from collections import Counter
    scheme_counts = Counter(results['scheme_history'])
    for scheme, count in scheme_counts.items():
        percentage = (count / len(results['scheme_history'])) * 100
        print(f"  {scheme}: {count} times ({percentage:.1f}%)")

    print("\n" + "="*70)
    print("Testing Complete!")
