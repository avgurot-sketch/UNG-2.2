"""
Константы проекта Wi-Fi Planner.

Этот модуль содержит все константы приложения:
- режимы инструментов
- настройки по умолчанию
- цвета
- параметры отображения
"""
from enum import Enum
from typing import Dict
from PyQt5.QtGui import QColor


# ==================== Режимы инструментов ====================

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


# ==================== Настройки холста по умолчанию ====================

class CanvasDefaults:
    """Значения по умолчанию для холста."""
    # Масштаб
    PIXELS_PER_METER = 100.0  # 100 пикселей = 1 метр
    
    # Размеры ячеек сетки (в пикселях)
    CELL_05M = 50   # 0.5 метра
    CELL_1M = 100   # 1 метр
    CELL_2M = 200   # 2 метра
    
    # Параметры зума
    MIN_ZOOM = 0.1
    MAX_ZOOM = 5.0
    ZOOM_STEP = 1.2
    
    # Размеры элементов
    AP_RADIUS = 8
    HANDLE_RADIUS = 8
    HEATMAP_STEP = 10
    
    # Сетка
    DEFAULT_GRID_SIZE = 50
    MIN_GRID_SIZE = 10
    
    # Undo/Redo
    MAX_HISTORY = 50
    
    # Минимальный размер объекта
    MIN_OBJECT_SIZE = 5  # пикселей
    
    # Радиусы для определения близости
    AP_DETECTION_RADIUS = 18  # ap_radius + 10
    WALL_DETECTION_RADIUS = 10
    ROOM_DETECTION_MARGIN = 10
    HANDLE_DETECTION_MARGIN = 5  # добавляется к handle_radius


# ==================== Цвета ====================

class Colors:
    """Цветовые схемы для приложения."""
    
    # Тёмная тема (по умолчанию)
    DARK_BACKGROUND = QColor(45, 45, 45)
    DARK_GRID_TINY = QColor(60, 60, 60, 40)
    DARK_GRID_SMALL = QColor(70, 70, 70, 80)
    DARK_GRID_LARGE = QColor(90, 90, 90, 120)
    DARK_GRID_METER = QColor(120, 120, 120, 150)
    
    # Светлая тема
    LIGHT_BACKGROUND = QColor(255, 255, 255)
    LIGHT_GRID_TINY = QColor(240, 240, 240, 60)
    LIGHT_GRID_SMALL = QColor(230, 230, 230, 100)
    LIGHT_GRID_LARGE = QColor(200, 200, 200, 150)
    LIGHT_GRID_METER = QColor(160, 160, 160, 180)
    
    # Цвета стен по материалам
    WALL_COLORS: Dict[str, QColor] = {
        "Гипсокартон": QColor(200, 200, 200),
        "Кирпич": QColor(180, 80, 80),
        "Бетон": QColor(120, 120, 120),
        "Стекло": QColor(150, 200, 220, 150),
        "Дерево": QColor(160, 100, 50),
        "Пластик": QColor(200, 200, 180),
        "Металл": QColor(100, 100, 110),
        # Двери
        "Дверь межкомнатная": QColor(160, 100, 50),
        "Дверь тяжёлая": QColor(100, 70, 50),
        "Дверь металлическая": QColor(80, 80, 90),
        # Окна
        "Окно тонкое": QColor(180, 220, 240, 180),
        "Окно стеклопакет": QColor(160, 200, 220, 180),
    }
    
    # Цвета по умолчанию
    DEFAULT_WALL_COLOR = QColor(150, 150, 150)
    
    # Цвета элементов интерфейса
    SELECTION_COLOR = QColor(0, 120, 215)
    HANDLE_COLOR = QColor(255, 255, 255)
    PREVIEW_COLOR = QColor(150, 150, 150, 180)
    RULER_COLOR = QColor(255, 0, 0, 200)
    TEXT_BG_COLOR = QColor(255, 255, 200, 220)
    ROOM_FILL_ALPHA = 25


# ==================== Параметры расчёта ====================

class CalculationDefaults:
    """Параметры по умолчанию для расчёта покрытия."""
    # Уровни сигнала
    MIN_SIGNAL_DBM = -90.0
    MAX_SIGNAL_DBM = -30.0
    
    # Мощность ТД по умолчанию
    DEFAULT_AP_POWER_DBM = 20.0
    
    # Коэффициенты для формулы расчёта
    PATH_LOSS_EXPONENT = 20.0  # Коэффициент затухания
    REFERENCE_LOSS_DB = 40.0    # Потери на 1 метр
    
    # Дополнительное затухание для 5 ГГц
    BAND_LOSS_5G_BASE = 5.0
    BAND_LOSS_5G_FREQ = 6.4   # 20*log10(5/2.4)


# ==================== Текстовые константы ====================

class TextConstants:
    """Текстовые константы для UI."""
    # Горячие клавиши
    KEY_UNDO = "Ctrl+Z"
    KEY_REDO = "Ctrl+Y"
    KEY_NEW = "Ctrl+N"
    KEY_OPEN = "Ctrl+O"
    KEY_SAVE = "Ctrl+S"
    KEY_SAVE_AS = "Ctrl+Shift+S"
    KEY_QUIT = "Ctrl+Q"
    KEY_DELETE = "Delete"
    KEY_ESCAPE = "Escape"
    KEY_ENTER = "Enter"
    
    # Подсказки
    ZOOM_INSTRUCTION = "Колесо мыши - масштаб"
    PAN_INSTRUCTION = "Средняя кнопка - панорамирование"
    POLYGON_HINT = "Enter - завершить"
    
    # Сообщения
    MSG_NO_AP = "Нет точек доступа для расчета!"
    MSG_SAVE_ERROR = "Ошибка сохранения проекта"
    MSG_LOAD_ERROR = "Ошибка загрузки проекта"


# ==================== Форматы ====================

class FormatDefaults:
    """Форматы данных."""
    # Формат проекта
    PROJECT_EXTENSION = ".wfp"
    PROJECT_FILTER = "Wi-Fi Planner Project (*.wfp)"
    
    # Форматы изображений
    IMAGE_FILTERS = "Images (*.png *.jpg *.jpeg *.bmp)"
    
    # Формат JSON
    JSON_INDENT = 2
    JSON_ENSURE_ASCII = False


# ==================== Экспорт ====================

def get_color_for_material(material: str) -> QColor:
    """
    Получить цвет для материала стены.
    
    Args:
        material: Название материала
    
    Returns:
        QColor для материала
    """
    return Colors.WALL_COLORS.get(material, Colors.DEFAULT_WALL_COLOR)


def get_grid_colors(dark_theme: bool = True) -> Dict[str, QColor]:
    """
    Получить цвета сетки для текущей темы.
    
    Args:
        dark_theme: Использовать тёмную тему
    
    Returns:
        Словарь с цветами сетки
    """
    if dark_theme:
        return {
            'tiny': Colors.DARK_GRID_TINY,
            'small': Colors.DARK_GRID_SMALL,
            'large': Colors.DARK_GRID_LARGE,
            'meter': Colors.DARK_GRID_METER,
            'background': Colors.DARK_BACKGROUND,
        }
    else:
        return {
            'tiny': Colors.LIGHT_GRID_TINY,
            'small': Colors.LIGHT_GRID_SMALL,
            'large': Colors.LIGHT_GRID_LARGE,
            'meter': Colors.LIGHT_GRID_METER,
            'background': Colors.LIGHT_BACKGROUND,
        }
