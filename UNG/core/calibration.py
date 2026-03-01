"""
Calibration module for Wi-Fi signal propagation model.

This module provides calibration capabilities to improve accuracy
by comparing calculated values with real-world measurements.
"""
import numpy as np
from typing import List, Tuple, Dict, Optional
from .models import AccessPoint, Wall


class CalibrationPoint:
    """A single calibration measurement point."""
    
    def __init__(self, x: float, y: float, measured_dbm: float):
        self.x = x
        self.y = y
        self.measured_dbm = measured_dbm
        self.calculated_dbm = None
        self.error = None


class Calibration:
    """
    Calibration class for Wi-Fi propagation model.
    
    Allows adjusting the model based on real-world measurements
    to improve accuracy.
    """
    
    def __init__(self):
        self.points: List[CalibrationPoint] = []
        self.offset_db = 0.0  # Global offset in dBm
        self.exponent = 2.0   # Path loss exponent (2 = free space)
        self.material_factors: Dict[str, float] = {}  # Per-material correction
        
        # Statistics
        self.mean_error = 0.0
        self.std_error = 0.0
        self.max_error = 0.0
    
    def add_measurement(self, x: float, y: float, measured_dbm: float):
        """Add a measurement point for calibration."""
        point = CalibrationPoint(x, y, measured_dbm)
        self.points.append(point)
    
    def calibrate(
        self,
        access_points: List[AccessPoint],
        walls: List[Wall],
        pixels_per_meter: float = 100.0
    ):
        """
        Run calibration based on measurements.
        
        Calculates the optimal offset and material factors.
        """
        if not self.points:
            return
        
        from .sinr import calculate_signal_power
        
        errors = []
        
        # Calculate errors for each point
        for point in self.points:
            # Find best AP signal at this point
            best_signal = -100.0
            for ap in access_points:
                signal = calculate_signal_power(
                    ap, point.x, point.y, walls, pixels_per_meter
                )
                if signal > best_signal:
                    best_signal = signal
            
            point.calculated_dbm = best_signal
            point.error = best_signal - point.measured_dbm
            errors.append(point.error)
        
        # Calculate optimal global offset (average error)
        self.offset_db = np.mean(errors)
        
        # Calculate statistics
        errors = np.array(errors)
        self.mean_error = np.mean(errors)
        self.std_error = np.std(errors)
        self.max_error = np.max(np.abs(errors))
    
    def apply(self, signal_dbm: float) -> float:
        """Apply calibration to a signal value."""
        return signal_dbm - self.offset_db
    
    def apply_to_map(
        self,
        signal_map: np.ndarray
    ) -> np.ndarray:
        """Apply calibration to entire signal map."""
        return signal_map - self.offset_db
    
    def get_statistics(self) -> Dict[str, float]:
        """Get calibration statistics."""
        return {
            "offset_db": self.offset_db,
            "mean_error": self.mean_error,
            "std_error": self.std_error,
            "max_error": self.max_error,
            "num_points": len(self.points)
        }
    
    def clear(self):
        """Clear all calibration data."""
        self.points.clear()
        self.offset_db = 0.0
        self.exponent = 2.0
        self.material_factors.clear()
        self.mean_error = 0.0
        self.std_error = 0.0
        self.max_error = 0.0


class MeasurementImporter:
    """
    Import measurements from various sources.
    """
    
    @staticmethod
    def import_csv(filepath: str) -> List[Tuple[float, float, float]]:
        """
        Import measurements from CSV file.
        
        Expected format: x,y,signal_dbm
        
        Returns:
            List of (x, y, signal_dbm) tuples
        """
        measurements = []
        
        try:
            with open(filepath, 'r') as f:
                for line in f:
                    line = line.strip()
                    if not line or line.startswith('#'):
                        continue
                    
                    parts = line.split(',')
                    if len(parts) >= 3:
                        try:
                            x = float(parts[0].strip())
                            y = float(parts[1].strip())
                            signal = float(parts[2].strip())
                            measurements.append((x, y, signal))
                        except ValueError:
                            continue
        except FileNotFoundError:
            print(f"File not found: {filepath}")
        
        return measurements
    
    @staticmethod
    def import_ekahau(filepath: str) -> List[Tuple[float, float, float]]:
        """
        Import measurements from Ekahau survey file.
        
        Note: This is a placeholder. Ekahau uses .esurvey files
        which are binary/encrypted. Would need proper library.
        
        For now, supports simple CSV format exported from Ekahau.
        """
        # Try CSV first
        if filepath.endswith('.csv'):
            return MeasurementImporter.import_csv(filepath)
        
        # For .esurvey files, would need proper library
        print("Ekahau .esurvey format not supported directly.")
        print("Please export to CSV from Ekahau.")
        return []


class CalibrationManager:
    """
    Manages calibration for the entire application.
    
    Singleton pattern to keep calibration state globally available.
    """
    
    _instance = None
    
    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
            cls._instance.calibration = Calibration()
        return cls._instance
    
    def get_calibration(self) -> Calibration:
        """Get current calibration object."""
        return self.calibration
    
    def reset(self):
        """Reset calibration."""
        self.calibration.clear()
    
    def is_calibrated(self) -> bool:
        """Check if calibration has been performed."""
        return len(self.calibration.points) > 0


# Global instance
_calibration_manager = CalibrationManager()


def get_calibration() -> Calibration:
    """Get global calibration instance."""
    return _calibration_manager.get_calibration()
