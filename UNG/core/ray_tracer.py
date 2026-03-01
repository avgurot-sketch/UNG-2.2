"""
Ray Tracing module for Wi-Fi signal propagation.

This module provides functions for calculating reflections,
Fresnel coefficients, and multi-path signal propagation.
"""
import numpy as np
from typing import List, Tuple, Optional
from .models import AccessPoint, Wall


# Constants
SPEED_OF_LIGHT = 3e8  # m/s


# Material dielectric properties
MATERIAL_PROPERTIES = {
    "drywall": {"epsilon_r": 2.5, "sigma": 0.01},
    "brick": {"epsilon_r": 4.5, "sigma": 0.02},
    "concrete": {"epsilon_r": 4.5, "sigma": 0.05},
    "glass": {"epsilon_r": 6.0, "sigma": 0.01},
    "wood": {"epsilon_r": 2.0, "sigma": 0.001},
    "metal": {"epsilon_r": 1.0, "sigma": 1e6},
    "plastic": {"epsilon_r": 2.5, "sigma": 0.01},
    "door_wood": {"epsilon_r": 2.0, "sigma": 0.001},
    "door_heavy": {"epsilon_r": 3.0, "sigma": 0.01},
    "door_metal": {"epsilon_r": 1.0, "sigma": 1e5},
    "window_thin": {"epsilon_r": 6.0, "sigma": 0.01},
    "window_thick": {"epsilon_r": 6.5, "sigma": 0.02},
}


def get_material_properties(material: str) -> dict:
    """Get dielectric properties of a material."""
    return MATERIAL_PROPERTIES.get(material.lower(), {"epsilon_r": 4.0, "sigma": 0.01})


def calculate_fresnel_reflection(
    epsilon_r: float,
    sigma: float,
    frequency_hz: float,
    incident_angle: float
) -> complex:
    """
    Calculate Fresnel reflection coefficient.
    
    For polarization:
    R = ( verticalε_r * cos(θ_i) - sqrt(ε_r - sin²(θ_i))) / 
        (ε_r * cos(θ_i) + sqrt(ε_r - sin²(θ_i)))
    
    Args:
        epsilon_r: Relative dielectric constant
        sigma: Conductivity (S/m)
        frequency_hz: Frequency in Hz
        incident_angle: Incident angle from normal (radians)
    
    Returns:
        Complex reflection coefficient
    """
    # Calculate complex dielectric constant
    epsilon_complex = epsilon_r - 1j * sigma / (2 * np.pi * frequency_hz * 8.854e-12)
    
    # Calculate reflection coefficient
    cos_theta_i = np.cos(incident_angle)
    sin_theta_i = np.sin(incident_angle)
    
    # Handle total internal reflection
    if np.real(epsilon_complex) - sin_theta_i**2 < 0:
        # Total internal reflection
        return 1.0 + 0j
    
    sqrt_term = np.sqrt(epsilon_complex - sin_theta_i**2)
    
    # Vertical polarization (more common for Wi-Fi)
    R = (epsilon_complex * cos_theta_i - sqrt_term) / (epsilon_complex * cos_theta_i + sqrt_term)
    
    return R


def calculate_reflection_point(
    ap_x: float,
    ap_y: float,
    rx_x: float,
    rx_y: float,
    wall: Wall
) -> Optional[Tuple[float, float]]:
    """
    Calculate reflection point on a wall.
    
    Uses the method of mirror image:
    1. Reflect the receiver point across the wall
    2. Find intersection of line AP -> RX' with the wall
    
    Args:
        ap_x: AP x coordinate
        ap_y: AP y coordinate
        rx_x: Receiver x coordinate
        rx_y: Receiver y coordinate
        wall: Wall object
    
    Returns:
        Reflection point (x, y) or None if no reflection
    """
    # Wall vector
    wall_dx = wall.x2 - wall.x1
    wall_dy = wall.y2 - wall.y1
    wall_length = np.sqrt(wall_dx**2 + wall_dy**2)
    
    if wall_length < 1e-6:
        return None
    
    # Wall normal (perpendicular)
    nx = -wall_dy / wall_length
    ny = wall_dx / wall_length
    
    # Reflect receiver point across the wall
    # Vector from wall to receiver
    wx = (wall.x1 + wall.x2) / 2
    wy = (wall.y1 + wall.y2) / 2
    
    dx = rx_x - wx
    dy = rx_y - wy
    
    # Distance from wall
    dist = dx * nx + dy * ny
    
    # Reflected point
    rx_prime_x = rx_x - 2 * dist * nx
    rx_prime_y = rx_y - 2 * dist * ny
    
    # Find intersection of line AP -> RX' with wall
    # Line: P = AP + t * (RX' - AP)
    # Wall: defined by wall.x1, wall.y1 to wall.x2, wall.y2
    
    dir_x = rx_prime_x - ap_x
    dir_y = rx_prime_y - ap_y
    
    # Solve for intersection
    denom = wall_dx * dir_y - wall_dy * dir_x
    
    if abs(denom) < 1e-10:
        return None  # Parallel
    
    t = ((wall.x1 - ap_x) * dir_y - (wall.y1 - ap_y) * dir_x) / denom
    
    if t < 0 or t > 1:
        return None  # Intersection outside wall segment
    
    # Intersection point
    refl_x = wall.x1 + t * wall_dx
    refl_y = wall.y1 + t * wall_dy
    
    return (refl_x, refl_y)


def calculate_reflection_distance(
    ap_x: float,
    ap_y: float,
    refl_x: float,
    refl_y: float,
    rx_x: float,
    rx_y: float
) -> Tuple[float, float, float]:
    """
    Calculate total path distance for reflected ray.
    
    Returns:
        Tuple of (distance_to_wall, distance_from_wall, total_distance)
    """
    d1 = np.sqrt((refl_x - ap_x)**2 + (refl_y - ap_y)**2)
    d2 = np.sqrt((rx_x - refl_x)**2 + (rx_y - refl_y)**2)
    return d1, d2, d1 + d2


def calculate_incident_angle(
    ap_x: float,
    ap_y: float,
    refl_x: float,
    refl_y: float,
    wall: Wall
) -> float:
    """
    Calculate incident angle at reflection point.
    
    Returns:
        Angle in radians from normal
    """
    # Direction from AP to reflection point
    dir_x = refl_x - ap_x
    dir_y = refl_y - ap_y
    dir_length = np.sqrt(dir_x**2 + dir_y**2)
    
    if dir_length < 1e-6:
        return 0
    
    # Wall normal
    wall_dx = wall.x2 - wall.x1
    wall_dy = wall.y2 - wall.y1
    wall_length = np.sqrt(wall_dx**2 + wall_dy**2)
    
    nx = -wall_dy / wall_length
    ny = wall_dx / wall_length
    
    # Ensure normal points toward the incident ray
    dot = dir_x * nx + dir_y * ny
    if dot < 0:
        nx = -nx
        ny = -ny
    
    # Angle from normal
    cos_angle = (dir_x * nx + dir_y * ny) / dir_length
    cos_angle = np.clip(cos_angle, -1, 1)
    
    return np.arccos(cos_angle)


def calculate_reflection_field(
    ap: AccessPoint,
    rx_x: float,
    rx_y: float,
    wall: Wall,
    pixels_per_meter: float = 100.0
) -> complex:
    """
    Calculate field amplitude for a single reflected ray.
    
    Args:
        ap: Access point
        rx_x: Receiver x coordinate
        rx_y: Receiver y coordinate
        wall: Reflecting wall
        pixels_per_meter: Scale factor
    
    Returns:
        Complex field amplitude
    """
    # Find reflection point
    refl_point = calculate_reflection_point(
        ap.x, ap.y, rx_x, rx_y, wall
    )
    
    if refl_point is None:
        return 0j
    
    refl_x, refl_y = refl_point
    
    # Calculate distances
    d1, d2, d_total = calculate_reflection_distance(
        ap.x, ap.y, refl_x, refl_y, rx_x, rx_y
    )
    
    # Convert to meters
    d1_m = d1 / pixels_per_meter
    d2_m = d2 / pixels_per_meter
    d_total_m = d_total / pixels_per_meter
    
    if d_total_m < 0.01:
        return 0j
    
    # Calculate incident angle
    incident_angle = calculate_incident_angle(
        ap.x, ap.y, refl_x, refl_y, wall
    )
    
    # Get material properties
    props = get_material_properties(wall.material)
    epsilon_r = props["epsilon_r"]
    sigma = props["sigma"]
    
    # Calculate frequency
    frequency = 2.4e9 if ap.frequency_band == "2.4GHz" else 5e9
    
    # Calculate Fresnel reflection coefficient
    R = calculate_fresnel_reflection(epsilon_r, sigma, frequency, incident_angle)
    
    # Calculate wavelength
    wavelength = SPEED_OF_LIGHT / frequency
    
    # Calculate wave number
    k = 2 * np.pi / wavelength
    
    # Calculate field amplitude
    # E_ref = (1/d_total) * R * e^(-j*k*d_total)
    amplitude = (1.0 / d_total_m) * abs(R)
    
    # Phase
    phase = -k * d_total_m + np.angle(R)
    
    return amplitude * (np.cos(phase) + 1j * np.sin(phase))


def calculate_double_reflection_field(
    ap: AccessPoint,
    rx_x: float,
    rx_y: float,
    wall1: Wall,
    wall2: Wall,
    pixels_per_meter: float = 100.0
) -> complex:
    """
    Calculate field amplitude for a double (2-bounce) reflected ray.
    
    Path: AP -> wall1 -> wall2 -> Receiver
    
    Args:
        ap: Access point
        rx_x: Receiver x coordinate
        rx_y: Receiver y coordinate
        wall1: First reflecting wall
        wall2: Second reflecting wall
        pixels_per_meter: Scale factor
    
    Returns:
        Complex field amplitude
    """
    # Step 1: Find reflection point on wall1
    # We need to reflect the receiver across wall2 first, then find wall1 intersection
    
    # Reflect receiver across wall2 to get virtual receiver
    wall2_dx = wall2.x2 - wall2.x1
    wall2_dy = wall2.y2 - wall2.y1
    wall2_length = np.sqrt(wall2_dx**2 + wall2_dy**2)
    
    if wall2_length < 1e-6:
        return 0j
    
    wall2_nx = -wall2_dy / wall2_length
    wall2_ny = wall2_dx / wall2_length
    
    wall2_cx = (wall2.x1 + wall2.x2) / 2
    wall2_cy = (wall2.y1 + wall2.y2) / 2
    
    dx_r = rx_x - wall2_cx
    dy_r = rx_y - wall2_cy
    dist_r = dx_r * wall2_nx + dy_r * wall2_ny
    
    # Virtual receiver after reflecting off wall2
    rx_prime_x = rx_x - 2 * dist_r * wall2_nx
    rx_prime_y = rx_y - 2 * dist_r * wall2_ny
    
    # Step 2: Find reflection point on wall1 (AP -> wall1 -> virtual receiver)
    wall1_dx = wall1.x2 - wall1.x1
    wall1_dy = wall1.y2 - wall1.y1
    wall1_length = np.sqrt(wall1_dx**2 + wall1_dy**2)
    
    if wall1_length < 1e-6:
        return 0j
    
    dir_x = rx_prime_x - ap.x
    dir_y = rx_prime_y - ap.y
    
    denom = wall1_dx * dir_y - wall1_dy * dir_x
    
    if abs(denom) < 1e-10:
        return 0j  # Parallel
    
    t = ((wall1.x1 - ap.x) * dir_y - (wall1.y1 - ap.y) * dir_x) / denom
    
    if t < 0 or t > 1:
        return 0j  # No intersection
    
    # First reflection point
    refl1_x = wall1.x1 + t * wall1_dx
    refl1_y = wall1.y1 + t * wall1_dy
    
    # Step 3: Calculate path distances
    d1 = np.sqrt((refl1_x - ap.x)**2 + (refl1_y - ap.y)**2)
    
    # Find second reflection point (refl1 -> wall2 -> rx)
    # Reflect refl1 across wall2
    dx_r1 = refl1_x - wall2_cx
    dy_r1 = refl1_y - wall2_cy
    dist_r1 = dx_r1 * wall2_nx + dy_r1 * wall2_ny
    
    refl1_prime_x = refl1_x - 2 * dist_r1 * wall2_nx
    refl1_prime_y = refl1_y - 2 * dist_r1 * wall2_ny
    
    # Distance from refl1 to virtual rx (should equal distance from refl1 to rx through wall2)
    d2_virt = np.sqrt((rx_prime_x - refl1_prime_x)**2 + (rx_prime_y - refl1_prime_y)**2)
    # Actually d2 is from refl1 to the reflection point on wall2, then to rx
    # For simplicity, use total path through virtual point
    d2 = np.sqrt((refl1_prime_x - rx_x)**2 + (refl1_prime_y - rx_y)**2)
    
    # Actually calculate properly - path is: AP -> refl1 -> refl2 -> RX
    # We need refl2 (reflection point on wall2)
    dir2_x = rx_x - refl1_x
    dir2_y = rx_y - refl1_y
    
    denom2 = wall2_dx * dir2_y - wall2_dy * dir2_x
    
    if abs(denom2) < 1e-10:
        return 0j
    
    t2 = ((wall2.x1 - refl1_x) * dir2_y - (wall2.y1 - refl1_y) * dir2_x) / denom2
    
    if t2 < 0 or t2 > 1:
        return 0j
    
    refl2_x = wall2.x1 + t2 * wall2_dx
    refl2_y = wall2.y1 + t2 * wall2_dy
    
    # Now calculate total path distance
    d1 = np.sqrt((refl1_x - ap.x)**2 + (refl1_y - ap.y)**2)
    d2 = np.sqrt((refl2_x - refl1_x)**2 + (refl2_y - refl1_y)**2)
    d3 = np.sqrt((rx_x - refl2_x)**2 + (rx_y - refl2_y)**2)
    d_total = d1 + d2 + d3
    
    # Convert to meters
    d_total_m = d_total / pixels_per_meter
    
    if d_total_m < 0.01:
        return 0j
    
    # Calculate incident angles for both reflections
    angle1 = calculate_incident_angle(ap.x, ap.y, refl1_x, refl1_y, wall1)
    angle2 = calculate_incident_angle(refl1_x, refl1_y, refl2_x, refl2_y, wall2)
    
    # Get material properties
    props1 = get_material_properties(wall1.material)
    props2 = get_material_properties(wall2.material)
    
    # Calculate frequency
    frequency = 2.4e9 if ap.frequency_band == "2.4GHz" else 5e9
    
    # Calculate Fresnel reflection coefficients
    R1 = calculate_fresnel_reflection(props1["epsilon_r"], props1["sigma"], frequency, angle1)
    R2 = calculate_fresnel_reflection(props2["epsilon_r"], props2["sigma"], frequency, angle2)
    
    # Combined reflection coefficient (product of both)
    R_combined = abs(R1) * abs(R2)
    
    # Calculate wave number
    k = 2 * np.pi * frequency / SPEED_OF_LIGHT
    
    # Field amplitude (weaker due to two reflections)
    amplitude = (1.0 / d_total_m) * R_combined * 0.5  # Extra attenuation for double reflection
    
    # Phase
    phase = -k * d_total_m + np.angle(R1) + np.angle(R2)
    
    return amplitude * (np.cos(phase) + 1j * np.sin(phase))


def calculate_diffraction_field(
    ap: AccessPoint,
    rx_x: float,
    rx_y: float,
    edge_x: float,
    edge_y: float,
    edge_angle: float,
    pixels_per_meter: float = 100.0
) -> complex:
    """
    Calculate field amplitude for edge diffraction.
    
    Uses Uniform Theory of Diffraction (UTD) approximation.
    
    Args:
        ap: Access point
        rx_x: Receiver x coordinate
        rx_y: Receiver y coordinate
        edge_x: Edge point x coordinate
        edge_y: Edge point y coordinate
        edge_angle: Edge angle in radians (angle of the edge normal)
        pixels_per_meter: Scale factor
    
    Returns:
        Complex field amplitude
    """
    # Distance from AP to edge
    d1 = np.sqrt((edge_x - ap.x)**2 + (edge_y - ap.y)**2) / pixels_per_meter
    
    # Distance from edge to receiver
    d2 = np.sqrt((rx_x - edge_x)**2 + (rx_y - edge_y)**2) / pixels_per_meter
    
    d_total = d1 + d2
    
    if d_total < 0.01:
        return 0j
    
    # Calculate frequency
    frequency = 2.4e9 if ap.frequency_band == "2.4GHz" else 5e9
    
    # Wavelength
    wavelength = SPEED_OF_LIGHT / frequency
    
    # Wave number
    k = 2 * np.pi / wavelength
    
    # Diffraction coefficient (simplified UTD)
    # D ≈ (1 / (2 * sin(θ))) * (exp(-j*k*d) / sqrt(k*d))
    # For simplicity, use a heuristic coefficient
    diffraction_number = 0.1  # Typical diffraction loss
    
    # Calculate angle between paths
    dir1_x = edge_x - ap.x
    dir1_y = edge_y - ap.y
    dir2_x = rx_x - edge_x
    dir2_y = rx_y - edge_y
    
    len1 = np.sqrt(dir1_x**2 + dir1_y**2)
    len2 = np.sqrt(dir2_x**2 + dir2_y**2)
    
    if len1 < 0.01 or len2 < 0.01:
        return 0j
    
    # Angle between incident and diffracted rays
    dot = (dir1_x * dir2_x + dir1_y * dir2_y) / (len1 * len2)
    dot = np.clip(dot, -1, 1)
    theta = np.arccos(dot)
    
    # Diffraction coefficient
    if theta > 0.01:
        D = diffraction_number / (2 * np.sin(theta / 2))
    else:
        D = diffraction_number
    
    # Path attenuation
    path_factor = 1.0 / np.sqrt(d_total)
    
    # Total amplitude
    amplitude = path_factor * D * 0.3  # Additional diffraction loss
    
    # Phase
    phase = -k * d_total
    
    return amplitude * (np.cos(phase) + 1j * np.sin(phase))


def calculate_ground_reflection(
    ap: AccessPoint,
    rx_x: float,
    rx_y: float,
    ap_height: float = 3.0,
    rx_height: float = 1.5,
    ground_epsilon_r: float = 5.0,
    ground_sigma: float = 0.02
) -> complex:
    """
    Calculate 2-Ray ground reflection.
    
    Uses the method of images for ground reflection.
    
    Args:
        ap: Access point
        rx_x: Receiver x coordinate
        rx_y: Receiver y coordinate
        ap_height: AP height in meters
        rx_height: Receiver height in meters
        ground_epsilon_r: Ground dielectric constant
        ground_sigma: Ground conductivity
    
    Returns:
        Complex field amplitude
    """
    # Distance in xy plane
    d_xy = np.sqrt((rx_x - ap.x)**2 + (rx_y - ap.y)**2) / 100.0  # Convert to meters
    
    if d_xy < 0.1:
        return 0j
    
    # Calculate direct distance
    d_direct = np.sqrt(d_xy**2 + (ap_height - rx_height)**2)
    
    # Calculate reflected distance (image method)
    d_reflect = np.sqrt(d_xy**2 + (ap_height + rx_height)**2)
    
    # Calculate incident angle at ground
    incident_angle = np.arctan2(d_xy, ap_height + rx_height)
    
    # Get ground properties
    frequency = 2.4e9 if ap.frequency_band == "2.4GHz" else 5e9
    
    # Calculate reflection coefficient
    R_ground = calculate_fresnel_reflection(
        ground_epsilon_r, ground_sigma, frequency, incident_angle
    )
    
    # Calculate wavelength
    wavelength = SPEED_OF_LIGHT / frequency
    k = 2 * np.pi / wavelength
    
    # Ground reflection field
    # Use 1/d^2 for ground reflection (2-ray model)
    amplitude = abs(R_ground) / d_reflect
    
    # Phase includes path difference
    path_diff = d_reflect - d_direct
    phase = -k * path_diff + np.angle(R_ground)
    
    return amplitude * (np.cos(phase) + 1j * np.sin(phase))


def calculate_total_field_with_reflections(
    ap: AccessPoint,
    rx_x: float,
    rx_y: float,
    walls: List[Wall],
    pixels_per_meter: float = 100.0,
    include_ground: bool = True
) -> complex:
    """
    Calculate total field including direct ray and reflections.
    
    E_total = E_LOS + sum(E_reflections) + E_ground
    
    Args:
        ap: Access point
        rx_x: Receiver x coordinate
        rx_y: Receiver y coordinate
        walls: List of walls
        pixels_per_meter: Scale factor
        include_ground: Whether to include ground reflection
    
    Returns:
        Complex total field amplitude
    """
    from .sinr import calculate_los_field
    
    # Calculate LOS field
    e_los = calculate_los_field(ap, rx_x, rx_y, walls, pixels_per_meter)
    
    # Initialize total field
    e_total = e_los
    
    # Add wall reflections
    for wall in walls:
        e_refl = calculate_reflection_field(
            ap, rx_x, rx_y, wall, pixels_per_meter
        )
        e_total += e_refl
    
    # Add ground reflection
    if include_ground:
        e_ground = calculate_ground_reflection(ap, rx_x, rx_y)
        e_total += e_ground
    
    return e_total


def trace_all_rays(
    ap: AccessPoint,
    rx_x: float,
    rx_y: float,
    walls: List[Wall],
    pixels_per_meter: float = 100.0,
    max_reflections: int = 1,
    include_ground: bool = True
) -> dict:
    """
    Trace all rays from AP to receiver.
    
    Returns:
        Dictionary with ray information:
        - 'los': LOS field
        - 'reflections': List of reflection fields
        - 'ground': Ground reflection field
        - 'total': Total field
    """
    from .sinr import calculate_los_field
    
    result = {
        'los': calculate_los_field(ap, rx_x, rx_y, walls, pixels_per_meter),
        'reflections': [],
        'ground': 0j,
        'total': 0j
    }
    
    # Add wall reflections
    if max_reflections >= 1:
        for wall in walls:
            e_refl = calculate_reflection_field(
                ap, rx_x, rx_y, wall, pixels_per_meter
            )
            if abs(e_refl) > 1e-10:
                result['reflections'].append({
                    'wall': wall,
                    'field': e_refl
                })
    
    # Add ground reflection
    if include_ground:
        result['ground'] = calculate_ground_reflection(ap, rx_x, rx_y)
    
    # Calculate total
    result['total'] = (
        result['los'] + 
        sum(r['field'] for r in result['reflections']) +
        result['ground']
    )
    
    return result


# ============================================================================
# Legacy classes for compatibility with canvas.py
# These classes provide a simplified API for ray tracing visualization
# ============================================================================

class RayWall:
    """Simplified wall class for ray tracing."""
    
    def __init__(self, x1: float, y1: float, x2: float, y2: float, material: str = "concrete"):
        self.x1 = x1
        self.y1 = y1
        self.x2 = x2
        self.y2 = y2
        self.material = material


class RayRoom:
    """Simplified room class for ray tracing."""
    
    def __init__(self, width: float, height: float):
        self.width = width
        self.height = height
        self.walls = []


# Alias for compatibility with canvas.py
Room = RayRoom
Wall = RayWall


class AccessPointAdvanced:
    """Advanced access point class with more parameters."""
    
    def __init__(self, x: float, y: float, z: float, power_dbm: float, frequency_mhz: int = 2400):
        self.x = x
        self.y = y
        self.z = z  # height in meters
        self.power_dbm = power_dbm
        self.frequency_mhz = frequency_mhz
    
    @property
    def frequency_band(self) -> str:
        return "5GHz" if self.frequency_mhz >= 5000 else "2.4GHz"


class Ray:
    """Ray path for visualization."""
    
    def __init__(self):
        self.origin = (0, 0, 0)  # x, y, z
        self.direction = (0, 0, 0)
        self.reflections = 0
        self.path_points = []  # List of (x, y, z) tuples


class RayTracer:
    """Main ray tracing class for Wi-Fi coverage."""
    
    def __init__(self, room: RayRoom, max_reflections: int = 1):
        self.room = room
        self.max_reflections = max_reflections
    
    def trace_ray_to_point(self, ap: AccessPointAdvanced, point: tuple, rx_height: float = 1.5) -> list:
        """
        Trace ray from AP to a receiver point.
        
        Args:
            ap: Access point
            point: (x, y) receiver position in meters
            rx_height: receiver height in meters
        
        Returns:
            List of Ray objects
        """
        rays = []
        
        # Direct ray (LOS)
        direct_ray = Ray()
        direct_ray.origin = (ap.x, ap.y, ap.z)
        direct_ray.direction = (point[0] - ap.x, point[1] - ap.y, rx_height - ap.z)
        direct_ray.reflections = 0
        direct_ray.path_points = [(ap.x, ap.y, ap.z), (point[0], point[1], rx_height)]
        rays.append(direct_ray)
        
        # Ground reflection (2-ray model)
        ground_ray = Ray()
        ground_ray.origin = (ap.x, ap.y, -ap.z)  # Mirror image
        ground_ray.direction = (point[0] - ap.x, point[1] - ap.y, rx_height - (-ap.z))
        ground_ray.reflections = 1
        ground_ray.path_points = [(-ap.x, -ap.y, -ap.z), (point[0], point[1], rx_height)]
        rays.append(ground_ray)
        
        # Wall reflections (simplified)
        for wall in self.room.walls:
            # Calculate reflection point
            refl_result = calculate_reflection_point(
                ap.x, ap.y, point[0], point[1],
                type('Wall', (), {'x1': wall.x1, 'y1': wall.y1, 'x2': wall.x2, 'y2': wall.y2, 'material': wall.material})()
            )
            if refl_result:
                refl_ray = Ray()
                refl_ray.origin = (ap.x, ap.y, ap.z)
                refl_ray.reflections = 1
                refl_ray.path_points = [
                    (ap.x, ap.y, ap.z),
                    (refl_result[0], refl_result[1], ap.z),
                    (point[0], point[1], rx_height)
                ]
                rays.append(refl_ray)
        
        return rays
