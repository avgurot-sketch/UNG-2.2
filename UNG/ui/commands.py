"""
Система команд для реализации паттерна Command.

Этот модуль содержит классы команд для операций добавления,
удаления и модификации объектов на холсте.
"""
from abc import ABC, abstractmethod
from typing import TYPE_CHECKING, Any, Dict, List, Optional

if TYPE_CHECKING:
    from .canvas import Canvas


class Command(ABC):
    """Базовый класс команды для паттерна Command."""
    
    @abstractmethod
    def execute(self) -> None:
        """Выполнить команду."""
        pass
    
    @abstractmethod
    def undo(self) -> None:
        """Отменить команду."""
        pass
    
    @abstractmethod
    def redo(self) -> None:
        """Повторить команду."""
        pass
    
    def __repr__(self) -> str:
        return f"{self.__class__.__name__}()"


class AddWallCommand(Command):
    """Команда добавления стены."""
    
    def __init__(self, canvas: 'Canvas', wall_data: Dict[str, Any]):
        self.canvas = canvas
        self.wall_data = wall_data
        self.wall_id: Optional[str] = None
    
    def execute(self) -> None:
        from core.models import Wall
        wall = Wall(
            x1=self.wall_data['x1'],
            y1=self.wall_data['y1'],
            x2=self.wall_data['x2'],
            y2=self.wall_data['y2'],
            material=self.wall_data.get('material', 'Гипсокартон')
        )
        self.canvas.walls.append(wall)
        self.wall_id = id(wall)
    
    def undo(self) -> None:
        if self.wall_id:
            self.canvas.walls = [w for w in self.canvas.walls if id(w) != self.wall_id]
    
    def redo(self) -> None:
        self.execute()


class AddRoomCommand(Command):
    """Команда добавления комнаты."""
    
    def __init__(self, canvas: 'Canvas', room_data: Dict[str, Any]):
        self.canvas = canvas
        self.room_data = room_data
        self.room_id: Optional[str] = None
    
    def execute(self) -> None:
        from core.models import Room
        room = Room(
            x=self.room_data['x'],
            y=self.room_data['y'],
            width=self.room_data['width'],
            height=self.room_data['height'],
            material=self.room_data.get('material', 'Гипсокартон')
        )
        self.canvas.rooms.append(room)
        self.room_id = id(room)
    
    def undo(self) -> None:
        if self.room_id:
            self.canvas.rooms = [r for r in self.canvas.rooms if id(r) != self.room_id]
    
    def redo(self) -> None:
        self.execute()


class AddAccessPointCommand(Command):
    """Команда добавления точки доступа."""
    
    def __init__(self, canvas: 'Canvas', ap_data: Dict[str, Any]):
        self.canvas = canvas
        self.ap_data = ap_data
        self.ap_id: Optional[str] = None
    
    def execute(self) -> None:
        from core.models import AccessPoint
        ap = AccessPoint(
            x=self.ap_data['x'],
            y=self.ap_data['y'],
            power=self.ap_data.get('power', 20.0),
            model=self.ap_data.get('model', None)
        )
        self.canvas.access_points.append(ap)
        self.ap_id = id(ap)
    
    def undo(self) -> None:
        if self.ap_id:
            self.canvas.access_points = [ap for ap in self.canvas.access_points if id(ap) != self.ap_id]
    
    def redo(self) -> None:
        self.execute()


class DeleteObjectCommand(Command):
    """Команда удаления объекта."""
    
    def __init__(self, canvas: 'Canvas', obj_type: str, obj_index: int, obj_data: Dict[str, Any]):
        self.canvas = canvas
        self.obj_type = obj_type  # 'wall', 'room', 'ap', 'polygon'
        self.obj_index = obj_index
        self.obj_data = obj_data
    
    def execute(self) -> None:
        if self.obj_type == 'wall':
            if 0 <= self.obj_index < len(self.canvas.walls):
                self.canvas.walls.pop(self.obj_index)
        elif self.obj_type == 'room':
            if 0 <= self.obj_index < len(self.canvas.rooms):
                self.canvas.rooms.pop(self.obj_index)
        elif self.obj_type == 'ap':
            if 0 <= self.obj_index < len(self.canvas.access_points):
                self.canvas.access_points.pop(self.obj_index)
        elif self.obj_type == 'polygon':
            if 0 <= self.obj_index < len(self.canvas.polygons):
                self.canvas.polygons.pop(self.obj_index)
    
    def undo(self) -> None:
        # Восстанавливаем объект
        if self.obj_type == 'wall':
            from core.models import Wall
            wall = Wall(**self.obj_data)
            self.canvas.walls.insert(self.obj_index, wall)
        elif self.obj_type == 'room':
            from core.models import Room
            room = Room(**self.obj_data)
            self.canvas.rooms.insert(self.obj_index, room)
        elif self.obj_type == 'ap':
            from core.models import AccessPoint
            ap = AccessPoint(**self.obj_data)
            self.canvas.access_points.insert(self.obj_index, ap)
    
    def redo(self) -> None:
        self.execute()


class MoveObjectCommand(Command):
    """Команда перемещения объекта."""
    
    def __init__(self, canvas: 'Canvas', obj_type: str, obj_index: int, 
                 old_pos: Dict[str, float], new_pos: Dict[str, float]):
        self.canvas = canvas
        self.obj_type = obj_type
        self.obj_index = obj_index
        self.old_pos = old_pos
        self.new_pos = new_pos
    
    def execute(self) -> None:
        self._apply_position(self.new_pos)
    
    def undo(self) -> None:
        self._apply_position(self.old_pos)
    
    def redo(self) -> None:
        self._apply_position(self.new_pos)
    
    def _apply_position(self, pos: Dict[str, float]) -> None:
        if self.obj_type == 'wall':
            if 0 <= self.obj_index < len(self.canvas.walls):
                wall = self.canvas.walls[self.obj_index]
                wall.x1 = pos['x1']
                wall.y1 = pos['y1']
                wall.x2 = pos['x2']
                wall.y2 = pos['y2']
        elif self.obj_type == 'room':
            if 0 <= self.obj_index < len(self.canvas.rooms):
                room = self.canvas.rooms[self.obj_index]
                room.x = pos['x']
                room.y = pos['y']
        elif self.obj_type == 'ap':
            if 0 <= self.obj_index < len(self.canvas.access_points):
                ap = self.canvas.access_points[self.obj_index]
                ap.x = pos['x']
                ap.y = pos['y']


class ChangeMaterialCommand(Command):
    """Команда изменения материала стены/комнаты."""
    
    def __init__(self, canvas: 'Canvas', obj_type: str, obj_index: int,
                 old_material: str, new_material: str):
        self.canvas = canvas
        self.obj_type = obj_type
        self.obj_index = obj_index
        self.old_material = old_material
        self.new_material = new_material
    
    def execute(self) -> None:
        self._apply_material(self.new_material)
    
    def undo(self) -> None:
        self._apply_material(self.old_material)
    
    def redo(self) -> None:
        self._apply_material(self.new_material)
    
    def _apply_material(self, material: str) -> None:
        if self.obj_type == 'wall':
            if 0 <= self.obj_index < len(self.canvas.walls):
                self.canvas.walls[self.obj_index].material = material
        elif self.obj_type == 'room':
            if 0 <= self.obj_index < len(self.canvas.rooms):
                self.canvas.rooms[self.obj_index].material = material


class CommandManager:
    """Менеджер команд для реализации undo/redo."""
    
    def __init__(self, max_history: int = 50):
        self._undo_stack: List[Command] = []
        self._redo_stack: List[Command] = []
        self._max_history = max_history
    
    @property
    def can_undo(self) -> bool:
        return len(self._undo_stack) > 0
    
    @property
    def can_redo(self) -> bool:
        return len(self._redo_stack) > 0
    
    def execute(self, command: Command) -> None:
        """Выполнить команду и добавить в историю."""
        command.execute()
        self._undo_stack.append(command)
        self._redo_stack.clear()
        
        # Ограничить размер истории
        if len(self._undo_stack) > self._max_history:
            self._undo_stack.pop(0)
    
    def undo(self) -> bool:
        """Отменить последнюю команду."""
        if not self.can_undo:
            return False
        
        command = self._undo_stack.pop()
        command.undo()
        self._redo_stack.append(command)
        return True
    
    def redo(self) -> bool:
        """Повторить отменённую команду."""
        if not self.can_redo:
            return False
        
        command = self._redo_stack.pop()
        command.redo()
        self._undo_stack.append(command)
        return True
    
    def clear(self) -> None:
        """Очистить историю команд."""
        self._undo_stack.clear()
        self._redo_stack.clear()
    
    def get_undo_description(self) -> str:
        """Получить описание команды для отмены."""
        if self.can_undo:
            return str(self._undo_stack[-1])
        return ""
    
    def get_redo_description(self) -> str:
        """Получить описание команды для повтора."""
        if self.can_redo:
            return str(self._redo_stack[-1])
        return ""
