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
                         walls: List[Wall]) -> int:
    """
    Count how many walls the signal passes through from AP to point (px, py).
    
    Returns the total attenuation in dB.
    """
    total_attenuation = 0.0
    
    for wall in walls:
        if line_intersects_wall(px, py, ap_x, ap_y, wall):
            total_attenuation += wall.get_attenuation()
    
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
    
    # Pre-calculate wall data for faster processing
    wall_data = []
    for wall in walls:
        # Extract wall parameters once
        x1, y1 = wall.x1, wall.y1
        x2, y2 = wall.x2, wall.y2
        atten = wall.get_attenuation()
        # Pre-calculate wall line coefficients
        dx = x2 - x1
        dy = y2 - y1
        denom = dx * (y1 - yy) - dy * (x1 - xx)
        wall_data.append((x1, y1, x2, y2, atten, dx, dy, denom))
    
    # Calculate signal from each AP and take maximum
    for ap in access_points:
        # Calculate distance from each point to this AP
        dx = xx - ap.x
        dy = yy - ap.y
        distance_pixels = np.sqrt(dx**2 + dy**2)
        
        # Convert to meters
        distance_meters = distance_pixels / pixels_per_meter
        
        # Calculate signal strength: power - 40 - 20*log10(distance)
        # Avoid log(0) by using small minimum distance
        distance_meters = np.maximum(distance_meters, 0.01)
        signal = ap.power - 40 - 20 * np.log10(distance_meters)
        
        # Apply wall attenuation - VECTORIZED version
        if wall_data:
            # For each point, check which walls it crosses
            # This is the main optimization - avoid Python loops
            for wall_params in wall_data:
                x1, y1, x2, y2, atten, dx_w, dy_w, _ = wall_params
                
                # Line from AP to each point
                x3, y3 = ap.x, ap.y
                x4, yy_copy = xx, yy
                
                # Calculate denominator
                denom = (x1 - x2) * (y3 - yy_copy) - (y1 - y2) * (x3 - xx)
                
                # Skip parallel lines
                nonzero_denom = np.where(np.abs(denom) > 1e-10, denom, 1.0)
                
                # Calculate intersection parameters
                t = ((x1 - x3) * (y3 - yy_copy) - (y1 - y3) * (x3 - xx)) / nonzero_denom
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
        # Base signal calculation
        dx = xx - ap.x
        dy = yy - ap.y
        distance_pixels = np.sqrt(dx**2 + dy**2)
        distance_meters = np.maximum(distance_pixels / pixels_per_meter, 0.01)
        
        signal = ap.power - 40 - 20 * np.log10(distance_meters)
        
        # Apply approximate wall attenuation using distance-based approach
        if walls:
            # Calculate average attenuation based on wall positions
            for wall in walls:
                # Get wall center
                wall_cx = (wall.x1 + wall.x2) / 2
                wall_cy = (wall.y1 + wall.y2) / 2
                
                # Distance from AP to wall center
                dist_to_wall = np.sqrt((wall_cx - ap.x)**2 + (wall_cy - ap.y)**2)
                
                # Distance from wall to each point
                dist_from_wall = np.sqrt((xx - wall_cx)**2 + (yy - wall_cy)**2)
                
                # Apply attenuation if point is on the far side of the wall
                # Check if point is beyond the wall from AP
                wall_normal = np.array([wall_cx - ap.x, wall_cy - ap.y])
                point_vector = np.array([xx - ap.x, yy - ap.y])
                
                # Simplified: if point is further from AP than wall, apply attenuation
                beyond_wall = distance_pixels > dist_to_wall
                signal = signal - wall.get_attenuation() * beyond_wall
        
        heatmap = np.maximum(heatmap, signal)
    
    return heatmap, x_coords, y_coords


def heatmap_to_rgba(
    heatmap: np.ndarray,
    min_signal: float = -90.0,
    max_signal: float = -30.0
) -> Tuple[np.ndarray, np.ndarray]:
    """
    Convert heatmap values to RGBA colors.
    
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
    
    # Use vectorized operations instead of loops
    # Create masks for different color ranges
    mask_low = normalized <= 0.4      # Red to yellow
    mask_mid = (normalized > 0.4) & (normalized <= 0.7)  # Yellow to green
    mask_high = normalized > 0.7     # Green to blue
    mask_valid = normalized > 0.05   # Where alpha > 0
    
    # Red channel
    rgba[:, :, 0] = np.where(mask_low, 
                             (255 * normalized / 0.4).astype(np.uint8),
                             np.where(mask_mid,
                                     (255 * (normalized - 0.4) / 0.3).astype(np.uint8),
                                     0))
    
    # Green channel
    rgba[:, :, 1] = np.where(mask_high,
                             (255 * (normalized - 0.7) / 0.3).astype(np.uint8),
                             np.where(mask_mid, 255,
                                     (255 * normalized / 0.4).astype(np.uint8)))
    
    # Blue channel
    rgba[:, :, 2] = np.where(mask_high,
                              255,
                              0)
    
    # Alpha channel
    rgba[:, :, 3] = np.where(mask_valid,
                             (200 * normalized).astype(np.uint8),
                             0)
    
    # Create alpha mask (where we have valid signal)
    alpha_mask = (heatmap > min_signal).astype(np.uint8) * 200
    
    return rgba, alpha_mask
