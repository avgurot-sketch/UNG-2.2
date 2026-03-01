"""
Matplotlib visualization module for Wi-Fi coverage maps.

This module provides functions for visualizing RSSI and SINR heatmaps
using matplotlib.
"""
import numpy as np
import matplotlib
# matplotlib.use('Agg')  # Use interactive backend (commented for 3D visualization)
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle, Circle, Polygon as MplPolygon
from matplotlib.collections import PatchCollection, LineCollection
from typing import List, Tuple, Optional
from .models import AccessPoint, Wall, Room, Zone


def plot_rssi_map(
    signal_map: np.ndarray,
    x_coords: np.ndarray,
    y_coords: np.ndarray,
    walls: List[Wall] = None,
    access_points: List[AccessPoint] = None,
    title: str = "RSSI Coverage Map",
    vmin: float = -90,
    vmax: float = -30,
    figsize: Tuple[int, int] = (12, 10),
    save_path: str = None
):
    """
    Plot RSSI heatmap using matplotlib.
    
    Args:
        signal_map: 2D array of signal strength (dBm)
        x_coords: X coordinates
        y_coords: Y coordinates
        walls: List of walls to draw
        access_points: List of APs to mark
        title: Plot title
        vmin: Minimum signal value for color scale
        vmax: Maximum signal value for color scale
        figsize: Figure size
        save_path: Path to save image (optional)
    
    Returns:
        matplotlib Figure object
    """
    fig, ax = plt.subplots(figsize=figsize)
    
    # Create meshgrid for pcolormesh
    X, Y = np.meshgrid(x_coords, y_coords)
    
    # Plot heatmap
    cmap = plt.cm.RdYlGn  # Red (bad) -> Yellow -> Green (good)
    im = ax.pcolormesh(X, Y, signal_map, cmap=cmap, vmin=vmin, vmax=vmax, shading='auto')
    
    # Add colorbar
    cbar = plt.colorbar(im, ax=ax, label='RSSI (dBm)')
    
    # Draw walls
    if walls:
        wall_patches = []
        for wall in walls:
            # Draw wall as line
            ax.plot([wall.x1, wall.x2], [wall.y1, wall.y2], 
                   'k-', linewidth=2)
        
        # Also draw walls as rectangles for better visibility
        for wall in walls:
            length = np.sqrt((wall.x2 - wall.x1)**2 + (wall.y2 - wall.y1)**2)
            if length > 0:
                # Calculate angle
                angle = np.degrees(np.arctan2(wall.y2 - wall.y1, wall.x2 - wall.x1))
                
                # Create rectangle
                rect = Rectangle(
                    (wall.x1, wall.y1 - 2),
                    length, 4,
                    angle=angle,
                    fill=True,
                    facecolor='gray',
                    alpha=0.7
                )
                ax.add_patch(rect)
    
    # Mark access points
    if access_points:
        for ap in access_points:
            ax.plot(ap.x, ap.y, 'b^', markersize=15, markeredgecolor='white', markeredgewidth=2)
            ax.annotate(
                f'{ap.power} dBm',
                (ap.x, ap.y),
                textcoords="offset points",
                xytext=(0, 10),
                ha='center',
                fontsize=8,
                color='white'
            )
    
    # Set labels and title
    ax.set_xlabel('X (pixels)')
    ax.set_ylabel('Y (pixels)')
    ax.set_title(title)
    ax.set_aspect('equal')
    ax.invert_yaxis()  # Invert Y axis to match image coordinates
    
    plt.tight_layout()
    
    if save_path:
        plt.savefig(save_path, dpi=150, bbox_inches='tight')
    
    return fig


def plot_sinr_map(
    sinr_map: np.ndarray,
    x_coords: np.ndarray,
    y_coords: np.ndarray,
    walls: List[Wall] = None,
    access_points: List[AccessPoint] = None,
    title: str = "SINR Coverage Map",
    vmin: float = -10,
    vmax: float = 30,
    figsize: Tuple[int, int] = (12, 10),
    save_path: str = None
):
    """
    Plot SINR heatmap using matplotlib.
    
    Args:
        sinr_map: 2D array of SINR (dB)
        x_coords: X coordinates
        y_coords: Y coordinates
        walls: List of walls to draw
        access_points: List of APs to mark
        title: Plot title
        vmin: Minimum SINR value for color scale
        vmax: Maximum SINR value for color scale
        figsize: Figure size
        save_path: Path to save image (optional)
    
    Returns:
        matplotlib Figure object
    """
    fig, ax = plt.subplots(figsize=figsize)
    
    # Create meshgrid for pcolormesh
    X, Y = np.meshgrid(x_coords, y_coords)
    
    # Plot heatmap with custom colormap
    # Green (>20) - Excellent, Yellow (10-20) - Good, Orange (0-10) - Fair, Red (<0) - Poor
    colors = ['darkred', 'red', 'orange', 'yellow', 'lightgreen', 'green']
    n_bins = 100
    cmap = matplotlib.colors.LinearSegmentedColormap.from_list('sinr', colors, N=n_bins)
    
    im = ax.pcolormesh(X, Y, sinr_map, cmap=cmap, vmin=vmin, vmax=vmax, shading='auto')
    
    # Add colorbar
    cbar = plt.colorbar(im, ax=ax, label='SINR (dB)')
    
    # Draw walls
    if walls:
        for wall in walls:
            ax.plot([wall.x1, wall.x2], [wall.y1, wall.y2], 
                   'k-', linewidth=2)
    
    # Mark access points
    if access_points:
        for ap in access_points:
            ax.plot(ap.x, ap.y, 'b^', markersize=15, markeredgecolor='white', markeredgewidth=2)
            ax.annotate(
                f'CH{getattr(ap, "channel", 1)}',
                (ap.x, ap.y),
                textcoords="offset points",
                xytext=(0, 10),
                ha='center',
                fontsize=8,
                color='white'
            )
    
    # Set labels and title
    ax.set_xlabel('X (pixels)')
    ax.set_ylabel('Y (pixels)')
    ax.set_title(title)
    ax.set_aspect('equal')
    ax.invert_yaxis()
    
    plt.tight_layout()
    
    if save_path:
        plt.savefig(save_path, dpi=150, bbox_inches='tight')
    
    return fig


def plot_combined_map(
    signal_map: np.ndarray,
    sinr_map: np.ndarray,
    x_coords: np.ndarray,
    y_coords: np.ndarray,
    walls: List[Wall] = None,
    access_points: List[AccessPoint] = None,
    figsize: Tuple[int, int] = (16, 7),
    save_path: str = None
):
    """
    Plot combined RSSI and SINR maps.
    
    Args:
        signal_map: 2D array of signal strength (dBm)
        sinr_map: 2D array of SINR (dB)
        x_coords: X coordinates
        y_coords: Y coordinates
        walls: List of walls to draw
        access_points: List of APs to mark
        figsize: Figure size
        save_path: Path to save image (optional)
    
    Returns:
        matplotlib Figure object
    """
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=figsize)
    
    X, Y = np.meshgrid(x_coords, y_coords)
    
    # RSSI map
    cmap1 = plt.cm.RdYlGn
    im1 = ax1.pcolormesh(X, Y, signal_map, cmap=cmap1, vmin=-90, vmax=-30, shading='auto')
    plt.colorbar(im1, ax=ax1, label='RSSI (dBm)')
    ax1.set_title('RSSI Coverage')
    
    # SINR map
    colors = ['darkred', 'red', 'orange', 'yellow', 'lightgreen', 'green']
    cmap2 = matplotlib.colors.LinearSegmentedColormap.from_list('sinr', colors, N=100)
    im2 = ax2.pcolormesh(X, Y, sinr_map, cmap=cmap2, vmin=-10, vmax=30, shading='auto')
    plt.colorbar(im2, ax=ax2, label='SINR (dB)')
    ax2.set_title('SINR Coverage')
    
    # Draw walls on both
    if walls:
        for ax in [ax1, ax2]:
            for wall in walls:
                ax.plot([wall.x1, wall.x2], [wall.y1, wall.y2], 'k-', linewidth=2)
    
    # Mark access points
    if access_points:
        for ax in [ax1, ax2]:
            for ap in access_points:
                ax.plot(ap.x, ap.y, 'b^', markersize=15, markeredgecolor='white', markeredgewidth=2)
    
    for ax in [ax1, ax2]:
        ax.set_xlabel('X (pixels)')
        ax.set_ylabel('Y (pixels)')
        ax.set_aspect('equal')
        ax.invert_yaxis()
    
    plt.tight_layout()
    
    if save_path:
        plt.savefig(save_path, dpi=150, bbox_inches='tight')
    
    return fig


def plot_signal_profile(
    access_point: AccessPoint,
    walls: List[Wall],
    width: int,
    height: int,
    num_points: int = 500,
    pixels_per_meter: float = 100.0,
    save_path: str = None
):
    """
    Plot signal strength profile along a line from AP.
    
    Args:
        access_point: Access point
        walls: List of walls
        width: Map width
        height: Map height
        num_points: Number of points to sample
        pixels_per_meter: Scale factor
        save_path: Path to save image (optional)
    
    Returns:
        matplotlib Figure object
    """
    from .calculator import calculate_heatmap
    from .sinr import calculate_signal_power
    
    fig, ax = plt.subplots(figsize=(12, 6))
    
    # Create line from AP to opposite corner
    x_line = np.linspace(access_point.x, width, num_points)
    y_line = np.linspace(access_point.y, height, num_points)
    
    # Calculate signal along the line
    signals = []
    for x, y in zip(x_line, y_line):
        signal = calculate_signal_power(access_point, x, y, walls, pixels_per_meter)
        signals.append(signal)
    
    # Plot
    distance_meters = np.arange(num_points) * (width / num_points) / pixels_per_meter
    ax.plot(distance_meters, signals, 'b-', linewidth=2)
    
    # Mark wall crossings
    for wall in walls:
        # Find where line crosses wall
        if line_intersects_wall_segment(
            access_point.x, access_point.y, width, height,
            wall.x1, wall.y1, wall.x2, wall.y2
        ):
            # Calculate distance to wall
            dist = distance_at_collision(
                access_point.x, access_point.y, width, height,
                wall.x1, wall.y1, wall.x2, wall.y2,
                pixels_per_meter
            )
            if dist is not None:
                ax.axvline(x=dist, color='r', linestyle='--', alpha=0.5)
                ax.annotate(
                    wall.material,
                    (dist, max(signals)),
                    rotation=90,
                    fontsize=8
                )
    
    ax.set_xlabel('Distance (meters)')
    ax.set_ylabel('Signal Strength (dBm)')
    ax.set_title(f'Signal Profile from AP at ({access_point.x}, {access_point.y})')
    ax.grid(True, alpha=0.3)
    ax.set_ylim([-100, -20])
    
    plt.tight_layout()
    
    if save_path:
        plt.savefig(save_path, dpi=150, bbox_inches='tight')
    
    return fig


def line_intersects_wall_segment(x1, y1, x2, y2, wx1, wy1, wx2, wy2):
    """ if line segment intersectsCheck wall segment."""
    denom = (wx1 - wx2) * (y1 - y2) - (wy1 - wy2) * (x1 - x2)
    if abs(denom) < 1e-10:
        return False
    
    t = ((wx1 - x1) * (y1 - y2) - (wy1 - y1) * (x1 - x2)) / denom
    u = -((wx1 - wx2) * (wy1 - y1) - (wy1 - wy2) * (wx1 - x1)) / denom
    
    return 0 <= t <= 1 and 0 <= u <= 1


def distance_at_collision(x1, y1, x2, y2, wx1, wy1, wx2, wy2, pixels_per_meter):
    """Calculate distance at collision point."""
    denom = (wx1 - wx2) * (y1 - y2) - (wy1 - wy2) * (x1 - x2)
    if abs(denom) < 1e-10:
        return None
    
    t = ((wx1 - x1) * (y1 - y2) - (wy1 - y1) * (x1 - x2)) / denom
    
    # Collision point
    cx = x1 + t * (x2 - x1)
    cy = y1 + t * (y2 - y1)
    
    # Distance in meters
    distance_pixels = np.sqrt((cx - x1)**2 + (cy - y1)**2)
    return distance_pixels / pixels_per_meter


def create_heatmap_animation(
    access_points: List[AccessPoint],
    walls: List[Wall],
    width: int,
    height: int,
    step: int = 20,
    pixels_per_meter: float = 100.0,
    output_path: str = None
):
    """
    Create animation of signal propagation.
    
    Note: This is a simplified version that creates a static image
    showing multiple signal levels.
    
    Args:
        access_points: List of access points
        walls: List of walls
        width: Map width
        height: Map height
        step: Calculation step
        pixels_per_meter: Scale factor
        output_path: Path to save animation (optional)
    
    Returns:
        matplotlib Figure object
    """
    from .sinr import calculate_signal_power
    
    fig, ax = plt.subplots(figsize=(12, 10))
    
    # Create coordinate grids
    x_coords = np.arange(0, width, step)
    y_coords = np.arange(0, height, step)
    X, Y = np.meshgrid(x_coords, y_coords)
    
    # Calculate max signal for each point
    signal_map = np.full((len(y_coords), len(x_coords)), -100.0)
    
    for iy, y in enumerate(y_coords):
        for ix, x in enumerate(x_coords):
            for ap in access_points:
                signal = calculate_signal_power(ap, x, y, walls, pixels_per_meter)
                signal_map[iy, ix] = max(signal_map[iy, ix], signal)
    
    # Plot
    cmap = plt.cm.RdYlGn
    im = ax.pcolormesh(X, Y, signal_map, cmap=cmap, vmin=-90, vmax=-30, shading='auto')
    plt.colorbar(im, ax=ax, label='RSSI (dBm)')
    
    # Draw walls
    for wall in walls:
        ax.plot([wall.x1, wall.x2], [wall.y1, wall.y2], 'k-', linewidth=2)
    
    # Mark APs
    for ap in access_points:
        ax.plot(ap.x, ap.y, 'b^', markersize=15, markeredgecolor='white', markeredgewidth=2)
    
    ax.set_xlabel('X (pixels)')
    ax.set_ylabel('Y (pixels)')
    ax.set_title('Wi-Fi Coverage Analysis')
    ax.set_aspect('equal')
    ax.invert_yaxis()
    
    plt.tight_layout()
    
    if output_path:
        plt.savefig(output_path, dpi=150, bbox_inches='tight')
    
    return fig


def plot_3d_coverage(
    signal_map: np.ndarray,
    x_coords: np.ndarray,
    y_coords: np.ndarray,
    title: str = "3D Wi-Fi Coverage",
    figsize: Tuple[int, int] = (14, 10),
    save_path: str = None
):
    """
    Create 3D surface plot of Wi-Fi coverage.
    
    Args:
        signal_map: 2D array of signal strength (dBm)
        x_coords: X coordinates
        y_coords: Y coordinates
        title: Plot title
        figsize: Figure size
        save_path: Path to save image (optional)
    
    Returns:
        matplotlib Figure object
    """
    from mpl_toolkits.mplot3d import Axes3D
    
    fig = plt.figure(figsize=figsize)
    ax = fig.add_subplot(111, projection='3d')
    
    # Create meshgrid
    X, Y = np.meshgrid(x_coords, y_coords)
    
    # Convert to meters for display
    X_m = X / 100.0
    Y_m = Y / 100.0
    
    # Plot surface
    cmap = plt.cm.RdYlGn
    surf = ax.plot_surface(
        X_m, Y_m, signal_map,
        cmap=cmap,
        vmin=-90, vmax=-30,
        edgecolor='none',
        alpha=0.9
    )
    
    # Add colorbar
    cbar = fig.colorbar(surf, ax=ax, shrink=0.5, aspect=10)
    cbar.set_label('RSSI (dBm)')
    
    # Labels
    ax.set_xlabel('X (meters)')
    ax.set_ylabel('Y (meters)')
    ax.set_zlabel('RSSI (dBm)')
    ax.set_title(title)
    
    # Set viewing angle
    ax.view_init(elev=35, azim=45)
    
    plt.tight_layout()
    
    if save_path:
        plt.savefig(save_path, dpi=150, bbox_inches='tight')
    
    return fig


def plot_3d_coverage_with_walls(
    signal_map: np.ndarray,
    x_coords: np.ndarray,
    y_coords: np.ndarray,
    walls: List[Wall] = None,
    access_points: List[AccessPoint] = None,
    title: str = "3D Wi-Fi Coverage with Walls",
    figsize: Tuple[int, int] = (14, 10),
    save_path: str = None
):
    """
    Create 3D surface plot with walls shown as barriers.
    
    Args:
        signal_map: 2D array of signal strength (dBm)
        x_coords: X coordinates
        y_coords: Y coordinates
        walls: List of walls to show
        access_points: List of APs to mark
        title: Plot title
        figsize: Figure size
        save_path: Path to save image (optional)
    
    Returns:
        matplotlib Figure object
    """
    from mpl_toolkits.mplot3d import Axes3D
    
    fig = plt.figure(figsize=figsize)
    ax = fig.add_subplot(111, projection='3d')
    
    # Create meshgrid
    X, Y = np.meshgrid(x_coords, y_coords)
    
    # Convert to meters
    X_m = X / 100.0
    Y_m = Y / 100.0
    
    # Plot surface
    cmap = plt.cm.RdYlGn
    surf = ax.plot_surface(
        X_m, Y_m, signal_map,
        cmap=cmap,
        vmin=-90, vmax=-30,
        edgecolor='none',
        alpha=0.85
    )
    
    # Draw walls as vertical lines
    if walls:
        for wall in walls:
            x1_m, y1_m = wall.x1 / 100.0, wall.y1 / 100.0
            x2_m, y2_m = wall.x2 / 100.0, wall.y2 / 100.0
            
            # Draw wall as line at signal level
            z_wall = -90  # Bottom of the plot
            ax.plot(
                [x1_m, x2_m], [y1_m, y2_m], [z_wall, z_wall],
                'k-', linewidth=3
            )
    
    # Mark access points
    if access_points:
        for ap in access_points:
            x_ap = ap.x / 100.0
            y_ap = ap.y / 100.0
            z_ap = -30  # Top of signal range
            ax.scatter([x_ap], [y_ap], [z_ap], c='blue', s=100, marker='^')
    
    # Colorbar
    cbar = fig.colorbar(surf, ax=ax, shrink=0.5, aspect=10)
    cbar.set_label('RSSI (dBm)')
    
    ax.set_xlabel('X (meters)')
    ax.set_ylabel('Y (meters)')
    ax.set_zlabel('RSSI (dBm)')
    ax.set_title(title)
    ax.view_init(elev=30, azim=60)
    
    plt.tight_layout()
    
    if save_path:
        plt.savefig(save_path, dpi=150, bbox_inches='tight')
    
    return fig


def plot_multi_ap_3d(
    access_points: List[AccessPoint],
    walls: List[Wall],
    width: int,
    height: int,
    step: int = 20,
    pixels_per_meter: float = 100.0,
    figsize: Tuple[int, int] = (16, 12),
    save_path: str = None
):
    """
    Create 3D plot showing coverage from multiple APs.
    
    Args:
        access_points: List of access points
        walls: List of walls
        width: Map width
        height: Map height
        step: Calculation step
        pixels_per_meter: Scale factor
        figsize: Figure size
        save_path: Path to save image (optional)
    
    Returns:
        matplotlib Figure object
    """
    from mpl_toolkits.mplot3d import Axes3D
    from .sinr import calculate_signal_power
    
    # Calculate signal map
    x_coords = np.arange(0, width, step)
    y_coords = np.arange(0, height, step)
    
    # Create signal map for each AP
    signal_maps = []
    for ap in access_points:
        signal_map = np.full((len(y_coords), len(x_coords)), -100.0)
        
        for iy, y in enumerate(y_coords):
            for ix, x in enumerate(x_coords):
                signal_map[iy, ix] = calculate_signal_power(
                    ap, x, y, walls, pixels_per_meter
                )
        
        signal_maps.append(signal_map)
    
    # Create figure with subplots
    n_aps = len(access_points)
    cols = min(2, n_aps)
    rows = (n_aps + cols - 1) // cols
    
    fig = plt.figure(figsize=figsize)
    
    X, Y = np.meshgrid(x_coords / 100.0, y_coords / 100.0)
    
    for i, (ap, signal_map) in enumerate(zip(access_points, signal_maps)):
        ax = fig.add_subplot(rows, cols, i + 1, projection='3d')
        
        surf = ax.plot_surface(
            X, Y, signal_map,
            cmap=plt.cm.RdYlGn,
            vmin=-90, vmax=-30,
            edgecolor='none',
            alpha=0.9
        )
        
        # Mark AP
        ax.scatter([ap.x / 100.0], [ap.y / 100.0], [-25], 
                  c='blue', s=100, marker='^')
        
        ax.set_xlabel('X (m)')
        ax.set_ylabel('Y (m)')
        ax.set_zlabel('RSSI (dBm)')
        ax.set_title(f'AP {i+1}: {ap.frequency_band}')
        ax.view_init(elev=30, azim=45)
    
    plt.suptitle('3D Coverage from Multiple Access Points')
    plt.tight_layout()
    
    if save_path:
        plt.savefig(save_path, dpi=150, bbox_inches='tight')
    
    return fig
