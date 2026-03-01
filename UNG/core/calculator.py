"""
Heatmap calculation for Wi-Fi coverage simulation.
"""
import numpy as np
from typing import List, Tuple
from .models import AccessPoint, Wall


def line_intersects_wall(px: float, py: float, ap_x: float, ap_y: float, 
                         wall: Wall) -> bool:
    """
    Check if the line from (ap_x, ap_y) to (px, py) intersects the wall.
    
    Uses the line segment intersection algorithm.
    """
    # Wall endpoints
    x1, y1 = wall.x1, wall.y1
    x2, y2 = wall.x2, wall.y2
    
    # Line from AP to point
    x3, y3 = ap_x, ap_y
    x4, y4 = px, py
    
    # Calculate denominator
    denom = (x1 - x2) * (y3 - y4) - (y1 - y2) * (x3 - x4)
    if abs(denom) < 1e-10:
        return False  # Lines are parallel
    
    # Calculate intersection point
    t = ((x1 - x3) * (y3 - y4) - (y1 - y3) * (x3 - x4)) / denom
    u = -((x1 - x2) * (y1 - y3) - (y1 - y2) * (x1 - x3)) / denom
    
    # Check if intersection is within both segments
    if 0 <= t <= 1 and 0 <= u <= 1:
        return True
    return False


def count_wall_crossings(px: float, py: float, ap_x: float, ap_y: float,
                         walls: List[Wall], freq_band: str = "2.4GHz") -> int:
    """
    Count how many walls the signal passes through from AP to point (px, py).
    
    Returns the total attenuation in dB.
    """
    total_attenuation = 0.0
    
    for wall in walls:
        if line_intersects_wall(px, py, ap_x, ap_y, wall):
            total_attenuation += wall.get_attenuation(freq_band)
    
    return total_attenuation


def calculate_heatmap(
    access_points: List[AccessPoint],
    walls: List[Wall],
    width: int,
    height: int,
    step: int = 10,
    pixels_per_meter: float = 100.0
) -> Tuple[np.ndarray, np.ndarray, np.ndarray]:
    """
    Calculate heatmap values for Wi-Fi coverage.
    
    Args:
        access_points: List of access points
        walls: List of walls (for attenuation calculation)
        width: Image width in pixels
        height: Image height in pixels
        step: Calculation step (every N pixels)
        pixels_per_meter: Scale factor (100 pixels = 1 meter)
    
    Returns:
        Tuple of (heatmap, x_coords, y_coords)
        - heatmap: 2D array of signal strength values
        - x_coords: array of x coordinates
        - y_coords: array of y coordinates
    """
    if not access_points:
        # Return empty arrays if no APs
        return np.array([]), np.array([]), np.array([])
    
    # Create coordinate grids
    x_coords = np.arange(0, width, step)
    y_coords = np.arange(0, height, step)
    
    # Create meshgrid
    xx, yy = np.meshgrid(x_coords, y_coords)
    
    # Initialize heatmap with very low values (no signal)
    heatmap = np.full((len(y_coords), len(x_coords)), -100.0)
    
    # Calculate signal from each AP and take maximum
    for ap in access_points:
        # Get frequency band from AP (default to 2.4GHz)
        freq_band = getattr(ap, 'frequency_band', '2.4GHz')
        
        # Calculate distance from each point to this AP
        dx = xx - ap.x
        dy = yy - ap.y
        distance_pixels = np.sqrt(dx**2 + dy**2)
        
        # Convert to meters
        distance_meters = distance_pixels / pixels_per_meter
        
        # Calculate signal strength using FSPL formula
        # FSPL = 20*log10(d) + 20*log10(f) + 32.44 (d в км, f в МГц)
        distance_meters = np.maximum(distance_meters, 0.01)
        distance_km = distance_meters / 1000.0
        
        # Base frequency: 2400 MHz for 2.4GHz, 5200 MHz for 5GHz
        freq_mhz = 5200 if freq_band == "5GHz" else 2400
        
        # Calculate FSPL (Free Space Path Loss)
        fspl = 20 * np.log10(distance_km) + 20 * np.log10(freq_mhz) + 32.44
        
        # Signal = Power - FSPL
        signal = ap.power - fspl
        
        # Apply wall attenuation - VECTORIZED version
        if walls:
            for wall in walls:
                # Get attenuation for the specific frequency band
                atten = wall.get_attenuation(freq_band)
                
                x1, y1 = wall.x1, wall.y1
                x2, y2 = wall.x2, wall.y2
                
                # Line from AP to each point
                x3, y3 = ap.x, ap.y
                
                # Calculate denominator
                denom = (x1 - x2) * (y3 - yy) - (y1 - y2) * (x3 - xx)
                
                # Skip parallel lines
                nonzero_denom = np.where(np.abs(denom) > 1e-10, denom, 1.0)
                
                # Calculate intersection parameters
                t = ((x1 - x3) * (y3 - yy) - (y1 - y3) * (x3 - xx)) / nonzero_denom
                u = -((x1 - x2) * (y1 - y3) - (y1 - y2) * (x1 - x3)) / nonzero_denom
                
                # Check if intersection is within both segments
                crosses = (t >= 0) & (t <= 1) & (u >= 0) & (u <= 1)
                
                # Apply attenuation where line crosses wall
                signal = signal - atten * crosses.astype(float)
        
        # Take maximum signal from all APs
        heatmap = np.maximum(heatmap, signal)
    
    return heatmap, x_coords, y_coords


def calculate_heatmap_vectorized(
    access_points: List[AccessPoint],
    walls: List[Wall],
    width: int,
    height: int,
    step: int = 10,
    pixels_per_meter: float = 100.0
) -> Tuple[np.ndarray, np.ndarray, np.ndarray]:
    """
    Calculate heatmap with vectorized wall attenuation (faster for many walls).
    
    This version uses a simplified attenuation model based on distance
    from the AP through walls.
    """
    if not access_points:
        return np.array([]), np.array([]), np.array([])
    
    # Create coordinate grids
    x_coords = np.arange(0, width, step)
    y_coords = np.arange(0, height, step)
    
    # Create meshgrid
    xx, yy = np.meshgrid(x_coords, y_coords)
    
    # Initialize heatmap
    heatmap = np.full((len(y_coords), len(x_coords)), -100.0)
    
    for ap in access_points:
        # Get frequency band from AP
        freq_band = getattr(ap, 'frequency_band', '2.4GHz')
        freq_mhz = 5200 if freq_band == "5GHz" else 2400
        
        # Calculate distance
        dx = xx - ap.x
        dy = yy - ap.y
        distance_pixels = np.sqrt(dx**2 + dy**2)
        distance_meters = np.maximum(distance_pixels / pixels_per_meter, 0.01)
        distance_km = distance_meters / 1000.0
        
        # Calculate FSPL with frequency
        fspl = 20 * np.log10(distance_km) + 20 * np.log10(freq_mhz) + 32.44
        signal = ap.power - fspl
        
        # Apply approximate wall attenuation using distance-based approach
        if walls:
            for wall in walls:
                # Get wall center
                wall_cx = (wall.x1 + wall.x2) / 2
                wall_cy = (wall.y1 + wall.y2) / 2
                
                # Distance from AP to wall center
                dist_to_wall = np.sqrt((wall_cx - ap.x)**2 + (wall_cy - ap.y)**2)
                
                # Simplified: if point is further from AP than wall, apply attenuation
                beyond_wall = distance_pixels > dist_to_wall
                # Get attenuation for the specific frequency band
                atten = wall.get_attenuation(freq_band)
                signal = signal - atten * beyond_wall
        
        heatmap = np.maximum(heatmap, signal)
    
    return heatmap, x_coords, y_coords




def calculate_sinr_heatmap(
    access_points: List[AccessPoint],
    walls: List[Wall],
    width: int,
    height: int,
    step: int = 10,
    pixels_per_meter: float = 100.0,
    noise_floor: float = -90.0
) -> Tuple[np.ndarray, np.ndarray, np.ndarray]:
    """
    Calculate SINR (Signal to Interference + Noise Ratio) heatmap.
    
    This takes into account interference from other access points on the same
    or overlapping channels.
    
    Args:
        access_points: List of access points
        walls: List of walls (for attenuation calculation)
        width: Image width in pixels
        height: Image height in pixels
        step: Calculation step (every N pixels)
        pixels_per_meter: Scale factor (100 pixels = 1 meter)
        noise_floor: Noise floor in dBm
    
    Returns:
        Tuple of (sinr_map, signal_map, x_coords, y_coords)
    """
    if not access_points:
        return np.array([]), np.array([]), np.array([])
    
    # Constants
    NOISE_POWER_MW = 10 ** (noise_floor / 10)
    
    # Create coordinate grids
    x_coords = np.arange(0, width, step)
    y_coords = np.arange(0, height, step)
    
    # Initialize maps
    sinr_map = np.full((len(y_coords), len(x_coords)), noise_floor - 20)
    signal_map = np.full((len(y_coords), len(x_coords)), noise_floor - 20)
    
    # Calculate for each point
    for iy in range(len(y_coords)):
        for ix in range(len(x_coords)):
            px = x_coords[ix]
            py = y_coords[iy]
            
            # Calculate signal from each AP
            ap_signals = []
            for ap in access_points:
                # Get frequency band
                freq_band = getattr(ap, 'frequency_band', '2.4GHz')
                freq_mhz = 5200 if freq_band == "5GHz" else 2400
                channel = getattr(ap, 'channel', 0)
                
                # Calculate distance
                dx = px - ap.x
                dy = py - ap.y
                distance_pixels = np.sqrt(dx**2 + dy**2)
                distance_meters = max(distance_pixels / pixels_per_meter, 0.01)
                distance_km = distance_meters / 1000.0
                
                # Calculate FSPL
                fspl = 20 * np.log10(distance_km) + 20 * np.log10(freq_mhz) + 32.44
                
                # Calculate signal power
                signal_dbm = ap.power - fspl
                
                # Apply wall attenuation
                if walls:
                    for wall in walls:
                        if line_intersects_wall(px, py, ap.x, ap.y, wall):
                            signal_dbm -= wall.get_attenuation(freq_band)
                
                # Convert to mW
                signal_mw = 10 ** (signal_dbm / 10)
                
                ap_signals.append({
                    'ap': ap,
                    'signal_dbm': signal_dbm,
                    'signal_mw': signal_mw,
                    'channel': channel,
                    'freq_band': freq_band
                })
            
            if not ap_signals:
                continue
            
            # Find the best AP (strongest signal)
            best_ap = max(ap_signals, key=lambda x: x['signal_dbm'])
            
            # Calculate interference from other APs
            interference_mw = NOISE_POWER_MW
            
            for other_ap in ap_signals:
                if other_ap['ap'] == best_ap['ap']:
                    continue
                
                # Check channel overlap
                interference_weight = get_channel_interference_weight(
                    best_ap['channel'], 
                    other_ap['channel'],
                    best_ap['freq_band']
                )
                
                if interference_weight > 0:
                    interference_mw += other_ap['signal_mw'] * interference_weight
            
            # Calculate SINR
            signal_mw = best_ap['signal_mw']
            sinr_linear = signal_mw / interference_mw
            sinr_db = 10 * np.log10(sinr_linear) if sinr_linear > 0 else -100
            
            sinr_map[iy, ix] = sinr_db
            signal_map[iy, ix] = best_ap['signal_dbm']
    
    return sinr_map, signal_map, x_coords, y_coords


def get_channel_interference_weight(channel1: int, channel2: int, band: str = "2.4GHz") -> float:
    """
    Calculate interference weight between two channels.
    
    Returns 0.0 for non-overlapping channels, 1.0 for same channel,
    and values in between for overlapping channels.
    """
    # Auto channel = no interference assumption
    if channel1 == 0 or channel2 == 0:
        return 0.0
    
    if channel1 == channel2:
        return 1.0  # Same channel - full interference
    
    if band == "2.4GHz":
        # 2.4GHz channel width is ~22MHz, channels overlap if difference < 5
        channel_diff = abs(channel1 - channel2)
        if channel_diff >= 5:
            return 0.0  # No overlap
        elif channel_diff >= 3:
            return 0.3  # Partial overlap
        else:
            return 0.7  # Significant overlap
    
    elif band == "5GHz":
        # 5GHz channels are 20MHz apart typically
        channel_diff = abs(channel1 - channel2)
        if channel_diff >= 4:
            return 0.0  # No overlap
        elif channel_diff >= 2:
            return 0.3  # Partial overlap
        else:
            return 0.7  # Significant overlap
    
    return 0.5  # Default partial interference

def heatmap_to_rgba(
    heatmap: np.ndarray,
    min_signal: float = -90.0,
    max_signal: float = -30.0
) -> Tuple[np.ndarray, np.ndarray]:
    """
    Convert heatmap values to RGBA colors.
    
    Color scheme: RED (good signal) -> BLUE (no signal)
    
    Args:
        heatmap: 2D array of signal strength values (dBm)
        min_signal: Minimum signal for color mapping
        max_signal: Maximum signal for color mapping
    
    Returns:
        Tuple of (rgba_image, alpha_mask)
        - rgba_image: RGBA image array
        - alpha_mask: Alpha mask indicating where to draw
    """
    if heatmap.size == 0:
        return np.array([]), np.array([])
    
    # Normalize heatmap values to 0-1 range
    normalized = (heatmap - min_signal) / (max_signal - min_signal)
    normalized = np.clip(normalized, 0, 1)
    
    # Create RGBA image - VECTORIZED version
    height, width = heatmap.shape
    rgba = np.zeros((height, width, 4), dtype=np.uint8)
    
    # Color scheme: RED (good signal, high normalized) -> BLUE (no signal, low normalized)
    # Using coolwarm-style gradient
    
    # Red channel: high for high values, low for low values
    rgba[:, :, 0] = (255 * normalized).astype(np.uint8)
    
    # Green channel: peak in the middle (using sin for smooth transition)
    rgba[:, :, 1] = (255 * np.sin(normalized * np.pi)).astype(np.uint8)
    
    # Blue channel: high for low values, low for high values
    rgba[:, :, 2] = (255 * (1 - normalized)).astype(np.uint8)
    
    # Alpha channel: stronger for better signal
    mask_valid = normalized > 0.05
    rgba[:, :, 3] = np.where(mask_valid,
                             (200 * normalized).astype(np.uint8),
                             0)
    
    # Create alpha mask (where we have valid signal)
    alpha_mask = (heatmap > min_signal).astype(np.uint8) * 200
    
    return rgba, alpha_mask
