"""
Data models for Wi-Fi coverage simulation.
"""
from dataclasses import dataclass
from typing import Tuple


# Material types for walls
WALL_MATERIALS = [
    "Гипсокартон",
    "Кирпич",
    "Бетон",
    "Стекло",
    "Дерево",
    "Пластик",
    "Металл",
    # Doors
    "Дверь межкомнатная",
    "Дверь тяжёлая",
    "Дверь металлическая",
    # Windows
    "Окно тонкое",
    "Окно стеклопакет",
]


# Wall attenuation coefficients (dB per wall crossing)
# Values for 2.4GHz Wi-Fi signals
WALL_ATTENUATION_24G = {
    "Гипсокартон": 3,
    "Кирпич": 10,
    "Бетон": 15,
    "Стекло": 2,
    "Дерево": 5,
    "Пластик": 3,
    "Металл": 35,
    # Doors
    "Дверь межкомнатная": 3,
    "Дверь тяжёлая": 10,
    "Дверь металлическая": 35,
    # Windows
    "Окно тонкое": 2,
    "Окно стеклопакет": 5,
}

# Wall attenuation coefficients for 5GHz Wi-Fi signals
WALL_ATTENUATION_5G = {
    "Гипсокартон": 5,
    "Кирпич": 15,
    "Бетон": 25,
    "Стекло": 4,
    "Дерево": 8,
    "Пластик": 5,
    "Металл": 40,
    # Doors
    "Дверь межкомнатная": 5,
    "Дверь тяжёлая": 15,
    "Дверь металлическая": 40,
    # Windows
    "Окно тонкое": 4,
    "Окно стеклопакет": 8,
}

# For backward compatibility
WALL_ATTENUATION = WALL_ATTENUATION_24G


# Area types for different environments
AREA_TYPES = [
    "None",  # No specific area type
    "Cubicle Office Area",  # European office with partitions
    "Closed Office Area",  # Standard office with rooms
    "Elevator Shaft",  # Elevator shaft
    "Warehouse Stock Low",  # Low stock warehouse
    "Warehouse Stock Medium",  # Medium stock warehouse
    "Warehouse Stock High",  # High stock warehouse
]

# Area attenuation factors (multipliers for base signal)
# These represent additional attenuation due to area characteristics
AREA_ATTENUATION = {
    "None": 1.0,
    "Cubicle Office Area": 1.0,  # Partitions, typical office
    "Closed Office Area": 1.2,  # More enclosed spaces
    "Elevator Shaft": 1.5,  # Metal shaft, high attenuation
    "Warehouse Stock Low": 1.0,  # Open space, low stock
    "Warehouse Stock Medium": 1.1,  # Some shelves
    "Warehouse Stock High": 1.3,  # Dense shelving
}


@dataclass
class Wall:
    """
    Represents a wall segment on the floor plan.
    """
    x1: float
    y1: float
    x2: float
    y2: float
    material: str = "Гипсокартон"

    def get_coords(self) -> Tuple[float, float, float, float]:
        """Return wall coordinates as tuple."""
        return (self.x1, self.y1, self.x2, self.y2)

    def length_pixels(self) -> float:
        """Calculate wall length in pixels."""
        import math
        return math.sqrt((self.x2 - self.x1) ** 2 + (self.y2 - self.y1) ** 2)
    
    def length_meters(self, pixels_per_meter: float = 100.0) -> float:
        """Calculate wall length in meters."""
        return self.length_pixels() / pixels_per_meter
    
    def get_attenuation(self, frequency_band: str = "2.4GHz") -> float:
        """
        Get attenuation coefficient for this wall's material.
        
        Args:
            frequency_band: "2.4GHz" or "5GHz"
        
        Returns:
            Attenuation in dB
        """
        if frequency_band == "5GHz":
            return WALL_ATTENUATION_5G.get(self.material, 5)
        return WALL_ATTENUATION_24G.get(self.material, 3)
    
    def is_near_point(self, x: float, y: float, threshold: float = 10.0) -> bool:
        """
        Check if a point is near this wall.
        
        Args:
            x, y: Point coordinates
            threshold: Distance threshold in pixels
        
        Returns:
            True if point is within threshold distance of the wall
        """
        dx = self.x2 - self.x1
        dy = self.y2 - self.y1
        length_sq = dx * dx + dy * dy
        if length_sq == 0:
            return False
        t = max(0, min(1, ((x - self.x1) * dx + (y - self.y1) * dy) / length_sq))
        nearest_x = self.x1 + t * dx
        nearest_y = self.y1 + t * dy
        dist = (x - nearest_x) ** 2 + (y - nearest_y) ** 2
        return dist <= threshold ** 2
    
    def get_handle_at(self, x: float, y: float, handle_radius: float = 13.0) -> str:
        """
        Check which handle (endpoint) is near the given point.
        
        Args:
            x, y: Point coordinates
            handle_radius: Radius for handle detection
        
        Returns:
            'start', 'end', or None
        """
        start_dist = (x - self.x1) ** 2 + (y - self.y1) ** 2
        if start_dist <= handle_radius ** 2:
            return 'start'
        end_dist = (x - self.x2) ** 2 + (y - self.y2) ** 2
        if end_dist <= handle_radius ** 2:
            return 'end'
        return None
    
    def get_midpoint(self) -> Tuple[float, float]:
        """Get the midpoint coordinates of the wall."""
        return ((self.x1 + self.x2) / 2, (self.y1 + self.y2) / 2)


@dataclass
class Room:
    """
    Represents a room/area on the floor plan.
    """
    x1: float
    y1: float
    x2: float
    y2: float
    material: str = "Гипсокартон"  # Wall material for room boundaries
    area_type: str = "Closed Office Area"  # Area type for attenuation
    
    def get_coords(self) -> Tuple[float, float, float, float]:
        """Return room coordinates as tuple."""
        return (self.x1, self.y1, self.x2, self.y2)
    
    def contains_point(self, x: float, y: float) -> bool:
        """Check if a point is inside this room."""
        return self.x1 <= x <= self.x2 and self.y1 <= y <= self.y2
    
    def get_attenuation_factor(self) -> float:
        """Get attenuation factor for this area type."""
        return AREA_ATTENUATION.get(self.area_type, 1.0)
    
    def to_walls(self) -> list:
        """
        Convert room to a list of 4 walls.
        
        Returns:
            List of Wall objects representing the room boundaries.
        """
        walls = []
        walls.append(Wall(self.x1, self.y1, self.x2, self.y1, self.material))
        walls.append(Wall(self.x2, self.y1, self.x2, self.y2, self.material))
        walls.append(Wall(self.x2, self.y2, self.x1, self.y2, self.material))
        walls.append(Wall(self.x1, self.y2, self.x1, self.y1, self.material))
        return walls
    
    def width_pixels(self) -> float:
        """Calculate room width in pixels."""
        return abs(self.x2 - self.x1)
    
    def height_pixels(self) -> float:
        """Calculate room height in pixels."""
        return abs(self.y2 - self.y1)
    
    def width_meters(self, pixels_per_meter: float = 100.0) -> float:
        """Calculate room width in meters."""
        return self.width_pixels() / pixels_per_meter
    
    def height_meters(self, pixels_per_meter: float = 100.0) -> float:
        """Calculate room height in meters."""
        return self.height_pixels() / pixels_per_meter
    
    def center_x(self) -> float:
        """Get the center X coordinate of the room."""
        return (self.x1 + self.x2) / 2
    
    def center_y(self) -> float:
        """Get the center Y coordinate of the room."""
        return (self.y1 + self.y2) / 2
    
    def is_near_point(self, x: float, y: float, margin: float = 10.0) -> bool:
        """
        Check if a point is near the room boundaries.
        
        Args:
            x, y: Point coordinates
            margin: Margin distance in pixels
        
        Returns:
            True if point is within margin of the room
        """
        return (self.x1 - margin <= x <= self.x2 + margin and 
                self.y1 - margin <= y <= self.y2 + margin)
    
    def get_handle_at(self, x: float, y: float, handle_radius: float = 13.0) -> str:
        """
        Check which corner handle is near the given point.
        
        Args:
            x, y: Point coordinates
            handle_radius: Radius for handle detection
        
        Returns:
            'tl', 'tr', 'bl', 'br', or None
        """
        handles = {
            'tl': (self.x1, self.y1),
            'tr': (self.x2, self.y1),
            'bl': (self.x1, self.y2),
            'br': (self.x2, self.y2),
        }
        for name, (hx, hy) in handles.items():
            if (x - hx) ** 2 + (y - hy) ** 2 <= handle_radius ** 2:
                return name
        return None
    
    def get_diagonal_pixels(self) -> float:
        """Calculate diagonal size in pixels."""
        return ((self.x2 - self.x1) ** 2 + (self.y2 - self.y1) ** 2) ** 0.5
    
    def get_diagonal_meters(self, pixels_per_meter: float = 100.0) -> float:
        """Calculate diagonal size in meters."""
        return self.get_diagonal_pixels() / pixels_per_meter


@dataclass
class Zone:
    """
    Represents a coverage zone or exclusion zone.
    """
    id: str
    name: str
    points: list  # List of (x, y) tuples forming a polygon
    zone_type: str = "coverage"  # "coverage" or "exclusion"
    
    def contains_point(self, x: float, y: float) -> bool:
        """
        Check if a point is inside this zone using ray casting algorithm.
        """
        if len(self.points) < 3:
            return False
        
        n = len(self.points)
        inside = False
        
        p1x, p1y = self.points[0]
        for i in range(1, n + 1):
            p2x, p2y = self.points[i % n]
            if y > min(p1y, p2y):
                if y <= max(p1y, p2y):
                    if x <= max(p1x, p2x):
                        if p1y != p2y:
                            xinters = (y - p1y) * (p2x - p1x) / (p2y - p1y) + p1x
                        if p1x == p2x or x <= xinters:
                            inside = not inside
            p1x, p1y = p2x, p2y
        
        return inside


@dataclass
class AccessPointModel:
    """
    Represents an access point model with its specifications.
    """
    model_name: str
    manufacturer: str = "Generic"
    bands: list = None  # ["2.4GHz", "5GHz"] or ["2.4GHz"] or ["5GHz"]
    ap_type: str = "Indoor"  # "Indoor" or "Outdoor"
    max_power: float = 20.0  # dBm
    antenna_gain: float = 3.0  # dBi
    
    def __post_init__(self):
        if self.bands is None:
            self.bands = ["2.4GHz", "5GHz"]
    
    def supports_band(self, band: str) -> bool:
        """Check if AP supports the given band."""
        return band in self.bands
    
    def is_dual_band(self) -> bool:
        """Check if AP supports both bands."""
        return "2.4GHz" in self.bands and "5GHz" in self.bands
    
    def is_concurrent(self) -> bool:
        """Check if AP is concurrent dual band."""
        return self.is_dual_band()


# Default access point model
DEFAULT_AP_MODEL = AccessPointModel(
    model_name="Generic AP",
    manufacturer="Generic",
    bands=["2.4GHz", "5GHz"],
    ap_type="Indoor",
    max_power=20.0,
    antenna_gain=3.0
)


@dataclass
class AccessPoint:
    """
    Represents a Wi-Fi access point placed on the floor plan.
    """
    x: float
    y: float
    power: float = 20.0  # dBm
    model: AccessPointModel = None
    frequency_band: str = "2.4GHz"  # "2.4GHz" or "5GHz"
    channel: int = 0  # 0 = auto, or specific channel
    
    def __post_init__(self):
        if self.model is None:
            self.model = DEFAULT_AP_MODEL
    
    def distance_to(self, x: float, y: float) -> float:
        """Calculate distance to a point in pixels."""
        import math
        return math.sqrt((self.x - x) ** 2 + (self.y - y) ** 2)
    
    def is_near_point(self, x: float, y: float, radius: float = 18.0) -> bool:
        """
        Check if a point is near this access point.
        
        Args:
            x, y: Point coordinates
            radius: Detection radius in pixels
        
        Returns:
            True if point is within radius of the AP
        """
        return (x - self.x) ** 2 + (y - self.y) ** 2 <= radius ** 2
    
    def distance_to_meters(self, x: float, y: float, pixels_per_meter: float = 100.0) -> float:
        """Calculate distance to a point in meters."""
        return self.distance_to(x, y) / pixels_per_meter

    def signal_strength_at(self, x: float, y: float, pixels_per_meter: float = 100.0) -> float:
        """
        Calculate signal strength at a given point.
        
        Formula: signal = power - 40 - 20*log10(distance_meters)
        
        Args:
            x, y: Point coordinates in pixels
            pixels_per_meter: Scale factor (100 pixels = 1 meter by default)
        
        Returns:
            Signal strength in dBm
        """
        import math
        distance_pixels = self.distance_to(x, y)
        distance_meters = distance_pixels / pixels_per_meter
        
        if distance_meters < 0.01:  # Avoid log(0)
            return self.power
        
        signal = self.power - 40 - 20 * math.log10(distance_meters)
        return signal
    
    def signal_strength_at_with_band(self, x: float, y: float, 
                                     pixels_per_meter: float = 100.0,
                                     frequency_band: str = "2.4GHz") -> float:
        """
        Calculate signal strength with consideration for frequency band.
        
        5GHz has additional path loss compared to 2.4GHz.
        """
        # Base signal calculation
        signal = self.signal_strength_at(x, y, pixels_per_meter)
        
        # Add 5GHz additional path loss (approximately 5-10 dB difference)
        if frequency_band == "5GHz":
            # Additional path loss for 5GHz vs 2.4GHz
            signal -= 5  # Base difference
            
            # Frequency-dependent path loss
            import math
            distance_pixels = self.distance_to(x, y)
            distance_meters = distance_pixels / pixels_per_meter
            if distance_meters > 1:
                # Additional loss: 20*log10(f5/f2.4) ≈ 6.4 dB
                signal -= 6.4
        
        return signal
