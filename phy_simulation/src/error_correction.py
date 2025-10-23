"""
Error Correction Coding Module
Implements Hamming(7,4) code for forward error correction
"""

import numpy as np


class HammingCode:
    """
    Hamming(7,4) Error Correction Code

    Encodes 4 data bits into 7 coded bits with single error correction capability.
    Uses systematic encoding: [d1, d2, d3, d4, p1, p2, p3]
    where d1-d4 are data bits and p1-p3 are parity bits.
    """

    def __init__(self):
        """Initialize Hamming(7,4) encoder/decoder with generator and parity check matrices"""

        # Generator matrix G (4x7) - systematic form
        # Each row represents encoding of one data bit
        self.G = np.array([
            [1, 0, 0, 0, 1, 1, 0],  # d1
            [0, 1, 0, 0, 1, 0, 1],  # d2
            [0, 0, 1, 0, 0, 1, 1],  # d3
            [0, 0, 0, 1, 1, 1, 1]   # d4
        ], dtype=int)

        # Parity check matrix H (3x7)
        # Used for syndrome calculation during decoding
        self.H = np.array([
            [1, 1, 0, 1, 1, 0, 0],  # p1 check
            [1, 0, 1, 1, 0, 1, 0],  # p2 check
            [0, 1, 1, 1, 0, 0, 1]   # p3 check
        ], dtype=int)

        # Syndrome lookup table for error correction
        # Maps syndrome to error position (1-indexed, 0 means no error)
        self.syndrome_table = {
            (0, 0, 0): 0,  # No error
            (1, 1, 0): 1,  # Error in position 1
            (1, 0, 1): 2,  # Error in position 2
            (0, 1, 1): 3,  # Error in position 3
            (1, 1, 1): 4,  # Error in position 4
            (1, 0, 0): 5,  # Error in position 5 (parity)
            (0, 1, 0): 6,  # Error in position 6 (parity)
            (0, 0, 1): 7   # Error in position 7 (parity)
        }

    def encode(self, data_bits):
        """
        Encode data bits using Hamming(7,4) code

        Args:
            data_bits: 1D array of data bits (length must be multiple of 4)

        Returns:
            coded_bits: 1D array of coded bits (length = len(data_bits) * 7 / 4)

        Example:
            >>> encoder = HammingCode()
            >>> data = np.array([1, 0, 1, 1])  # 4 data bits
            >>> coded = encoder.encode(data)   # Returns 7 coded bits
        """

        # Ensure input length is multiple of 4
        if len(data_bits) % 4 != 0:
            # Pad with zeros to make it multiple of 4
            pad_len = 4 - (len(data_bits) % 4)
            data_bits = np.concatenate([data_bits, np.zeros(pad_len, dtype=int)])

        # Reshape into blocks of 4 bits
        num_blocks = len(data_bits) // 4
        data_blocks = data_bits.reshape(num_blocks, 4)

        # Encode each block: codeword = data * G (mod 2)
        coded_blocks = []
        for block in data_blocks:
            codeword = np.dot(block, self.G) % 2
            coded_blocks.append(codeword)

        # Flatten back to 1D array
        coded_bits = np.array(coded_blocks).flatten()

        return coded_bits

    def decode(self, coded_bits, correct_errors=True):
        """
        Decode Hamming(7,4) coded bits with optional error correction

        Args:
            coded_bits: 1D array of received coded bits (length must be multiple of 7)
            correct_errors: If True, attempts to correct single-bit errors

        Returns:
            decoded_bits: 1D array of decoded data bits (length = len(coded_bits) * 4 / 7)
            num_errors_corrected: Number of errors detected and corrected

        Example:
            >>> decoder = HammingCode()
            >>> received = np.array([1, 0, 1, 1, 0, 1, 0])  # 7 received bits
            >>> decoded, errors = decoder.decode(received)   # Returns 4 data bits + error count
        """

        # Ensure input length is multiple of 7
        if len(coded_bits) % 7 != 0:
            # Truncate to nearest multiple of 7
            coded_bits = coded_bits[:-(len(coded_bits) % 7)]

        if len(coded_bits) == 0:
            return np.array([]), 0

        # Reshape into blocks of 7 bits
        num_blocks = len(coded_bits) // 7
        coded_blocks = coded_bits.reshape(num_blocks, 7)

        decoded_blocks = []
        num_errors_corrected = 0

        for block in coded_blocks:
            # Calculate syndrome: s = H * r^T (mod 2)
            syndrome = np.dot(self.H, block) % 2
            syndrome_tuple = tuple(syndrome)

            # Check for errors
            if syndrome_tuple != (0, 0, 0):
                if correct_errors and syndrome_tuple in self.syndrome_table:
                    # Single error detected - correct it
                    error_pos = self.syndrome_table[syndrome_tuple]
                    if error_pos > 0:
                        block = block.copy()
                        block[error_pos - 1] ^= 1  # Flip the error bit
                        num_errors_corrected += 1
                # else: Error detected but not correctable (double error)

            # Extract data bits (first 4 bits in systematic encoding)
            decoded_blocks.append(block[:4])

        # Flatten back to 1D array
        decoded_bits = np.array(decoded_blocks).flatten()

        return decoded_bits, num_errors_corrected

    def calculate_coding_rate(self):
        """
        Calculate the coding rate (R = k/n)

        Returns:
            rate: Coding rate (4/7 ≈ 0.571 for Hamming(7,4))
        """
        return 4.0 / 7.0

    def calculate_theoretical_ber(self, uncoded_ber):
        """
        Estimate coded BER assuming single error correction

        For Hamming(7,4):
        - Can correct 1 error per codeword
        - 2 or more errors cause decoding failure

        Args:
            uncoded_ber: BER of uncoded transmission

        Returns:
            coded_ber: Approximate BER after error correction

        Note: This is a simplified approximation assuming independent bit errors
        """
        p = uncoded_ber  # Probability of bit error

        # Probability of 0 or 1 error in 7 bits (correctable cases)
        p_0_errors = (1 - p) ** 7
        p_1_error = 7 * p * (1 - p) ** 6
        p_correctable = p_0_errors + p_1_error

        # Approximate coded BER (assumes uniform distribution of errors)
        # If correctable: BER ≈ 0
        # If 2+ errors: BER ≈ original
        coded_ber = (1 - p_correctable) * p

        return coded_ber


def compare_coded_uncoded_ber(modulation_scheme, snr_db_range, num_bits=10000):
    """
    Compare BER performance of coded vs uncoded transmission

    Args:
        modulation_scheme: String ('BPSK', 'QPSK', etc.)
        snr_db_range: Array of SNR values in dB
        num_bits: Number of bits to test (should be multiple of 4)

    Returns:
        snr_values: Array of SNR values
        uncoded_ber: Array of uncoded BER values
        coded_ber: Array of coded BER values
        coding_gain_db: Approximate coding gain in dB
    """

    from modulation import Modulator

    # Ensure num_bits is multiple of 4
    num_bits = (num_bits // 4) * 4

    hamming = HammingCode()
    modulator = Modulator(modulation_scheme)

    uncoded_ber_values = []
    coded_ber_values = []

    for snr_db in snr_db_range:
        # Generate random test data
        test_bits = np.random.randint(0, 2, num_bits)

        # --- Uncoded transmission ---
        symbols = modulator.modulate(test_bits)

        # Add AWGN noise
        signal_power = np.mean(np.abs(symbols) ** 2)
        snr_linear = 10 ** (snr_db / 10)
        noise_var = signal_power / snr_linear
        noise = (np.random.normal(0, np.sqrt(noise_var/2), len(symbols)) +
                1j * np.random.normal(0, np.sqrt(noise_var/2), len(symbols)))
        noisy_symbols = symbols + noise

        # Demodulate
        uncoded_received = modulator.demodulate(noisy_symbols)
        uncoded_errors = np.sum(test_bits != uncoded_received)
        uncoded_ber = uncoded_errors / num_bits

        # --- Coded transmission ---
        # Encode with Hamming
        coded_bits = hamming.encode(test_bits)

        # Modulate coded bits
        coded_symbols = modulator.modulate(coded_bits)

        # Add AWGN noise (same SNR)
        signal_power_coded = np.mean(np.abs(coded_symbols) ** 2)
        noise_var_coded = signal_power_coded / snr_linear
        noise_coded = (np.random.normal(0, np.sqrt(noise_var_coded/2), len(coded_symbols)) +
                      1j * np.random.normal(0, np.sqrt(noise_var_coded/2), len(coded_symbols)))
        noisy_coded_symbols = coded_symbols + noise_coded

        # Demodulate
        received_coded_bits = modulator.demodulate(noisy_coded_symbols)

        # Decode with error correction
        decoded_bits, errors_corrected = hamming.decode(received_coded_bits, correct_errors=True)

        # Calculate BER on original data bits
        min_len = min(len(test_bits), len(decoded_bits))
        coded_errors = np.sum(test_bits[:min_len] != decoded_bits[:min_len])
        coded_ber = coded_errors / min_len

        uncoded_ber_values.append(uncoded_ber)
        coded_ber_values.append(coded_ber)

    # Calculate approximate coding gain (SNR difference for same BER)
    # Find SNR where uncoded BER = 1e-3
    target_ber = 1e-3
    try:
        uncoded_snr_for_target = np.interp(target_ber, uncoded_ber_values[::-1], snr_db_range[::-1])
        coded_snr_for_target = np.interp(target_ber, coded_ber_values[::-1], snr_db_range[::-1])
        coding_gain_db = uncoded_snr_for_target - coded_snr_for_target
    except:
        coding_gain_db = 0.0

    return snr_db_range, np.array(uncoded_ber_values), np.array(coded_ber_values), coding_gain_db


if __name__ == "__main__":
    # Test the Hamming encoder/decoder
    print("Testing Hamming(7,4) Code")
    print("=" * 50)

    hamming = HammingCode()

    # Test 1: Basic encoding/decoding
    print("\nTest 1: Basic encoding/decoding")
    data = np.array([1, 0, 1, 1])
    print(f"Original data: {data}")

    encoded = hamming.encode(data)
    print(f"Encoded (7 bits): {encoded}")

    decoded, errors = hamming.decode(encoded)
    print(f"Decoded data: {decoded}")
    print(f"Errors corrected: {errors}")
    print(f"Match: {np.array_equal(data, decoded)}")

    # Test 2: Single error correction
    print("\nTest 2: Single error correction")
    encoded_with_error = encoded.copy()
    encoded_with_error[2] ^= 1  # Flip bit at position 2
    print(f"Encoded with error: {encoded_with_error}")

    decoded_corrected, errors_corrected = hamming.decode(encoded_with_error)
    print(f"Decoded (corrected): {decoded_corrected}")
    print(f"Errors corrected: {errors_corrected}")
    print(f"Match after correction: {np.array_equal(data, decoded_corrected)}")

    print("\n" + "=" * 50)
    print(f"Coding rate: {hamming.calculate_coding_rate():.3f}")
    print("Hamming(7,4) code test completed!")
