"""
Channel Models Module
Implements Friis free-space path loss, Two-ray ground reflection, and AWGN
"""

import numpy as np


class ChannelModel:
    """Base class for channel models"""

    def __init__(self, model_type='friis'):
        """
        Initialize channel model

        Args:
            model_type: 'friis' or 'two-ray'
        """
        self.model_type = model_type

    def calculate_path_loss(self, distance, frequency, tx_antenna_gain=1.0,
                           rx_antenna_gain=1.0, tx_height=1.5, rx_height=1.5):
        """
        Calculate path loss based on model type

        Args:
            distance: Distance between TX and RX (meters)
            frequency: Carrier frequency (Hz)
            tx_antenna_gain: Transmit antenna gain (linear)
            rx_antenna_gain: Receive antenna gain (linear)
            tx_height: Transmit antenna height (meters) - for two-ray model
            rx_height: Receive antenna height (meters) - for two-ray model

        Returns:
            path_loss_db: Path loss in dB
        """
        if self.model_type == 'friis':
            return self._friis_path_loss(distance, frequency, tx_antenna_gain, rx_antenna_gain)
        elif self.model_type == 'two-ray':
            return self._two_ray_path_loss(distance, frequency, tx_antenna_gain,
                                          rx_antenna_gain, tx_height, rx_height)
        else:
            raise ValueError(f"Unknown channel model: {self.model_type}")

    def _friis_path_loss(self, distance, frequency, tx_gain, rx_gain):
        """
        Friis Free-Space Path Loss Formula

        FSPL(dB) = 20*log10(d) + 20*log10(f) + 20*log10(4π/c) - Gt(dB) - Gr(dB)

        Args:
            distance: Distance (meters)
            frequency: Frequency (Hz)
            tx_gain: TX antenna gain (linear)
            rx_gain: RX antenna gain (linear)

        Returns:
            path_loss_db: Path loss in dB
        """
        c = 3e8  # Speed of light (m/s)

        if distance == 0:
            return 0.0

        # Convert gains to dB
        tx_gain_db = 10 * np.log10(tx_gain) if tx_gain > 0 else 0
        rx_gain_db = 10 * np.log10(rx_gain) if rx_gain > 0 else 0

        # Calculate wavelength
        wavelength = c / frequency

        # Friis formula
        path_loss_db = 20 * np.log10(distance) + 20 * np.log10(frequency) + \
                      20 * np.log10(4 * np.pi / c) - tx_gain_db - rx_gain_db

        return path_loss_db

    def _two_ray_path_loss(self, distance, frequency, tx_gain, rx_gain,
                          tx_height, rx_height):
        """
        Two-Ray Ground Reflection Model

        For large distances (d >> ht * hr / λ):
        Pr/Pt = Gt * Gr * ht^2 * hr^2 / d^4

        Args:
            distance: Distance (meters)
            frequency: Frequency (Hz)
            tx_gain, rx_gain: Antenna gains (linear)
            tx_height: TX antenna height (meters)
            rx_height: RX antenna height (meters)

        Returns:
            path_loss_db: Path loss in dB
        """
        c = 3e8  # Speed of light
        wavelength = c / frequency

        # Critical distance where two-ray model becomes valid
        critical_distance = (4 * np.pi * tx_height * rx_height) / wavelength

        if distance < critical_distance:
            # Use Friis model for short distances
            return self._friis_path_loss(distance, frequency, tx_gain, rx_gain)

        # Two-ray formula
        # Path loss = Pt/Pr = d^4 / (Gt * Gr * ht^2 * hr^2)
        tx_gain_db = 10 * np.log10(tx_gain) if tx_gain > 0 else 0
        rx_gain_db = 10 * np.log10(rx_gain) if rx_gain > 0 else 0

        path_loss_db = 40 * np.log10(distance) - tx_gain_db - rx_gain_db - \
                      20 * np.log10(tx_height) - 20 * np.log10(rx_height)

        return path_loss_db


def friis_received_power(tx_power_dbm, distance, frequency, num_subcarriers=64,
                        tx_gain=1.0, rx_gain=1.0):
    """
    Calculate received power using Friis equation

    Args:
        tx_power_dbm: Transmit power (dBm)
        distance: Distance (meters)
        frequency: Carrier frequency (Hz)
        num_subcarriers: Total number of OFDM subcarriers
        tx_gain: TX antenna gain (linear)
        rx_gain: RX antenna gain (linear)

    Returns:
        fspl_db: Free-space path loss (dB)
        rx_power_total_dbm: Total received power (dBm)
        rx_power_per_subcarrier_dbm: Per-subcarrier received power (dBm)
    """
    channel = ChannelModel('friis')
    fspl_db = channel.calculate_path_loss(distance, frequency, tx_gain, rx_gain)

    # Calculate received power
    rx_power_total_dbm = tx_power_dbm - fspl_db

    # Per-subcarrier power (evenly distributed across all 64 subcarriers)
    rx_power_per_subcarrier_dbm = rx_power_total_dbm - 10 * np.log10(num_subcarriers)

    return fspl_db, rx_power_total_dbm, rx_power_per_subcarrier_dbm


def two_ray_received_power(tx_power_dbm, distance, frequency, num_subcarriers=64,
                          tx_gain=1.0, rx_gain=1.0, tx_height=1.5, rx_height=1.5):
    """
    Calculate received power using Two-Ray model

    Args:
        tx_power_dbm: Transmit power (dBm)
        distance: Distance (meters)
        frequency: Carrier frequency (Hz)
        num_subcarriers: Total number of OFDM subcarriers
        tx_gain, rx_gain: Antenna gains (linear)
        tx_height, rx_height: Antenna heights (meters)

    Returns:
        path_loss_db: Path loss (dB)
        rx_power_total_dbm: Total received power (dBm)
        rx_power_per_subcarrier_dbm: Per-subcarrier received power (dBm)
    """
    channel = ChannelModel('two-ray')
    path_loss_db = channel.calculate_path_loss(distance, frequency, tx_gain, rx_gain,
                                              tx_height, rx_height)

    rx_power_total_dbm = tx_power_dbm - path_loss_db
    rx_power_per_subcarrier_dbm = rx_power_total_dbm - 10 * np.log10(num_subcarriers)

    return path_loss_db, rx_power_total_dbm, rx_power_per_subcarrier_dbm


def add_awgn_per_subcarrier(symbols, rx_power_per_subcarrier_dbm, noise_power_dbm):
    """
    Add Additive White Gaussian Noise to received symbols

    Args:
        symbols: Transmitted complex symbols
        rx_power_per_subcarrier_dbm: Received signal power per subcarrier (dBm)
        noise_power_dbm: Noise power per subcarrier (dBm)

    Returns:
        noisy_symbols: Symbols with AWGN added
        snr_db: SNR in dB
    """
    # Calculate SNR
    snr_db = rx_power_per_subcarrier_dbm - noise_power_dbm

    # Convert SNR from dB to linear
    snr_linear = 10 ** (snr_db / 10)

    # Calculate signal power (average power of symbols)
    signal_power = np.mean(np.abs(symbols) ** 2)

    # Calculate noise variance: σ² = signal_power / SNR
    noise_variance = signal_power / snr_linear

    # Generate complex Gaussian noise: N ~ CN(0, σ²)
    # Real and imaginary parts each have variance σ²/2
    noise_real = np.random.normal(0, np.sqrt(noise_variance / 2), len(symbols))
    noise_imag = np.random.normal(0, np.sqrt(noise_variance / 2), len(symbols))
    noise = noise_real + 1j * noise_imag

    # Add noise to symbols
    noisy_symbols = symbols + noise

    return noisy_symbols, snr_db


def calculate_thermal_noise_power(temperature=290, bandwidth=20e6, num_subcarriers=64,
                                  noise_figure_db=6):
    """
    Calculate thermal noise power

    N = k * T * B * NF

    Args:
        temperature: Temperature in Kelvin (default 290K = 17°C)
        bandwidth: Total bandwidth (Hz)
        num_subcarriers: Number of subcarriers
        noise_figure_db: Receiver noise figure (dB)

    Returns:
        noise_power_total_dbm: Total noise power (dBm)
        noise_power_per_subcarrier_dbm: Noise power per subcarrier (dBm)
    """
    k_boltzmann = 1.38e-23  # Boltzmann constant (J/K)

    # Thermal noise power per Hz: N0 = k * T
    n0 = k_boltzmann * temperature  # W/Hz

    # Total noise power: N = N0 * B * NF
    noise_figure_linear = 10 ** (noise_figure_db / 10)
    noise_power_total_watts = n0 * bandwidth * noise_figure_linear

    # Convert to dBm
    noise_power_total_dbm = 10 * np.log10(noise_power_total_watts * 1000)

    # Per-subcarrier noise power
    noise_power_per_subcarrier_dbm = noise_power_total_dbm - 10 * np.log10(num_subcarriers)

    return noise_power_total_dbm, noise_power_per_subcarrier_dbm


if __name__ == "__main__":
    # Test channel models
    print("Testing Channel Models...")

    # Parameters
    tx_power_dbm = 20  # 20 dBm = 100 mW
    frequency = 5.8e9  # 5.8 GHz (WiFi)
    distance = 10  # 10 meters

    # Test Friis model
    print("\nFriis Free-Space Model:")
    fspl, rx_total, rx_per_sub = friis_received_power(tx_power_dbm, distance, frequency)
    print(f"  Distance: {distance} m")
    print(f"  FSPL: {fspl:.2f} dB")
    print(f"  RX Total Power: {rx_total:.2f} dBm")
    print(f"  RX Power per subcarrier: {rx_per_sub:.2f} dBm")

    # Test Two-Ray model
    print("\nTwo-Ray Ground Reflection Model:")
    pl, rx_total_2r, rx_per_sub_2r = two_ray_received_power(
        tx_power_dbm, distance, frequency, tx_height=1.5, rx_height=1.5
    )
    print(f"  Distance: {distance} m")
    print(f"  Path Loss: {pl:.2f} dB")
    print(f"  RX Total Power: {rx_total_2r:.2f} dBm")
    print(f"  RX Power per subcarrier: {rx_per_sub_2r:.2f} dBm")

    # Test AWGN
    print("\nAWGN Noise:")
    noise_total, noise_per_sub = calculate_thermal_noise_power()
    print(f"  Total noise power: {noise_total:.2f} dBm")
    print(f"  Noise power per subcarrier: {noise_per_sub:.2f} dBm")
    print(f"  SNR: {rx_per_sub - noise_per_sub:.2f} dB")

    # Test adding noise to symbols
    test_symbols = np.array([1+1j, -1+1j, 1-1j, -1-1j]) / np.sqrt(2)
    noisy_symbols, snr_db = add_awgn_per_subcarrier(test_symbols, rx_per_sub, noise_per_sub)
    print(f"\nNoise addition test:")
    print(f"  Original symbols: {test_symbols}")
    print(f"  Noisy symbols: {noisy_symbols}")
    print(f"  SNR: {snr_db:.2f} dB")


class ChannelEstimationError:
    """
    Model imperfect Channel State Information (CSI)

    In practice, the receiver does not have perfect knowledge of the channel response.
    This class models channel estimation errors by perturbing the estimated channel
    coefficients with random noise or bias.
    """

    def __init__(self, error_type='gaussian', error_variance=0.01):
        """
        Initialize channel estimation error model

        Args:
            error_type: Type of estimation error
                       - 'gaussian': Zero-mean Gaussian error
                       - 'biased': Constant bias + Gaussian error
            error_variance: Variance of the estimation error (linear scale)
        """
        self.error_type = error_type
        self.error_variance = error_variance

    def add_estimation_error(self, true_channel_response, bias=0.0):
        """
        Add estimation error to true channel response

        Args:
            true_channel_response: True channel coefficients (complex array)
            bias: Constant bias to add (linear scale, default 0.0)

        Returns:
            estimated_channel: Estimated channel with errors
            estimation_error: The error added (for analysis)
        """

        if self.error_type == 'gaussian':
            # Zero-mean complex Gaussian error
            # Real and imaginary parts are independent Gaussian
            error_real = np.random.normal(0, np.sqrt(self.error_variance/2),
                                         len(true_channel_response))
            error_imag = np.random.normal(0, np.sqrt(self.error_variance/2),
                                         len(true_channel_response))
            estimation_error = error_real + 1j * error_imag

        elif self.error_type == 'biased':
            # Constant bias + Gaussian error
            error_real = bias + np.random.normal(0, np.sqrt(self.error_variance/2),
                                                len(true_channel_response))
            error_imag = np.random.normal(0, np.sqrt(self.error_variance/2),
                                         len(true_channel_response))
            estimation_error = error_real + 1j * error_imag

        else:
            raise ValueError(f"Unknown error type: {self.error_type}")

        # Add error to true channel
        estimated_channel = true_channel_response + estimation_error

        return estimated_channel, estimation_error

    def calculate_mse(self, true_channel, estimated_channel):
        """
        Calculate Mean Squared Error between true and estimated channel

        Args:
            true_channel: True channel coefficients
            estimated_channel: Estimated channel coefficients

        Returns:
            mse: Mean squared error (linear scale)
            mse_db: MSE in dB
        """
        error = estimated_channel - true_channel
        mse = np.mean(np.abs(error) ** 2)
        mse_db = 10 * np.log10(mse) if mse > 0 else -np.inf

        return mse, mse_db


def equalize_with_imperfect_csi(received_symbols, estimated_channel):
    """
    Perform zero-forcing equalization with imperfect CSI

    In OFDM, each subcarrier can be equalized independently:
        y = h * x + n
        x_hat = y / h_est

    Args:
        received_symbols: Received symbols (complex array)
        estimated_channel: Estimated channel response (complex array, one per subcarrier)

    Returns:
        equalized_symbols: Equalized symbols
    """

    # Avoid division by zero
    estimated_channel = np.where(np.abs(estimated_channel) < 1e-10,
                                 1e-10 + 0j, estimated_channel)

    # Zero-forcing equalization: divide by estimated channel
    equalized_symbols = received_symbols / estimated_channel

    return equalized_symbols


def simulate_csi_error_impact(modulation_scheme, snr_db, csi_error_variance,
                              num_symbols=1000):
    """
    Simulate impact of imperfect CSI on BER performance

    Args:
        modulation_scheme: Modulation scheme ('BPSK', 'QPSK', etc.)
        snr_db: Signal-to-Noise Ratio in dB
        csi_error_variance: Variance of channel estimation error
        num_symbols: Number of symbols to simulate

    Returns:
        ber_perfect_csi: BER with perfect CSI
        ber_imperfect_csi: BER with imperfect CSI
        ber_degradation_db: BER degradation in dB
    """

    from modulation import Modulator

    modulator = Modulator(modulation_scheme)
    bits_per_symbol = modulator.bits_per_symbol

    # Generate random data
    num_bits = num_symbols * bits_per_symbol
    data_bits = np.random.randint(0, 2, num_bits)

    # Modulate
    tx_symbols = modulator.modulate(data_bits)

    # True channel (flat fading, one coefficient per symbol)
    # For simplicity, assume Rayleigh fading: h ~ CN(0, 1)
    true_channel = (np.random.normal(0, 1/np.sqrt(2), num_symbols) +
                   1j * np.random.normal(0, 1/np.sqrt(2), num_symbols))

    # Received signal: y = h * x + n
    signal_power = np.mean(np.abs(tx_symbols) ** 2)
    snr_linear = 10 ** (snr_db / 10)
    noise_var = signal_power / snr_linear

    noise = (np.random.normal(0, np.sqrt(noise_var/2), num_symbols) +
            1j * np.random.normal(0, np.sqrt(noise_var/2), num_symbols))

    rx_symbols = true_channel * tx_symbols + noise

    # --- Perfect CSI ---
    equalized_perfect = equalize_with_imperfect_csi(rx_symbols, true_channel)
    decoded_perfect = modulator.demodulate(equalized_perfect)
    errors_perfect = np.sum(data_bits != decoded_perfect)
    ber_perfect_csi = errors_perfect / num_bits

    # --- Imperfect CSI ---
    csi_error_model = ChannelEstimationError('gaussian', csi_error_variance)
    estimated_channel, _ = csi_error_model.add_estimation_error(true_channel)

    equalized_imperfect = equalize_with_imperfect_csi(rx_symbols, estimated_channel)
    decoded_imperfect = modulator.demodulate(equalized_imperfect)
    errors_imperfect = np.sum(data_bits != decoded_imperfect)
    ber_imperfect_csi = errors_imperfect / num_bits

    # Calculate degradation
    if ber_perfect_csi > 0 and ber_imperfect_csi > 0:
        ber_degradation_db = 10 * np.log10(ber_imperfect_csi / ber_perfect_csi)
    else:
        ber_degradation_db = 0.0

    return ber_perfect_csi, ber_imperfect_csi, ber_degradation_db
