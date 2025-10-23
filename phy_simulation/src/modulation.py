"""
Modulation and Demodulation Module
Implements BPSK, QPSK, 8-PSK, and 16-QAM modulation schemes
"""

import numpy as np


class Modulator:
    """Base class for all modulation schemes"""

    def __init__(self, scheme='QPSK'):
        """
        Initialize modulator with specified scheme

        Args:
            scheme: Modulation scheme ('BPSK', 'QPSK', '8-PSK', '16-QAM')
        """
        self.scheme = scheme
        self.constellation = self._generate_constellation()
        self.bits_per_symbol = self._get_bits_per_symbol()

    def _get_bits_per_symbol(self):
        """Return bits per symbol for each modulation scheme"""
        bits_map = {
            'BPSK': 1,
            'QPSK': 2,
            '8-PSK': 3,
            '16-QAM': 4
        }
        return bits_map[self.scheme]

    def _generate_constellation(self):
        """Generate constellation points for the modulation scheme"""
        if self.scheme == 'BPSK':
            # BPSK: 0 -> +1, 1 -> -1
            return np.array([1+0j, -1+0j])

        elif self.scheme == 'QPSK':
            # QPSK: Gray coded
            # 00 -> (+1,+1), 01 -> (-1,+1), 11 -> (-1,-1), 10 -> (+1,-1)
            return np.array([
                1+1j,   # 00
                -1+1j,  # 01
                1-1j,   # 10
                -1-1j   # 11
            ]) / np.sqrt(2)  # Normalize to unit average power

        elif self.scheme == '8-PSK':
            # 8-PSK: Gray coded
            constellation = []
            gray_map = [0, 1, 3, 2, 6, 7, 5, 4]  # Gray code mapping
            for i in range(8):
                angle = 2 * np.pi * gray_map[i] / 8 + np.pi/8
                constellation.append(np.exp(1j * angle))
            return np.array(constellation)

        elif self.scheme == '16-QAM':
            # 16-QAM: Gray coded
            # Constellation points: ±1, ±3 on both I and Q
            constellation = []
            gray_map_4 = [0, 1, 3, 2]  # Gray code for 2 bits

            for i in range(4):
                for q in range(4):
                    I = 2 * gray_map_4[i] - 3  # Maps to -3, -1, +1, +3
                    Q = 2 * gray_map_4[q] - 3
                    constellation.append(I + 1j*Q)

            constellation = np.array(constellation)
            # Normalize to unit average power
            avg_power = np.mean(np.abs(constellation)**2)
            return constellation / np.sqrt(avg_power)

        else:
            raise ValueError(f"Unknown modulation scheme: {self.scheme}")

    def modulate(self, bits):
        """
        Modulate bit stream to symbols

        Args:
            bits: numpy array of bits (0 or 1)

        Returns:
            symbols: numpy array of complex symbols
        """
        # Pad bits if necessary
        num_symbols = int(np.ceil(len(bits) / self.bits_per_symbol))
        padded_bits = np.zeros(num_symbols * self.bits_per_symbol, dtype=int)
        padded_bits[:len(bits)] = bits

        # Reshape to symbols
        bit_groups = padded_bits.reshape(-1, self.bits_per_symbol)

        # Convert bit groups to symbol indices
        indices = np.array([int(''.join(map(str, bg)), 2) for bg in bit_groups])

        # Map to constellation
        symbols = self.constellation[indices]

        return symbols

    def demodulate(self, received_symbols):
        """
        Demodulate symbols to bits using minimum distance decision rule

        Args:
            received_symbols: numpy array of received complex symbols

        Returns:
            bits: numpy array of decoded bits
        """
        bits = []

        for symbol in received_symbols:
            # Calculate Euclidean distance to all constellation points
            distances = np.abs(self.constellation - symbol)

            # Find minimum distance (Maximum Likelihood decision)
            min_idx = np.argmin(distances)

            # Convert index to bits
            bit_str = format(min_idx, f'0{self.bits_per_symbol}b')
            bits.extend([int(b) for b in bit_str])

        return np.array(bits)

    def get_ideal_constellation(self):
        """Return ideal constellation points for plotting"""
        return self.constellation

    def get_scheme_name(self):
        """Return scheme name"""
        return self.scheme

    def get_bits_per_symbol(self):
        """Return bits per symbol"""
        return self.bits_per_symbol


def calculate_ber(transmitted_bits, received_bits):
    """
    Calculate Bit Error Rate

    Args:
        transmitted_bits: Original bit sequence
        received_bits: Received bit sequence

    Returns:
        ber: Bit Error Rate (ratio of errors to total bits)
    """
    # Ensure same length
    min_len = min(len(transmitted_bits), len(received_bits))
    errors = np.sum(transmitted_bits[:min_len] != received_bits[:min_len])
    ber = errors / min_len
    return ber


def calculate_ser(transmitted_symbols, received_symbols, modulator):
    """
    Calculate Symbol Error Rate

    Args:
        transmitted_symbols: Original symbol sequence
        received_symbols: Received symbol sequence
        modulator: Modulator object

    Returns:
        ser: Symbol Error Rate
    """
    # Decode received symbols
    decoded_indices = []
    for symbol in received_symbols:
        distances = np.abs(modulator.constellation - symbol)
        decoded_indices.append(np.argmin(distances))

    # Original symbol indices
    original_indices = []
    for symbol in transmitted_symbols:
        distances = np.abs(modulator.constellation - symbol)
        original_indices.append(np.argmin(distances))

    # Calculate errors
    errors = np.sum(np.array(decoded_indices) != np.array(original_indices))
    ser = errors / len(transmitted_symbols)

    return ser


if __name__ == "__main__":
    # Test all modulation schemes
    print("Testing Modulation Schemes...")

    schemes = ['BPSK', 'QPSK', '8-PSK', '16-QAM']
    test_bits = np.random.randint(0, 2, 100)

    for scheme in schemes:
        print(f"\n{scheme}:")
        mod = Modulator(scheme)
        print(f"  Bits per symbol: {mod.get_bits_per_symbol()}")
        print(f"  Constellation size: {len(mod.constellation)}")

        # Test modulation
        symbols = mod.modulate(test_bits)
        print(f"  Number of symbols: {len(symbols)}")

        # Test demodulation (no noise)
        demod_bits = mod.demodulate(symbols)
        ber = calculate_ber(test_bits, demod_bits[:len(test_bits)])
        print(f"  BER (no noise): {ber}")

        # Print first few constellation points
        print(f"  First 3 constellation points:")
        for i, point in enumerate(mod.constellation[:3]):
            print(f"    {i}: {point:.4f}")
