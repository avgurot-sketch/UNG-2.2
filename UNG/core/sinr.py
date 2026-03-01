"""
SINR (Signal to Interference + Noise Ratio) calculation module.

This module provides functions for calculating SINR for Wi-Fi networks,
including FSPL, LOS, and interference from multiple access points.
"""
import numpy as np
from typing import List, Tuple
from .models import AccessPoint, Wall


# Constants
SPEED_OF_LIGHT = 3e8  # m/s
NOISE_FLOOR_DBM = -90  # dBm
WAVELENGTHS = {
    "2.4GHz": SPEED_OF_LIGHT / 2.4e9,
    "5GHz": SPEED_OF_LIGHT / 5e9,
}
FREQ_MHZ = {
    "2.4GHz": 2400,
    "5GHz": 5200,
}


def calculate_fspl(distance_km: float, frequency_mhz: float) -> float:
    """
    Calculate Free Space Path Loss.
    
    FSPL(d) = 20 * log10(d_km) + 20 * log10(f_MHz) + 32.44
    
    Args:
        distance_km: Distance in kilometers
        frequency_mhz: Frequency in MHz
    
    Returns:
        FSPL in dB
    """
    if distance_km <= 0:
        return 0
    return 20 * np.log10(distance_km) + 20 * np.log10(frequency_mhz) + 32.44


def calculate_wavelength(frequency_band: str) -> float:
    """Calculate wavelength for given frequency band."""
    return WAVELENGTHS.get(frequency_band, WAVELENGTHS["2.4GHz"])


def calculate_phase(distance_meters: float, frequency_band: str) -> float:
    """
    Calculate phase shift for given distance.
    
    phase = 2 * pi * distance / wavelength
    
    Args:
        distance_meters: Distance in meters
        frequency_band: "2.4GHz" or "5GHz"
    
    Returns:
        Phase in radians
    """
    wavelength = calculate_wavelength(frequency_band)
    return 2 * np.pi * distance_meters / wavelength


def calculate_los_field(
    ap: AccessPoint,
    px: float,
    py: float,
    walls: List[Wall],
    pixels_per_meter: float = 100.0
) -> complex:
    """
    Calculate LOS (Line of Sight) field amplitude.
    
    E_LOS = (1/r) * 10^(-L_walls/20) * e^(-j*k*r)
    
    Args:
        ap: Access point
        px: Point x coordinate (pixels)
        py: Point y coordinate (pixels)
        walls: List of walls
        pixels_per_meter: Scale factor
    
    Returns:
        Complex field amplitude
    """
    # Calculate distance
    dx = px - ap.x
    dy = py - ap.y
    distance_pixels = np.sqrt(dx**2 + dy**2)
    distance_meters = distance_pixels / pixels_per_meter
    
    # Avoid division by zero
    if distance_meters < 0.01:
        return 1.0 + 0j
    
    # Calculate wavelength
    wavelength = calculate_wavelength(ap.frequency_band)
    
    # Calculate wave number
    k = 2 * np.pi / wavelength
    
    # Calculate wall attenuation
    wall_attenuation = calculate_wall_attenuation(ap, px, py, walls, pixels_per_meter)
    
    # Calculate field amplitude
    amplitude = (1.0 / distance_meters) * (10 ** (-wall_attenuation / 20))
    
    # Calculate phase
    phase = -k * distance_meters
    
    # Return complex field
    return amplitude * (np.cos(phase) + 1j * np.sin(phase))


def calculate_wall_attenuation(
    ap: AccessPoint,
    px: float,
    py: float,
    walls: List[Wall],
    pixels_per_meter: float = 100.0
) -> float:
    """
    Calculate total wall attenuation between AP and point.
    
    Args:
        ap: Access point
        px: Point x coordinate (pixels)
        py: Point y coordinate (pixels)
        walls: List of walls
        pixels_per_meter: Scale factor
    
    Returns:
        Total attenuation in dB
    """
    from .calculator import count_wall_crossings
    
    total_attenuation = count_wall_crossings(
        px, py, ap.x, ap.y, walls, ap.frequency_band
    )
    
    return total_attenuation


def calculate_total_field(
    ap: AccessPoint,
    px: float,
    py: float,
    walls: List[Wall],
    pixels_per_meter: float = 100.0,
    include_reflections: bool = False
) -> complex:
    """
    Calculate total field (LOS + reflections).
    
    E_total = E_LOS + sum(E_reflections)
    
    Args:
        ap: Access point
        px: Point x coordinate (pixels)
        py: Point y coordinate (pixels)
        walls: List of walls
        pixels_per_meter: Scale factor
        include_reflections: Whether to include reflections
    
    Returns:
        Complex total field amplitude
    """
    # Calculate LOS field
    e_los = calculate_los_field(ap, px, py, walls, pixels_per_meter)
    
    if not include_reflections:
        return e_los
    
    # TODO: Add reflection calculations
    # For now, just return LOS
    return e_los


def calculate_signal_power(
    ap: AccessPoint,
    px: float,
    py: float,
    walls: List[Wall],
    pixels_per_meter: float = 100.0,
    include_reflections: bool = False
) -> float:
    """
    Calculate received signal power in dBm.
    
    P_rx = P_tx - 20*log10(4*pi/lambda) + 20*log10(|E_total|)
    
    Args:
        ap: Access point
        px: Point x coordinate (pixels)
        py: Point y coordinate (pixels)
        walls: List of walls
        pixels_per_meter: Scale factor
        include_reflections: Whether to include reflections
    
    Returns:
        Received power in dBm
    """
    # Calculate total field
    e_total = calculate_total_field(ap, px, py, walls, pixels_per_meter, include_reflections)
    
    # Calculate magnitude
    e_magnitude = np.abs(e_total)
    
    if e_magnitude < 1e-10:
        return NOISE_FLOOR_DBM
    
    # Calculate wavelength
    wavelength = calculate_wavelength(ap.frequency_band)
    
    # Calculate received power
    # P_rx = P_tx - 20*log10(4*pi/lambda) + 20*log10(|E_total|)
    p_rx = ap.power - 20 * np.log10(4 * np.pi / wavelength) + 20 * np.log10(e_magnitude)
    
    return p_rx


def calculate_noise_power(noise_floor: float = NOISE_FLOOR_DBM) -> float:
    """
    Calculate noise power in mW.
    
    P_noise = 10^(noise_floor/10)
    
    Args:
        noise_floor: Noise floor in dBm
    
    Returns:
        Noise power in mW
    """
    return 10 ** (noise_floor / 10)


def get_channel_weight(channel1: int, channel2: int, band: str = "2.4GHz") -> float:
    """
    Get interference weight between two channels.
    
    Args:
        channel1: First channel
        channel2: Second channel
        band: Frequency band
    
    Returns:
        Weight (0-1)
    """
    if channel1 == channel2:
        return 1.0  # Same channel - full interference
    
    if band == "2.4GHz":
        # 2.4GHz has only 3 non-overlapping channels
        # Channels 1, 6, 11 are non-overlapping
        non_overlapping = [(1, 6), (6, 1), (1, 11), (11, 1), (6, 11), (11, 6)]
        if (channel1, channel2) in non_overlapping:
            return 0.0  # No interference for non-overlapping
        
        # Adjacent channels have some interference
        if abs(channel1 - channel2) >= 5:
            return 0.0  # Far enough apart
        
        return 0.5  # Partial interference
    
    elif band == "5GHz":
        # 5GHz has many non-overlapping channels
        # Channels are 36, 40, 44, 48, 52, 56, 60, 64, 100, etc.
        # Minimum spacing is 4 channels for non-overlapping
        if abs(channel1 - channel2) >= 4:
            return 0.0
        
        return 0.5
    
    return 0.5  # Default partial interference


def calculate_sinr(
    target_ap: AccessPoint,
    other_aps: List[AccessPoint],
    px: float,
    py: float,
    walls: List[Wall],
    pixels_per_meter: float = 100.0,
    noise_floor: float = NOISE_FLOOR_DBM,
    include_reflections: bool = False
) -> float:
    """
    Calculate SINR (Signal to Interference + Noise Ratio).
    
    SINR = P_signal / (P_noise + P_interference)
    
    Args:
        target_ap: Target access point (signal source)
        other_aps: List of other access points (interferers)
        px: Point x coordinate (pixels)
        py: Point y coordinate (pixels)
        walls: List of walls
        pixels_per_meter: Scale factor
        noise_floor: Noise floor in dBm
        include_reflections: Whether to include reflections
    
    Returns:
        SINR in dB
    """
    # Calculate signal power (from target AP)
    p_signal_dbm = calculate_signal_power(
        target_ap, px, py, walls, pixels_per_meter, include_reflections
    )
    p_signal_mw = 10 ** (p_signal_dbm / 10)
    
    # Calculate noise power
    p_noise_mw = calculate_noise_power(noise_floor)
    
    # Calculate interference power
    p_interf_mw = 0.0
    for other_ap in other_aps:
        # Skip if same AP
        if other_ap.x == target_ap.x and other_ap.y == target_ap.y:
            continue
        
        # Get channel weight
        weight = get_channel_weight(
            getattr(target_ap, 'channel', 1),
            getattr(other_ap, 'channel', 1),
            target_ap.frequency_band
        )
        
        if weight > 0:
            # Calculate interference power
            p_interf_dbm = calculate_signal_power(
                other_ap, px, py, walls, pixels_per_meter, include_reflections
            )
            p_interf_mw += weight * 10 ** (p_interf_dbm / 10)
    
    # Calculate SINR
    denominator = p_noise_mw + p_interf_mw
    
    if denominator <= 0:
        return 100.0  # Very high SINR
    
    sinr_linear = p_signal_mw / denominator
    sinr_db = 10 * np.log10(sinr_linear)
    
    return sinr_db


def calculate_sinr_map(
    access_points: List[AccessPoint],
    walls: List[Wall],
    width: int,
    height: int,
    step: int = 10,
    pixels_per_meter: float = 100.0,
    noise_floor: float = NOISE_FLOOR_DBM,
    include_reflections: bool = False
) -> Tuple[np.ndarray, np.ndarray, np.ndarray]:
    """
    Calculate SINR heatmap for all access points.
    
    Args:
        access_points: List of access points
        walls: List of walls
        width: Map width in pixels
        height: Map height in pixels
        step: Calculation step (every N pixels)
        pixels_per_meter: Scale factor
        noise_floor: Noise floor in dBm
        include_reflections: Whether to include reflections
    
    Returns:
        Tuple of (sinr_map, x_coords, y_coords)
    """
    if not access_points:
        return np.array([]), np.array([]), np.array([]), np.array([])
    
    # Create coordinate grids
    x_coords = np.arange(0, width, step)
    y_coords = np.arange(0, height, step)
    
    # Create meshgrid
    xx, yy = np.meshgrid(x_coords, y_coords)
    
    # Initialize maps
    sinr_map = np.full((len(y_coords), len(x_coords)), NOISE_FLOOR_DBM - 20)
    signal_map = np.full((len(y_coords), len(x_coords)), NOISE_FLOOR_DBM - 20)
    
    # Calculate for each point
    for iy, y in enumerate(y_coords):
        for ix, x in enumerate(x_coords):
            # Find best AP (highest signal)
            best_ap = None
            best_signal = NOISE_FLOOR_DBM - 100
            
            for ap in access_points:
                signal = calculate_signal_power(
                    ap, x, y, walls, pixels_per_meter, include_reflections
                )
                if signal > best_signal:
                    best_signal = signal
                    best_ap = ap
            
            if best_ap is not None:
                # Calculate SINR
                sinr = calculate_sinr(
                    best_ap,
                    access_points,
                    x, y,
                    walls,
                    pixels_per_meter,
                    noise_floor,
                    include_reflections
                )
                
                sinr_map[iy, ix] = sinr
                signal_map[iy, ix] = best_signal
    
    return sinr_map, signal_map, x_coords, y_coords


def sinr_to_color(sinr_db: float) -> Tuple[int, int, int, int]:
    """
    Convert SINR to RGBA color.
    
    Color scheme:
    - Green (>20 dB): Excellent
    - Yellow (10-20 dB): Good
    - Orange (0-10 dB): Fair
    - Red (<0 dB): Poor
    
    Args:
        sinr_db: SINR in dB
    
    Returns:
        RGBA tuple
    """
    if sinr_db >= 20:
        # Green - Excellent
        return (0, 255, 0, 200)
    elif sinr_db >= 10:
        # Yellow - Good
        return (255, 255, 0, 200)
    elif sinr_db >= 0:
        # Orange - Fair
        return (255, 165, 0, 200)
    else:
        # Red - Poor
        return (255, 0, 0, 200)
