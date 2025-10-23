"""
Image Processing Module
Handles conversion between images and bit streams
"""

import numpy as np
from PIL import Image
import os


def image_to_bits(image_path):
    """
    Convert image to bit stream

    Args:
        image_path: Path to input image

    Returns:
        bits: numpy array of bits (0 or 1)
        metadata: Dictionary containing image size, shape, and datatype
    """
    # Load image
    img = Image.open(image_path)

    # Convert to RGB if necessary
    if img.mode != 'RGB':
        img = img.convert('RGB')

    # Convert to numpy array
    img_array = np.array(img, dtype=np.uint8)

    # Store metadata
    metadata = {
        'shape': img_array.shape,  # (height, width, channels)
        'dtype': str(img_array.dtype),
        'mode': 'RGB'
    }

    # Flatten to 1D array
    img_flat = img_array.flatten()

    # Convert each byte to 8 bits
    bits = np.unpackbits(img_flat)

    return bits, metadata


def bits_to_image(bits, metadata, output_path=None):
    """
    Convert bit stream back to image

    Args:
        bits: numpy array of bits
        metadata: Dictionary with shape, dtype info
        output_path: Optional path to save image

    Returns:
        img: PIL Image object
    """
    # Calculate expected number of bits
    shape = metadata['shape']
    expected_bits = np.prod(shape) * 8

    # Truncate or pad bits if necessary
    if len(bits) > expected_bits:
        bits = bits[:expected_bits]
    elif len(bits) < expected_bits:
        # Pad with zeros
        bits = np.pad(bits, (0, expected_bits - len(bits)), 'constant')

    # Convert bits back to bytes
    img_flat = np.packbits(bits)

    # Reshape to original image shape
    try:
        img_array = img_flat.reshape(shape)
    except ValueError:
        print(f"Warning: Cannot reshape to original shape. Using best fit.")
        # Calculate best fit shape
        total_pixels = len(img_flat) // 3
        height = int(np.sqrt(total_pixels))
        width = total_pixels // height
        img_array = img_flat[:height*width*3].reshape(height, width, 3)

    # Create PIL Image
    img = Image.fromarray(img_array.astype(np.uint8), mode=metadata['mode'])

    # Save if output path provided
    if output_path:
        img.save(output_path)

    return img


def calculate_image_metrics(original_bits, received_bits):
    """
    Calculate image quality metrics

    Args:
        original_bits: Original bit sequence
        received_bits: Received bit sequence

    Returns:
        metrics: Dictionary with BER, total_bits, error_bits
    """
    # Ensure same length
    min_len = min(len(original_bits), len(received_bits))
    errors = np.sum(original_bits[:min_len] != received_bits[:min_len])

    metrics = {
        'ber': errors / min_len,
        'total_bits': min_len,
        'error_bits': errors,
        'error_rate_percent': (errors / min_len) * 100
    }

    return metrics


def calculate_psnr(original_image_path, received_image_path):
    """
    Calculate Peak Signal-to-Noise Ratio between two images

    PSNR = 20 * log10(MAX) - 10 * log10(MSE)

    Args:
        original_image_path: Path to original image
        received_image_path: Path to received image

    Returns:
        psnr: PSNR value in dB
    """
    # Load images
    img1 = np.array(Image.open(original_image_path).convert('RGB'), dtype=np.float64)
    img2 = np.array(Image.open(received_image_path).convert('RGB'), dtype=np.float64)

    # Ensure same size
    if img1.shape != img2.shape:
        # Resize img2 to match img1
        img2_pil = Image.fromarray(img2.astype(np.uint8))
        img2_pil = img2_pil.resize((img1.shape[1], img1.shape[0]))
        img2 = np.array(img2_pil, dtype=np.float64)

    # Calculate MSE
    mse = np.mean((img1 - img2) ** 2)

    if mse == 0:
        return float('inf')  # Perfect match

    # Calculate PSNR
    max_pixel = 255.0
    psnr = 20 * np.log10(max_pixel) - 10 * np.log10(mse)

    return psnr


def create_sample_image(width=640, height=480, output_path='test_image.png'):
    """
    Create a sample colorful test image

    Args:
        width: Image width
        height: Image height
        output_path: Path to save image

    Returns:
        image_path: Path to saved image
    """
    # Create a colorful gradient image
    img_array = np.zeros((height, width, 3), dtype=np.uint8)

    for i in range(height):
        for j in range(width):
            # Red channel: horizontal gradient
            img_array[i, j, 0] = int(255 * j / width)
            # Green channel: vertical gradient
            img_array[i, j, 1] = int(255 * i / height)
            # Blue channel: diagonal pattern
            img_array[i, j, 2] = int(255 * ((i + j) % 256) / 256)

    # Create PIL Image
    img = Image.fromarray(img_array, mode='RGB')
    img.save(output_path)

    return output_path


if __name__ == "__main__":
    print("Testing Image Processing Module...")

    # Create sample image
    print("\n1. Creating sample image...")
    test_img_path = 'test_sample.png'
    create_sample_image(320, 240, test_img_path)
    print(f"   Sample image created: {test_img_path}")

    # Convert to bits
    print("\n2. Converting image to bits...")
    bits, metadata = image_to_bits(test_img_path)
    print(f"   Image shape: {metadata['shape']}")
    print(f"   Total bits: {len(bits)}")
    print(f"   First 32 bits: {bits[:32]}")

    # Simulate some bit errors
    print("\n3. Simulating bit errors...")
    received_bits = bits.copy()
    num_errors = 100
    error_indices = np.random.choice(len(bits), num_errors, replace=False)
    received_bits[error_indices] = 1 - received_bits[error_indices]
    print(f"   Introduced {num_errors} bit errors")

    # Convert back to image
    print("\n4. Converting bits back to image...")
    output_img_path = 'test_received.png'
    received_img = bits_to_image(received_bits, metadata, output_img_path)
    print(f"   Received image saved: {output_img_path}")

    # Calculate metrics
    print("\n5. Calculating metrics...")
    metrics = calculate_image_metrics(bits, received_bits)
    print(f"   BER: {metrics['ber']:.6f}")
    print(f"   Error rate: {metrics['error_rate_percent']:.4f}%")
    print(f"   Total errors: {metrics['error_bits']}/{metrics['total_bits']}")

    # Calculate PSNR if both images exist
    if os.path.exists(test_img_path) and os.path.exists(output_img_path):
        psnr = calculate_psnr(test_img_path, output_img_path)
        print(f"   PSNR: {psnr:.2f} dB")

    # Clean up
    print("\n6. Cleaning up test files...")
    for f in [test_img_path, output_img_path]:
        if os.path.exists(f):
            os.remove(f)
    print("   Done!")
