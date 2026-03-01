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
    "Железобетон",
    "Стекло",
    "Дерево",
    "Пластик",
    "Металл",
    "Пенобетон",
    "Керамзитобетон",
    "Керамоблок",
    "Шлакоблок",
    # Doors
    "Дверь межкомнатная",
    "Дверь тяжёлая",
    "Дверь металлическая",
    # Windows
    "Окно тонкое",
    "Окно стеклопакет",
    "Окно тройной стеклопакет",
]


# Wall attenuation coefficients (dB per wall crossing)
# Real values based on measurements and research
# Format: dB per wall crossing at specified thickness
WALL_ATTENUATION_24G = {
    # Standard walls
    "Гипсокартон": 3,         # 12mm drywall
    "Кирпич": 10,              # 120mm brick
    "Бетон": 15,               # 200mm concrete
    "Железобетон": 20,         # 200mm reinforced concrete
    "Пенобетон": 8,            # 200mm aerated concrete
    "Керамзитобетон": 12,      # 200mm expanded clay concrete
    "Керамоблок": 6,           # 200mm ceramic block
    "Шлакоблок": 10,           # 200mm cinder block
    # Other materials
    "Стекло": 2,               # 4mm glass
    "Дерево": 5,               # 50mm wood
    "Пластик": 3,              # 10mm plastic
    "Металл": 35,              # metal (acts as reflector/blocker)
    # Doors
    "Дверь межкомнатная": 3,   # Hollow core door
    "Дверь тяжёлая": 10,       # Solid core door
    "Дверь металлическая": 35,  # Metal door
    # Windows
    "Окно тонкое": 2,           # Single pane
    "Окно стеклопакет": 5,     # Double pane
    "Окно тройной стеклопакет": 7,  # Triple pane
}

# Wall attenuation coefficients for 5GHz Wi-Fi signals
# 5GHz has higher attenuation through materials
WALL_ATTENUATION_5G = {
    # Standard walls
    "Гипсокартон": 5,         # +2dB vs 2.4GHz
    "Кирпич": 15,              # +5dB
    "Бетон": 25,               # +10dB
    "Железобетон": 30,         # +10dB
    "Пенобетон": 12,           # +4dB
    "Керамзитобетон": 18,     # +6dB
    "Керамоблок": 9,           # +3dB
    "Шлакоблок": 15,           # +5dB
    # Other materials
    "Стекло": 4,               # +2dB
    "Дерево": 8,               # +3dB
    "Пластик": 5,              # +2dB
    "Металл": 40,              # +5dB
    # Doors
    "Дверь межкомнатная": 5,   # +2dB
    "Дверь тяжёлая": 15,      # +5dB
    "Дверь металлическая": 40, # +5dB
    # Windows
    "Окно тонкое": 4,          # +2dB
    "Окно стеклопакет": 8,    # +3dB
    "Окно тройной стеклопакет": 12,  # +5dB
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


# Default wall thickness in cm for each material
WALL_THICKNESS = {
    "Гипсокартон": 12,     # 12mm
    "Кирпич": 12,          # 120mm = 12cm
    "Бетон": 20,            # 200mm = 20cm
    "Железобетон": 20,      # 200mm = 20cm
    "Пенобетон": 20,        # 200mm = 20cm
    "Керамзитобетон": 20,   # 200mm = 20cm
    "Керамоблок": 20,       # 200mm = 20cm
    "Шлакоблок": 20,        # 200mm = 20cm
    "Стекло": 0.4,          # 4mm
    "Дерево": 5,            # 50mm
    "Пластик": 1,           # 10mm
    "Металл": 0.5,          # 5mm (acts as reflector)
    "Дверь межкомнатная": 4, # 40mm
    "Дверь тяжёлая": 5,     # 50mm
    "Дверь металлическая": 0.5,
    "Окно тонкое": 0.4,     # 4mm
    "Окно стеклопакет": 2,  # 24mm (2+16+4)
    "Окно тройной стеклопакет": 3.6,  # 36mm (4+12+4+12+4)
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
    thickness_cm: float = None  # Wall thickness in cm, None = use default

    def __post_init__(self):
        # Set default thickness based on material if not specified
        if self.thickness_cm is None:
            self.thickness_cm = WALL_THICKNESS.get(self.material, 15)

    # For backward compatibility - thickness as property
    @property
    def width(self) -> float:
        """Get wall thickness in cm (alias for thickness_cm)."""
        return self.thickness_cm
    
    @width.setter
    def width(self, value: float):
        """Set wall thickness in cm."""
        self.thickness_cm = value

    def get_coords(self) -> Tuple[float, float, float, float]:
        """Return wall coordinates as tuple."""
        return (self.x1, self.y1, self.x2, self.y2)
    
    def to_dict(self) -> dict:
        """Convert wall to dictionary for serialization."""
        return {
            'x1': self.x1,
            'y1': self.y1,
            'x2': self.x2,
            'y2': self.y2,
            'material': self.material,
            'thickness_cm': self.thickness_cm
        }
    
    @classmethod
    def from_dict(cls, data: dict) -> 'Wall':
        """Create wall from dictionary."""
        return cls(
            x1=data['x1'],
            y1=data['y1'],
            x2=data['x2'],
            y2=data['y2'],
            material=data.get('material', 'Гипсокартон'),
            thickness_cm=data.get('thickness_cm')
        )
    
    def get_attenuation_with_thickness(self, frequency_band: str = "2.4GHz") -> float:
        """
        Get attenuation coefficient accounting for wall thickness.
        
        Formula: attenuation = base_attenuation * (thickness / reference_thickness)
        
        Thicker walls attenuate more signal.
        
        Args:
            frequency_band: "2.4GHz" or "5GHz"
        
        Returns:
            Attenuation in dB
        """
        base_atten = self.get_attenuation(frequency_band)
        
        # Get reference thickness for this material
        ref_thickness = WALL_THICKNESS.get(self.material, 15)
        
        # Calculate thickness factor (linear scaling)
        thickness_factor = self.thickness_cm / ref_thickness if ref_thickness > 0 else 1.0
        
        # Apply thickness factor (min 0.5, max 3.0 to avoid extreme values)
        thickness_factor = max(0.5, min(3.0, thickness_factor))
        
        return base_atten * thickness_factor

    def length_pixels(self) -> float:
        """Calculate wall length in pixels."""
        import math
        return math.sqrt((self.x2 - self.x1) ** 2 + (self.y2 - self.y1) ** 2)
    
    def length_meters(self, pixels_per_meter: float = 100.0) -> float:
        """Calculate wall length in meters."""
        return self.length_pixels() / pixels_per_meter
    
    def get_attenuation(self, frequency_band: str = "2.4GHz", band: str = None) -> float:
        """
        Get attenuation coefficient for this wall's material.
        
        Args:
            frequency_band: "2.4GHz" or "5GHz"
            band: Alias for frequency_band (for backward compatibility)
        
        Returns:
            Attenuation in dB
        """
        # Support both "band" and "frequency_band" parameters
        if band is not None:
            frequency_band = band
        # Support both "5GHz" and "5g" formats
        if frequency_band in ("5GHz", "5g"):
            return WALL_ATTENUATION_5G.get(self.material, 5)
        return WALL_ATTENUATION_24G.get(self.material, 3)
    
    def is_near_point(self, x: float, y: float, threshold: float = 10.0) -> bool:
        """
        Check if a point is near this wall.
        
        Args:
            x, y: Point coordinates
            threshold: Distance threshold in pixels
        
        Returns:
            True if point is within threshold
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
    
    def to_dict(self) -> dict:
        """Convert room to dictionary for serialization."""
        return {
            'x1': self.x1,
            'y1': self.y1,
            'x2': self.x2,
            'y2': self.y2,
            'material': self.material,
            'area_type': self.area_type
        }


# Zone attenuation factors for different zone types
ZONE_ATTENUATION = {
    "coverage": 1.0,
    "exclusion": 100.0,
}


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
    
    def get_attenuation_factor(self) -> float:
        """Get attenuation factor for this zone type."""
        return ZONE_ATTENUATION.get(self.zone_type, 1.0)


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




# Interference source types with their characteristics
INTERFERENCE_TYPES = {
    "neighbor_wifi": {
        "name": "Соседний Wi-Fi",
        "power_dbm": -70,
        "band": "2.4GHz",
        "duty_cycle": 0.5,  # How often it transmits
        "bandwidth_mhz": 20,
    },
    "microwave": {
        "name": "Микроволновка",
        "power_dbm": -60,
        "band": "2.4GHz",
        "duty_cycle": 0.5,  # 50% duty cycle when running
        "bandwidth_mhz": 100,  # Wideband noise
    },
    "bluetooth": {
        "name": "Bluetooth",
        "power_dbm": -70,
        "band": "2.4GHz",
        "duty_cycle": 0.125,  # Short packets, low duty cycle
        "bandwidth_mhz": 1,
    },
    "dect": {
        "name": "DECT телефон",
        "power_dbm": -65,
        "band": "1.9GHz",
        "duty_cycle": 0.1,
        "bandwidth_mhz": 1.92,  # 1.9GHz band, 1.92MHz channels
    },
    "baby_monitor": {
        "name": "Радионяня",
        "power_dbm": -60,
        "band": "2.4GHz",
        "duty_cycle": 0.8,  # Continuous transmission
        "bandwidth_mhz": 2,
    },
    "industrial": {
        "name": "Промышленное оборудование",
        "power_dbm": -50,
        "band": "2.4GHz",
        "duty_cycle": 0.3,
        "bandwidth_mhz": 100,
    },
    "power_line": {
        "name": "Высоковольтная линия",
        "power_dbm": -80,
        "band": "0.05GHz",  # 50Hz
        "duty_cycle": 1.0,
        "bandwidth_mhz": 0.001,
    },
    "medical": {
        "name": "Медицинское оборудование",
        "power_dbm": -55,
        "band": "2.4GHz",
        "duty_cycle": 0.2,
        "bandwidth_mhz": 50,
    },
}


@dataclass
class InterferenceSource:
    """
    Represents an interference source that affects Wi-Fi signal quality.
    """
    x: float
    y: float
    source_type: str = "neighbor_wifi"  # Type of interference
    name: str = ""
    power_dbm: float = -70  # Transmit power in dBm
    band: str = "2.4GHz"  # Frequency band
    duty_cycle: float = 0.5  # How often it transmits (0-1)
    bandwidth_mhz: float = 20  # Bandwidth in MHz
    enabled: bool = True
    
    def __post_init__(self):
        if self.name == "" and self.source_type in INTERFERENCE_TYPES:
            info = INTERFERENCE_TYPES[self.source_type]
            self.name = info["name"]
            self.power_dbm = info["power_dbm"]
            self.band = info["band"]
            self.duty_cycle = info["duty_cycle"]
            self.bandwidth_mhz = info["bandwidth_mhz"]
    
    @classmethod
    def create(cls, source_type: str, x: float, y: float) -> 'InterferenceSource':
        """Create an interference source of the given type at position x, y."""
        return cls(x=x, y=y, source_type=source_type)
    
    def distance_to(self, x: float, y: float) -> float:
        """Calculate distance to a point in pixels."""
        import math
        return math.sqrt((self.x - x) ** 2 + (self.y - y) ** 2)
    
    def interference_power_at(self, x: float, y: float, pixels_per_meter: float = 100.0) -> float:
        """
        Calculate interference power at a given point.
        
        Args:
            x, y: Point coordinates in pixels
            pixels_per_meter: Scale factor
        
        Returns:
            Interference power in dBm
        """
        import math
        distance_pixels = self.distance_to(x, y)
        distance_meters = distance_pixels / pixels_per_meter
        
        if distance_meters < 0.01:
            return self.power_dbm
        
        # Calculate path loss for interference source
        # Use same FSPL formula as Wi-Fi
        freq_mhz = 2400  # Default
        if self.band == "5GHz":
            freq_mhz = 5200
        elif self.band == "1.9GHz":
            freq_mhz = 1900
        elif self.band == "0.05GHz":
            freq_mhz = 50  # Power line frequency
        
        distance_km = distance_meters / 1000.0
        fspl = 20 * math.log10(distance_km) + 20 * math.log10(freq_mhz) + 32.44
        
        # Apply duty cycle (intermittent sources have less impact)
        power_with_duty = self.power_dbm + 10 * math.log10(self.duty_cycle)
        
        return power_with_duty - fspl
    
    def to_dict(self) -> dict:
        """Convert to dictionary for serialization."""
        return {
            'x': self.x,
            'y': self.y,
            'source_type': self.source_type,
            'name': self.name,
            'power_dbm': self.power_dbm,
            'band': self.band,
            'duty_cycle': self.duty_cycle,
            'bandwidth_mhz': self.bandwidth_mhz,
            'enabled': self.enabled,
        }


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
        
        # Frequency in MHz
        freq_mhz = 5200 if self.frequency_band == "5GHz" else 2400
        
        # Convert to km for FSPL formula
        distance_km = distance_meters / 1000.0
        
        # FSPL = 20*log10(d_km) + 20*log10(f_MHz) + 32.44
        fspl = 20 * math.log10(distance_km) + 20 * math.log10(freq_mhz) + 32.44
        
        signal = self.power - fspl
        return signal
    
    def signal_strength_at_with_band(self, x: float, y: float, 
                                     pixels_per_meter: float = 100.0,
                                     frequency_band: str = "2.4GHz") -> float:
        """
        Calculate signal strength with consideration for frequency band.
        
        Note: The FSPL formula already accounts for frequency differences.
        This method is kept for backward compatibility.
        """
        import math
        distance_pixels = self.distance_to(x, y)
        distance_meters = distance_pixels / pixels_per_meter
        
        if distance_meters < 0.01:  # At the AP location
            return self.power
        
        # Use the specified frequency band for calculation
        freq_mhz = 5200 if frequency_band == "5GHz" else 2400
        
        # Convert to km for FSPL formula
        distance_km = distance_meters / 1000.0
        
        # FSPL = 20*log10(d_km) + 20*log10(f_MHz) + 32.44
        fspl = 20 * math.log10(distance_km) + 20 * math.log10(freq_mhz) + 32.44
        
        signal = self.power - fspl
        return signal
    
    def to_dict(self) -> dict:
        """Convert access point to dictionary for serialization."""
        return {
            'x': self.x,
            'y': self.y,
            'power': self.power,
            'model': self.model.model_name if self.model else "Generic AP",
            'frequency_band': self.frequency_band,
            'channel': self.channel
        }
