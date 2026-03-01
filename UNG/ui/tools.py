"""
Инструменты для редактирования плана этажа.

Этот модуль содержит классы инструментов для различных операций:
- рисование стен, комнат, полигонов
- размещение точек доступа
- редактирование объектов
- удаление объектов
- измерение расстояний
"""
from abc import ABC, abstractmethod
from typing import Optional, Tuple, List
from PyQt5.QtCore import QPoint, pyqtSignal
from PyQt5.QtGui import QPainter, QColor, QPen, QBrush


class Tool(ABC):
    """
    Базовый абстрактный класс для всех инструментов.
    
    Инструменты инкапсулируют поведение при работе с холстом:
    - обработка нажатий мыши
    - обработка перемещения мыши
    - отрисовка предпросмотра
    - реакция на клавиатуру
    """
    
    # Сигналы инструмента
    objects_changed = pyqtSignal()  # Изменились объекты на холсте
    mode_changed = pyqtSignal(str)  # Изменился режим инструмента
    
    def __init__(self, canvas=None):
        """
        Инициализация инструмента.
        
        Args:
            canvas: Ссылка на холст (PlanCanvas)
        """
        self._canvas = canvas
        self._is_active = False
    
    @property
    def canvas(self):
        """Получить ссылку на холст."""
        return self._canvas
    
    @canvas.setter
    def canvas(self, value):
        """Установить ссылку на холст."""
        self._canvas = value
    
    def activate(self):
        """Активация инструмента. Вызывается при выборе инструмента."""
        self._is_active = True
        self.on_activate()
    
    def deactivate(self):
        """Деактивация инструмента. Вызывается при переключении на другой инструмент."""
        self._is_active = False
        self.on_deactivate()
    
    @property
    def is_active(self) -> bool:
        """Проверить, активен ли инструмент."""
        return self._is_active
    
    def on_activate(self):
        """Обработка активации. Переопределите в подклассах."""
        pass
    
    def on_deactivate(self):
        """Обработка деактивации. Переопределите в подклассах."""
        pass
    
    @abstractmethod
    def mouse_press(self, event):
        """
        Обработка нажатия кнопки мыши.
        
        Args:
            event: QMouseEvent
        """
        pass
    
    @abstractmethod
    def mouse_move(self, event):
        """
        Обработка перемещения мыши.
        
        Args:
            event: QMouseEvent
        """
        pass
    
    @abstractmethod
    def mouse_release(self, event):
        """
        Обработка отпускания кнопки мыши.
        
        Args:
            event: QMouseEvent
        """
        pass
    
    def key_press(self, event):
        """
        Обработка нажатия клавиши.
        
        Args:
            event: QKeyEvent
        
        Returns:
            True если событие обработано, False иначе
        """
        return False
    
    def draw_preview(self, painter: QPainter):
        """
        Отрисовка предпросмотра на холсте.
        
        Args:
            painter: Объект QPainter для рисования
        """
        pass
    
    def get_cursor(self):
        """
        Получить курсор для инструмента.
        
        Returns:
            Qt.CursorShape
        """
        return None


class SelectTool(Tool):
    """
    Инструмент выбора и перемещения объектов.
    """
    
    def __init__(self, canvas=None):
        super().__init__(canvas)
        self._selected_object = None
    
    def mouse_press(self, event):
        """Выбор объекта при клике."""
        pass
    
    def mouse_move(self, event):
        """Перемещение выбранного объекта."""
        pass
    
    def mouse_release(self, event):
        """Завершение перемещения."""
        pass


class WallTool(Tool):
    """
    Инструмент рисования стен (линий).
    """
    
    def __init__(self, canvas=None):
        super().__init__(canvas)
        self._start_point: Optional[QPoint] = None
        self._preview_point: Optional[QPoint] = None
    
    def on_activate(self):
        """Сброс состояния при активации."""
        self._start_point = None
        self._preview_point = None
    
    def mouse_press(self, event):
        """Начало рисования стены."""
        pass
    
    def mouse_move(self, event):
        """Обновление предпросмотра стены."""
        pass
    
    def mouse_release(self, event):
        """Завершение рисования стены."""
        pass


class RoomTool(Tool):
    """
    Инструмент рисования комнат (прямоугольников).
    """
    
    def __init__(self, canvas=None):
        super().__init__(canvas)
        self._start_point: Optional[QPoint] = None
        self._preview_point: Optional[QPoint] = None
    
    def on_activate(self):
        """Сброс состояния при активации."""
        self._start_point = None
        self._preview_point = None
    
    def mouse_press(self, event):
        """Начало рисования комнаты."""
        pass
    
    def mouse_move(self, event):
        """Обновление предпросмотра комнаты."""
        pass
    
    def mouse_release(self, event):
        """Завершение рисования комнаты."""
        pass


class PolygonTool(Tool):
    """
    Инструмент рисования полигонов (многоугольников).
    """
    
    def __init__(self, canvas=None):
        super().__init__(canvas)
        self._points: List[QPoint] = []
    
    def on_activate(self):
        """Сброс точек при активации."""
        self._points = []
    
    def mouse_press(self, event):
        """Добавление точки полигона."""
        pass
    
    def mouse_move(self, event):
        """Обновление предпросмотра."""
        pass
    
    def mouse_release(self, event):
        """Завершение (если нужно)."""
        pass


class AccessPointTool(Tool):
    """
    Инструмент размещения точек доступа.
    """
    
    def mouse_press(self, event):
        """Размещение точки доступа."""
        pass
    
    def mouse_move(self, event):
        """Перемещение (опционально предпросмотр)."""
        pass
    
    def mouse_release(self, event):
        """Завершение размещения."""
        pass


class DeleteTool(Tool):
    """
    Инструмент удаления объектов.
    """
    
    def mouse_press(self, event):
        """Удаление объекта под курсором."""
        pass
    
    def mouse_move(self, event):
        """Подсветка объекта под курсором."""
        pass
    
    def mouse_release(self, event):
        """Завершение удаления."""
        pass


class RulerTool(Tool):
    """
    Инструмент линейки (измерения расстояний).
    """
    
    def __init__(self, canvas=None):
        super().__init__(canvas)
        self._start_point: Optional[QPoint] = None
        self._end_point: Optional[QPoint] = None
    
    def on_activate(self):
        """Сброс состояния при активации."""
        self._start_point = None
        self._end_point = None
    
    def mouse_press(self, event):
        """Начало измерения."""
        pass
    
    def mouse_move(self, event):
        """Обновление конечной точки."""
        pass
    
    def mouse_release(self, event):
        """Завершение измерения."""
        pass


class EditWallTool(Tool):
    """
    Инструмент редактирования стен.
    """
    
    def mouse_press(self, event):
        """Выбор стены или её маркера."""
        pass
    
    def mouse_move(self, event):
        """Перемещение стены или изменение размера."""
        pass
    
    def mouse_release(self, event):
        """Завершение редактирования."""
        pass


class EditRoomTool(Tool):
    """
    Инструмент редактирования комнат.
    """
    
    def mouse_press(self, event):
        """Выбор комнаты или её угла."""
        pass
    
    def mouse_move(self, event):
        """Перемещение комнаты или изменение размера."""
        pass
    
    def mouse_release(self, event):
        """Завершение редактирования."""
        pass


# Реестр инструментов
TOOL_REGISTRY = {
    'select': SelectTool,
    'wall': WallTool,
    'room': RoomTool,
    'polygon': PolygonTool,
    'ap': AccessPointTool,
    'delete': DeleteTool,
    'ruler': RulerTool,
    'edit_wall': EditWallTool,
    'edit_room': EditRoomTool,
}


def create_tool(tool_name: str, canvas=None) -> Optional[Tool]:
    """
    Фабрика для создания инструментов по имени.
    
    Args:
        tool_name: Имя инструмента ('select', 'wall', 'room' и т.д.)
        canvas: Ссылка на холст
    
    Returns:
        Экземпляр инструмента или None, если инструмент не найден
    """
    tool_class = TOOL_REGISTRY.get(tool_name)
    if tool_class:
        return tool_class(canvas)
    return None
