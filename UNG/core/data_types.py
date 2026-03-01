"""
Общие типы данных для проекта Wi-Fi Planner.

Этот модуль содержит определения типов, dataclass и enum,
используемых во всех частях приложения.
"""
from dataclasses import dataclass
from enum import Enum
from typing import List, Optional, Tuple, Union


# ==================== Enum ====================

class ToolMode(str, Enum):
    """Режимы работы инструментов."""
    SELECT = "select"
    WALL = "wall"
    ROOM = "room"
    POLYGON = "polygon"
    AP = "ap"
    DELETE = "delete"
    RULER = "ruler"
    EDIT_WALL = "edit_wall"
    EDIT_ROOM = "edit_room"


class WallMaterial(str, Enum):
    """Материалы стен."""
    DRYWALL = "Гипсокартон"
    BRICK = "Кирпич"
    CONCRETE = "Бетон"
    GLASS = "Стекло"
    WOOD = "Дерево"
    PLASTIC = "Пластик"
    METAL = "Металл"
    DOOR_INTERIOR = "Дверь межкомнатная"
    DOOR_HEAVY = "Дверь тяжёлая"
    DOOR_METAL = "Дверь металлическая"
    WINDOW_THIN = "Окно тонкое"
    WINDOW_DOUBLE = "Окно стеклопакет"


class RoomMaterial(str, Enum):
    """Материалы для комнат."""
    DRYWALL = "Гипсокартон"
    BRICK = "Кирпич"
    CONCRETE = "Бетон"


class FrequencyBand(str, Enum):
    """Частотные диапазоны Wi-Fi."""
    BAND_2_4GHZ = "2.4GHz"
    BAND_5GHZ = "5GHz"
    BAND_BOTH = "both"


class APType(str, Enum):
    """Типы точек доступа."""
    INDOOR = "indoor"
    OUTDOOR = "outdoor"


class ZoneType(str, Enum):
    """Типы зон."""
    COVERAGE = "coverage"
    EXCLUSION = "exclusion"


class AreaType(str, Enum):
    """Типы помещений."""
    CUBICLE_OFFICE = "Cubicle Office"
    CLOSED_OFFICE = "Closed Office"
    ELEVATOR_SHAFT = "Elevator Shaft"
    WAREHOUSE_LOW = "Warehouse Stock Low"
    WAREHOUSE_MEDIUM = "Warehouse Stock Medium"
    WAREHOUSE_HIGH = "Warehouse Stock High"


class ObjectType(str, Enum):
    """Типы объектов на холсте."""
    WALL = "wall"
    ROOM = "room"
    AP = "ap"
    POLYGON = "polygon"
    ZONE = "zone"


# ==================== Dataclasses ====================

@dataclass
class Point:
    """Точка на холсте."""
    x: float
    y: float
    
    def to_tuple(self) -> Tuple[float, float]:
        return (self.x, self.y)
    
    def distance_to(self, other: 'Point') -> float:
        """Расстояние до другой точки."""
        return ((self.x - other.x) ** 2 + (self.y - other.y) ** 2) ** 0.5
    
    def __add__(self, other: 'Point') -> 'Point':
        return Point(self.x + other.x, self.y + other.y)
    
    def __sub__(self, other: 'Point') -> 'Point':
        return Point(self.x - other.x, self.y - other.y)
    
    def __mul__(self, scalar: float) -> 'Point':
        return Point(self.x * scalar, self.y * scalar)


@dataclass
class Size:
    """Размер объекта."""
    width: float
    height: float


@dataclass
class Rect:
    """Прямоугольная область."""
    x: float
    y: float
    width: float
    height: float
    
    @property
    def left(self) -> float:
        return self.x
    
    @property
    def right(self) -> float:
        return self.x + self.width
    
    @property
    def top(self) -> float:
        return self.y
    
    @property
    def bottom(self) -> float:
        return self.y + self.height
    
    def contains_point(self, x: float, y: float) -> bool:
        """Проверить, содержит ли точка."""
        return self.left <= x <= self.right and self.top <= y <= self.bottom
    
    def intersects(self, other: 'Rect') -> bool:
        """Проверить пересечение с другим прямоугольником."""
        return not (
            self.right < other.left or
            self.left > other.right or
            self.bottom < other.top or
            self.top > other.bottom
        )


@dataclass
class WallData:
    """Данные о стене."""
    x1: float
    y1: float
    x2: float
    y2: float
    material: str = "Гипсокартон"
    
    @property
    def start(self) -> Point:
        return Point(self.x1, self.y1)
    
    @property
    def end(self) -> Point:
        return Point(self.x2, self.y2)
    
    @property
    def length(self) -> float:
        return self.start.distance_to(self.end)
    
    @property
    def midpoint(self) -> Point:
        return Point((self.x1 + self.x2) / 2, (self.y1 + self.y2) / 2)


@dataclass
class RoomData:
    """Данные о комнате."""
    x: float
    y: float
    width: float
    height: float
    material: str = "Гипсокартон"


@dataclass
class AccessPointData:
    """Данные о точке доступа."""
    x: float
    y: float
    power: float = 20.0
    model: Optional[str] = None
    name: Optional[str] = None


@dataclass
class PolygonData:
    """Данные о полигоне."""
    points: List[Point]
    material: str = "Гипсокартон"
    filled: bool = False


@dataclass
class ZoneData:
    """Данные о зоне."""
    name: str
    zone_type: ZoneType
    points: List[Point]


# ==================== Type Aliases ====================

# Координаты
Coordinate = Union[Tuple[float, float], Point]
Coordinates = List[Coordinate]

# Цвета (R, G, B, A)
Color = Tuple[int, int, int, int]
ColorRGB = Tuple[int, int, int]

# Результат проверки
HitResult = Optional[Tuple[ObjectType, int]]  # (тип объекта, индекс)

# Сигнал тепловой карты
SignalStrength = float  # dBm

# Результат расчёта
HeatmapResult = Tuple[
    'numpy.ndarray',  # heatmap values
    'numpy.ndarray',  # x coordinates
    'numpy.ndarray',  # y coordinates
]
