"""
Wi-Fi Planner Advisor Module.

This module provides automatic access point placement and optimization.
"""
import numpy as np
from typing import List, Tuple, Optional
from .models import AccessPoint, Wall


class CoverageAnalyzer:
    """Analyze Wi-Fi coverage and identify problem areas."""
    
    def __init__(
        self,
        width: int,
        height: int,
        walls: List[Wall],
        pixels_per_meter: float = 100.0
    ):
        self.width = width
        self.height = height
        self.walls = walls
        self.pixels_per_meter = pixels_per_meter
    
    def calculate_coverage_map(
        self,
        access_points: List[AccessPoint],
        step: int = 10
    ) -> Tuple[np.ndarray, np.ndarray, np.ndarray]:
        """
        Calculate coverage map for given access points.
        
        Returns:
            Tuple of (coverage_map, x_coords, y_coords)
            coverage_map: 2D array where 1 = covered, 0 = not covered
        """
        from .sinr import calculate_signal_power
        
        x_coords = np.arange(0, self.width, step)
        y_coords = np.arange(0, self.height, step)
        
        coverage_map = np.zeros((len(y_coords), len(x_coords)))
        
        for iy, y in enumerate(y_coords):
            for ix, x in enumerate(x_coords):
                # Find best signal at this point
                best_signal = -100.0
                for ap in access_points:
                    signal = calculate_signal_power(
                        ap, x, y, self.walls, self.pixels_per_meter
                    )
                    if signal > best_signal:
                        best_signal = signal
                
                # Mark as covered if signal > threshold
                if best_signal >= -70:  # -70 dBm threshold
                    coverage_map[iy, ix] = 1
        
        return coverage_map, x_coords, y_coords
    
    def calculate_coverage_percentage(
        self,
        access_points: List[AccessPoint],
        threshold: float = -70.0
    ) -> float:
        """Calculate percentage of area covered."""
        from .sinr import calculate_signal_power
        
        # Sample points on a grid
        step = 20
        x_coords = np.arange(0, self.width, step)
        y_coords = np.arange(0, self.height, step)
        
        covered_count = 0
        total_count = 0
        
        for y in y_coords:
            for x in x_coords:
                total_count += 1
                best_signal = -100.0
                for ap in access_points:
                    signal = calculate_signal_power(
                        ap, x, y, self.walls, self.pixels_per_meter
                    )
                    if signal > best_signal:
                        best_signal = signal
                
                if best_signal >= threshold:
                    covered_count += 1
        
        if total_count == 0:
            return 0.0
        
        return (covered_count / total_count) * 100


class AccessPointAdvisor:
    """
    Advisor for automatic access point placement.
    
    Algorithm:
    1. Analyze room dimensions and obstacles
    2. Calculate optimal number of APs based on coverage area
    3. Place APs in optimal positions
    4. Verify coverage
    """
    
    def __init__(
        self,
        width: int,
        height: int,
        walls: List[Wall],
        pixels_per_meter: float = 100.0
    ):
        self.width = width
        self.height = height
        self.walls = walls
        self.pixels_per_meter = pixels_per_meter
        self.analyzer = CoverageAnalyzer(width, height, walls, pixels_per_meter)
    
    def estimate_required_aps(
        self,
        target_coverage: float = 95.0,
        min_signal: float = -70.0
    ) -> int:
        """
        Estimate required number of APs for target coverage.
        
        Args:
            target_coverage: Target coverage percentage (0-100)
            min_signal: Minimum signal strength in dBm
        
        Returns:
            Estimated number of APs
        """
        # Simple estimation based on area
        width_m = self.width / self.pixels_per_meter
        height_m = self.height / self.pixels_per_meter
        area_m2 = width_m * height_m
        
        # Typical AP covers ~500m² indoor
        # Adjust for walls (reduce coverage by 20% per wall)
        wall_penalty = len(self.walls) * 0.2
        effective_area = area_m2 * (1 - min(wall_penalty, 0.8))
        
        # Calculate APs needed
        aps_needed = max(1, int(np.ceil(effective_area / 500)))
        
        return aps_needed
    
    def find_optimal_positions(
        self,
        num_aps: int,
        existing_aps: List[AccessPoint] = None
    ) -> List[Tuple[float, float]]:
        """
        Find optimal positions for APs.
        
        Uses grid-based approach with coverage optimization.
        
        Args:
            num_aps: Number of APs to place
            existing_aps: List of existing APs to keep
        
        Returns:
            List of (x, y) positions in pixels
        """
        from .sinr import calculate_signal_power
        
        # Start with existing APs
        positions = []
        if existing_aps:
            positions = [(ap.x, ap.y) for ap in existing_aps]
        
        # Add more APs as needed
        while len(positions) < num_aps:
            # Find position with worst coverage
            best_pos = None
            best_min_signal = -100.0
            
            # Try grid positions
            step = max(50, min(self.width, self.height) // 10)
            
            for x in range(step, self.width - step, step):
                for y in range(step, self.height - step, step):
                    # Check if position is valid (not inside a wall)
                    if self._is_inside_wall(x, y):
                        continue
                    
                    # Calculate minimum signal at this position
                    min_signal = 100.0
                    for px, py in positions:
                        ap = AccessPoint(px, py, power=20, frequency_band="2.4GHz")
                        signal = calculate_signal_power(
                            ap, x, y, self.walls, self.pixels_per_meter
                        )
                        if signal < min_signal:
                            min_signal = signal
                    
                    # Choose position with worst coverage (to improve it)
                    if min_signal < best_min_signal:
                        best_min_signal = min_signal
                        best_pos = (x, y)
            
            if best_pos:
                positions.append(best_pos)
            else:
                # Fallback: place at grid center
                mid_x = self.width // 2
                mid_y = self.height // 2
                positions.append((mid_x, mid_y))
                break
        
        return positions
    
    def _is_inside_wall(self, x: float, y: float, margin: float = 20.0) -> bool:
        """Check if point is inside a wall."""
        for wall in self.walls:
            # Simple check: distance to wall segment
            dist = self._point_to_segment_distance(
                x, y,
                wall.x1, wall.y1, wall.x2, wall.y2
            )
            if dist < margin:
                return True
        return False
    
    def _point_to_segment_distance(
        self,
        px: float, py: float,
        x1: float, y1: float,
        x2: float, y2: float
    ) -> float:
        """Calculate distance from point to line segment."""
        dx = x2 - x1
        dy = y2 - y1
        
        if dx == 0 and dy == 0:
            return np.sqrt((px - x1)**2 + (py - y1)**2)
        
        t = max(0, min(1, ((px - x1) * dx + (py - y1) * dy) / (dx * dx + dy * dy)))
        
        nearest_x = x1 + t * dx
        nearest_y = y1 + t * dy
        
        return np.sqrt((px - nearest_x)**2 + (py - nearest_y)**2)
    
    def recommend_placement(
        self,
        target_coverage: float = 95.0,
        min_signal: float = -70.0,
        frequency_band: str = "2.4GHz",
        power: float = 20.0
    ) -> List[AccessPoint]:
        """
        Recommend AP placement for target coverage.
        
        Args:
            target_coverage: Target coverage percentage
            min_signal: Minimum signal strength in dBm
            frequency_band: "2.4GHz" or "5GHz"
            power: AP transmit power in dBm
        
        Returns:
            List of recommended AccessPoints
        """
        # Estimate required APs
        num_aps = self.estimate_required_aps(target_coverage, min_signal)
        
        # Find optimal positions
        positions = self.find_optimal_positions(num_aps)
        
        # Create AP objects
        aps = []
        for i, (x, y) in enumerate(positions):
            ap = AccessPoint(x, y, power, frequency_band)
            ap.channel = self._suggest_channel(i, frequency_band)
            aps.append(ap)
        
        return aps
    
    def _suggest_channel(self, ap_index: int, band: str) -> int:
        """Suggest best channel for AP based on its index."""
        if band == "2.4GHz":
            # Use non-overlapping channels: 1, 6, 11
            channels = [1, 6, 11]
            return channels[ap_index % 3]
        else:
            # 5GHz - use channels 36, 40, 44, 48, etc.
            base = 36
            return base + (ap_index % 16) * 4
    
    def optimize_existing_aps(
        self,
        existing_aps: List[AccessPoint],
        target_coverage: float = 95.0
    ) -> Tuple[List[AccessPoint], float]:
        """
        Optimize existing AP positions.
        
        Returns:
            Tuple of (optimized APs, coverage percentage)
        """
        from scipy.optimize import minimize
        
        # Simple optimization: adjust positions slightly
        optimized = []
        
        for ap in existing_aps:
            # Try small adjustments
            best_x, best_y = ap.x, ap.y
            best_signal = self._evaluate_position(ap.x, ap.y)
            
            for dx in [-20, 0, 20]:
                for dy in [-20, 0, 20]:
                    new_x = ap.x + dx
                    new_y = ap.y + dy
                    
                    # Check bounds
                    if new_x < 0 or new_x > self.width:
                        continue
                    if new_y < 0 or new_y > self.height:
                        continue
                    
                    # Check walls
                    if self._is_inside_wall(new_x, new_y):
                        continue
                    
                    signal = self._evaluate_position(new_x, new_y)
                    if signal > best_signal:
                        best_signal = signal
                        best_x, best_y = new_x, new_y
            
            new_ap = AccessPoint(best_x, best_y, ap.power, ap.frequency_band)
            new_ap.channel = ap.channel
            optimized.append(new_ap)
        
        coverage = self.analyzer.calculate_coverage_percentage(optimized)
        
        return optimized, coverage
    
    def _evaluate_position(self, x: float, y: float) -> float:
        """Evaluate signal quality at position."""
        from .sinr import calculate_signal_power
        
        ap = AccessPoint(x, y, power=20, frequency_band="2.4GHz")
        
        # Calculate average signal at grid points
        step = 40
        signals = []
        
        for gx in range(0, self.width, step):
            for gy in range(0, self.height, step):
                signal = calculate_signal_power(
                    ap, gx, gy, self.walls, self.pixels_per_meter
                )
                signals.append(signal)
        
        if not signals:
            return -100.0
        
        return np.mean(signals)


class ChannelOptimizer:
    """Optimize channel assignments for multiple APs."""
    
    def __init__(self, walls: List[Wall], pixels_per_meter: float = 100.0):
        self.walls = walls
        self.pixels_per_meter = pixels_per_meter
    
    def optimize_channels(
        self,
        access_points: List[AccessPoint],
        band: str = "2.4GHz"
    ) -> List[int]:
        """
        Optimize channel assignments to minimize interference.
        
        Args:
            access_points: List of APs
            band: "2.4GHz" or "5GHz"
        
        Returns:
            List of optimal channel assignments
        """
        if band == "2.4GHz":
            return self._optimize_24ghz(access_points)
        else:
            return self._optimize_5ghz(access_points)
    
    def _optimize_24ghz(self, aps: List[AccessPoint]) -> List[int]:
        """Optimize 2.4GHz channels (1, 6, 11)."""
        channels = [1, 6, 11]
        
        # Simple greedy assignment
        assigned = []
        for i, ap in enumerate(aps):
            # Try each channel and find best
            best_channel = channels[0]
            best_score = -1000
            
            for ch in channels:
                ap.channel = ch
                score = self._calculate_interference_score(aps)
                if score > best_score:
                    best_score = score
                    best_channel = ch
            
            assigned.append(best_channel)
        
        return assigned
    
    def _optimize_5ghz(self, aps: List[AccessPoint]) -> List[int]:
        """Optimize 5GHz channels."""
        # Use UNII-1 channels: 36, 40, 44, 48
        channels = [36, 40, 44, 48, 52, 56, 60, 64,
                   100, 104, 108, 112, 116, 120, 124, 128,
                   132, 136, 140, 144, 149, 153, 157, 161, 165]
        
        assigned = []
        for i, ap in enumerate(aps):
            # Use different channel for each AP
            ch = channels[i % len(channels)]
            assigned.append(ch)
        
        return assigned
    
    def _calculate_interference_score(self, aps: List[AccessPoint]) -> float:
        """Calculate interference score (higher is better)."""
        from .sinr import calculate_signal_power, get_channel_weight
        
        total_score = 0.0
        
        for i, ap in enumerate(aps):
            for j, other_ap in enumerate(aps):
                if i == j:
                    continue
                
                # Get channel weight
                weight = get_channel_weight(
                    ap.channel, other_ap.channel, ap.frequency_band
                )
                
                if weight > 0:
                    # Calculate interference
                    signal = calculate_signal_power(
                        other_ap, ap.x, ap.y, self.walls, self.pixels_per_meter
                    )
                    total_score -= weight * signal
        
        return total_score
