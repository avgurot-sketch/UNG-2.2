"""
Canvas widget for drawing floor plan, walls, and access points.
"""
import os
from PyQt5.QtWidgets import QWidget, QMessageBox, QScrollArea
from PyQt5.QtCore import Qt, QPoint, QRect, pyqtSignal, QEvent, QPointF
from PyQt5.QtGui import QPainter, QPixmap, QImage, QColor, QPen, QBrush, QFont, QPolygonF
import numpy as np

from core.models import Wall, Room, AccessPoint, WALL_MATERIALS
from core.calculator import calculate_heatmap
from core.ray_tracer import RayTracer, Room as RayRoom, Wall as RayWall, AccessPointAdvanced


class PlanCanvas(QWidget):
    """Main canvas widget for Wi-Fi coverage planning."""
    
    walls_changed = pyqtSignal(list)
    aps_changed = pyqtSignal(list)
    project_modified = pyqtSignal()
    
    # Drawing modes
    MODE_WALL = "wall"
    MODE_ROOM = "room"
    MODE_POLYGON = "polygon"
    MODE_AP = "ap"
    MODE_DELETE = "delete"
    MODE_SELECT = "select"
    MODE_RULER = "ruler"
    MODE_EDIT_WALL = "edit_wall"
    MODE_EDIT_ROOM = "edit_room"
    MODE_MEASURE = "measure"
    
    def __init__(self, parent=None):
        super().__init__(parent)
        
        self.mode = self.MODE_SELECT
        self.floor_plan = None
        self.floor_plan_path = ""
        self.walls = []
        self.access_points = []
        self.rooms = []
        self.polygon_points = []
        
        self.wall_start = None
        self.wall_preview = None
        self.selected_material = WALL_MATERIALS[0]
        self.room_start = None
        self.room_preview = None
        
        self.selected_wall = None
        self.dragging_wall = None
        self.drag_offset = None
        self.resizing_wall = None
        self.resize_handle = None
        self.handle_radius = 8
        
        self.selected_room = None
        self.dragging_room = None
        self.room_drag_offset = None
        
        self.dragging_ap = None
        self.drag_offset_ap = None
        
        self.heatmap_image = None
        self.show_heatmap = False
        
        # Scale: 100 pixels = 1 meter
        self.pixels_per_meter = 100.0
        
        # Grid cell sizes (in pixels):
        # - Smallest cell: 0.5m = 50px
        # - Medium cell: 1m = 100px (2x2 small cells)
        # - Large cell: 2m = 200px (4x4 small cells or 2x2 medium cells)
        self.cell_05m = 50    # 0.5 meters = 50 pixels
        self.cell_1m = 100    # 1 meter = 100 pixels
        self.cell_2m = 200    # 2 meters = 200 pixels
        
        self.zoom_factor = 1.0
        self.min_zoom = 0.1
        self.max_zoom = 5.0
        self.ap_radius = 8
        self.heatmap_step = 8  # Balanced step for performance and detail
        
        self.show_grid = True
        self.grid_size = 50
        self.snap_to_grid = True
        
        self.ruler_start = None
        self.ruler_end = None
        self.ruler_preview = None
        
        self.dark_background = True
        self.panning = False
        self.pan_offset = QPoint(0, 0)
        self.canvas_offset = QPoint(0, 0)
        
        # Undo/Redo system
        self._history = []  # List of snapshots for undo
        self._history_index = -1  # Current position in history
        self._max_history = 50  # Maximum undo steps
        self._is_undo_redo = False  # Flag to prevent recording during undo/redo
        
        # Last mouse position for accurate release coordinates
        self._last_mouse_pos = QPoint(0, 0)
        
        # Cache for grid optimization
        self._grid_cache = None
        self._grid_cache_key = None
        
        self.setMouseTracking(True)
        
        # Default frequency band for new APs
        self.current_frequency_band = "2.4GHz"
        
        # Signal meter mode
        self.signal_meter_mode = False
        self.signal_meter_position = None
        self.signal_meter_dbm = None
        
        # Measure mode callback
        self.measure_callback = None
        
    def set_measure_callback(self, callback):
        """Set callback for measure mode clicks."""
        self.measure_callback = callback
        
    def set_mode(self, mode: str):
        self.mode = mode
        self.wall_start = None
        self.wall_preview = None
        self.room_start = None
        self.room_preview = None
        self.ruler_start = None
        self.ruler_end = None
        self.ruler_preview = None
        self.selected_wall = None
        self.selected_room = None
        self.dragging_wall = None
        self.resizing_wall = None
        self.polygon_points = []
        self.setFocus()
        self.update()
        
    def set_material(self, material: str):
        self.selected_material = material
        
    def set_grid_visible(self, visible: bool):
        self.show_grid = visible
        self.update()
        
    def set_snap_to_grid(self, snap: bool):
        self.snap_to_grid = snap
        
    def set_grid_size(self, size: int):
        self.cell_1m = max(10, size)
        self.cell_2m = self.cell_1m * 2
        self.cell_05m = self.cell_1m // 2
        self.update()
    
    def set_dark_background(self, dark: bool):
        self.dark_background = dark
        self.update()
    
    def zoom_in(self):
        new_zoom = min(self.zoom_factor * 1.2, self.max_zoom)
        if new_zoom != self.zoom_factor:
            self.zoom_factor = new_zoom
            self._update_grid_for_zoom()
            self.update()
    
    def zoom_out(self):
        new_zoom = max(self.zoom_factor / 1.2, self.min_zoom)
        if new_zoom != self.zoom_factor:
            self.zoom_factor = new_zoom
            self._update_grid_for_zoom()
            self.update()
    
    def zoom_reset(self):
        self.zoom_factor = 1.0
        self.canvas_offset = QPoint(0, 0)
        self._update_grid_for_zoom()
        self.update()
    
    def _update_grid_for_zoom(self):
        # Calculate visible grid size based on zoom
        # At zoom 1.0: base grid is 50px (0.5m)
        # At zoom 0.5: base grid becomes 100px visually equivalent
        # This ensures grid stays readable at different zoom levels
        base_cell = self.cell_05m  # Start with smallest cell (0.5m)
        self.grid_size = int(base_cell * self.zoom_factor)
        self.grid_size = max(5, min(100, self.grid_size))
        
    def _get_visual_coords(self, x, y):
        return (x - self.canvas_offset.x()) / self.zoom_factor, (y - self.canvas_offset.y()) / self.zoom_factor
    
    def _get_screen_coords(self, x, y):
        return x * self.zoom_factor + self.canvas_offset.x(), y * self.zoom_factor + self.canvas_offset.y()
        
    def _snap_to_grid_point(self, point: QPoint) -> QPoint:
        if not self.snap_to_grid:
            return point
        # Snap to 0.1m grid (10px)
        cell_01m = 10  # 0.1 meters = 10 pixels
        x = round(point.x() / cell_01m) * cell_01m
        y = round(point.y() / cell_01m) * cell_01m
        return QPoint(x, y)
    
    def _format_distance(self, pixels: float) -> str:
        meters = pixels / self.pixels_per_meter
        if meters >= 1000:
            return f"{meters / 1000:.2f} км"
        elif meters >= 1:
            return f"{meters:.2f} м"
        else:
            cm = meters * 100
            return f"{cm:.1f} см"
        
    def _get_wall_length_text(self, x1: float, y1: float, x2: float, y2: float) -> str:
        length_pixels = np.sqrt((x2 - x1)**2 + (y2 - y1)**2)
        return self._format_distance(length_pixels)
    
    def _get_room_dimensions_text(self, room: Room) -> str:
        width = abs(room.x2 - room.x1)
        height = abs(room.y2 - room.y1)
        width_m = width / self.pixels_per_meter
        height_m = height / self.pixels_per_meter
        return f"{width_m:.2f} × {height_m:.2f} м"
        
    def save_project(self, filepath: str) -> bool:
        import json
        project_data = {
            "version": "1.0",
            "floor_plan_path": self.floor_plan_path,
            "walls": [{"x1": w.x1, "y1": w.y1, "x2": w.x2, "y2": w.y2, "material": w.material} for w in self.walls],
            "rooms": [{"x1": r.x1, "y1": r.y1, "x2": r.x2, "y2": r.y2, "material": r.material} for r in self.rooms],
            "access_points": [{"x": ap.x, "y": ap.y, "power": ap.power, "frequency_band": getattr(ap, 'frequency_band', '2.4GHz')} for ap in self.access_points],
            "settings": {
                "pixels_per_meter": self.pixels_per_meter,
                "grid_size": self.cell_1m,
                "show_grid": self.show_grid,
                "snap_to_grid": self.snap_to_grid,
                "zoom_factor": self.zoom_factor,
                "dark_background": self.dark_background,
                "heatmap_visible": self.show_heatmap,
                "frequency_band": self.current_frequency_band
            }
        }
        try:
            with open(filepath, 'w', encoding='utf-8') as f:
                json.dump(project_data, f, indent=2, ensure_ascii=False)
            return True
        except Exception as e:
            print(f"Error saving project: {e}")
            return False
    
    def load_project(self, filepath: str) -> bool:
        import json
        try:
            with open(filepath, 'r', encoding='utf-8') as f:
                project_data = json.load(f)
            
            if project_data.get("floor_plan_path"):
                fp_path = project_data["floor_plan_path"]
                if not os.path.exists(fp_path):
                    fp_path = os.path.join(os.path.dirname(filepath), os.path.basename(fp_path))
                if os.path.exists(fp_path):
                    self.load_floor_plan(fp_path)
            
            self.walls = []
            for w_data in project_data.get("walls", []):
                self.walls.append(Wall(w_data["x1"], w_data["y1"], w_data["x2"], w_data["y2"], w_data.get("material", "Гипсокартон")))
            
            self.rooms = []
            for r_data in project_data.get("rooms", []):
                self.rooms.append(Room(r_data["x1"], r_data["y1"], r_data["x2"], r_data["y2"], r_data.get("material", "Гипсокартон")))
            
            self.access_points = []
            for ap_data in project_data.get("access_points", []):
                ap = AccessPoint(ap_data["x"], ap_data["y"], ap_data.get("power", 20.0))
                ap.frequency_band = ap_data.get("frequency_band", "2.4GHz")
                self.access_points.append(ap)
            
            settings = project_data.get("settings", {})
            self.pixels_per_meter = settings.get("pixels_per_meter", 100.0)
            self.cell_1m = settings.get("grid_size", 100)
            self.cell_2m = self.cell_1m * 2
            self.cell_05m = self.cell_1m // 2
            self.show_grid = settings.get("show_grid", True)
            self.snap_to_grid = settings.get("snap_to_grid", True)
            self.zoom_factor = settings.get("zoom_factor", 1.0)
            self.dark_background = settings.get("dark_background", False)
            self.current_frequency_band = settings.get("frequency_band", "2.4GHz")
            
            if self.floor_plan is None and (self.walls or self.access_points or self.rooms):
                max_x, max_y = 800, 600
                for wall in self.walls:
                    max_x = max(max_x, wall.x1, wall.x2)
                    max_y = max(max_y, wall.y1, wall.y2)
                for room in self.rooms:
                    max_x = max(max_x, room.x1, room.x2)
                    max_y = max(max_y, room.y1, room.y2)
                for ap in self.access_points:
                    max_x = max(max_x, ap.x)
                    max_y = max(max_y, ap.y)
                self.resize(int(max_x) + 100, int(max_y) + 100)
            
            self.walls_changed.emit(self.walls)
            self.aps_changed.emit(self.access_points)
            self.update()
            
            # Automatically calculate heatmap if it was visible before saving
            if project_data.get("settings", {}).get("heatmap_visible", False):
                self.calculate_coverage()
            
            return True
        except Exception as e:
            print(f"Error loading project: {e}")
            return False
        
    def load_floor_plan(self, filepath: str) -> bool:
        pixmap = QPixmap(filepath)
        if pixmap.isNull():
            return False
        self.floor_plan = pixmap
        self.floor_plan_path = filepath
        self.resize(pixmap.width(), pixmap.height())
        self.show_heatmap = False
        self.update()
        return True
    
    def clear_all(self):
        self.walls = []
        self.rooms = []
        self.access_points = []
        self.wall_start = None
        self.wall_preview = None
        self.room_start = None
        self.room_preview = None
        self.ruler_start = None
        self.ruler_end = None
        self.ruler_preview = None
        self.polygon_points = []
        self.heatmap_image = None
        self.show_heatmap = False
        self.update()
        
    def calculate_coverage(self):
        if not self.access_points:
            QMessageBox.warning(self, "Предупреждение", "Нет точек доступа для расчета!")
            return
        
        if self.floor_plan is not None:
            width = self.floor_plan.width()
            height = self.floor_plan.height()
        else:
            width = max(self.width(), 800)
            height = max(self.height(), 600)
        
        heatmap, x_coords, y_coords = calculate_heatmap(
            self.access_points, self.walls, width, height, self.heatmap_step, self.pixels_per_meter
        )
        
        if heatmap.size == 0:
            return
        
        rgba, alpha_mask = self._heatmap_to_rgba(heatmap)
        h, w = rgba.shape[:2]
        qimage = QImage(rgba.data, w, h, w * 4, QImage.Format_RGBA8888)
        self.heatmap_image = QPixmap.fromImage(qimage)
        self.show_heatmap = True
        self.update()
        
    def visualize_rays(self, num_points: int = 8):
        """
        Visualize ray paths from access points to multiple points in the room.
        
        Args:
            num_points: Number of test points to visualize rays to
        """
        if not self.access_points:
            QMessageBox.warning(self, "Предупреждение", "Нет точек доступа для визуализации!")
            return
        
        # Get canvas dimensions
        if self.floor_plan is not None:
            width = self.floor_plan.width()
            height = self.floor_plan.height()
        else:
            width = max(self.width(), 800)
            height = max(self.height(), 600)
        
        # Convert to meters
        width_m = width / self.pixels_per_meter
        height_m = height / self.pixels_per_meter
        
        # Create ray room
        ray_room = RayRoom(width_m, height_m)
        
        # Add walls
        for wall in self.walls:
            x1_m = wall.x1 / self.pixels_per_meter
            y1_m = wall.y1 / self.pixels_per_meter
            x2_m = wall.x2 / self.pixels_per_meter
            y2_m = wall.y2 / self.pixels_per_meter
            ray_room.walls.append(RayWall(x1_m, y1_m, x2_m, y2_m, wall.material))
        
        # Create tracer
        tracer = RayTracer(ray_room, max_reflections=1)
        
        # Get test points (grid)
        test_points = []
        step = max(1, int(num_points / 2))
        for i in range(step, num_points):
            for j in range(step, num_points):
                x = (i / num_points) * width_m
                y = (j / num_points) * height_m
                test_points.append((x, y))
        
        # Store rays for visualization
        self._ray_test_points = test_points
        self._ray_tracer = tracer
        self._show_rays = True
        
        # Also create simple ray visualization directly on canvas
        self._simple_rays = []
        for ap in self.access_points:
            ap_freq = getattr(ap, 'frequency_band', '2.4GHz')
            freq_mhz = 5200 if ap_freq == "5GHz" else 2400
            ap_adv = AccessPointAdvanced(
                x=ap.x / self.pixels_per_meter,
                y=ap.y / self.pixels_per_meter,
                z=2.5,
                power_dbm=ap.power,
                frequency_mhz=freq_mhz
            )
            for tp in test_points:
                rays = tracer.trace_ray_to_point(ap_adv, tp, rx_height=1.5)
                for ray in rays:
                    self._simple_rays.append({
                        'ap': ap,
                        'tp': tp,
                        'ray': ray,
                        'reflections': ray.reflections
                    })
        
        self.update()
        
    def _heatmap_to_rgba(self, heatmap: np.ndarray) -> tuple:
        """Convert heatmap to RGBA with smooth gradient and interpolation."""
        min_signal = -90.0
        max_signal = -30.0
        normalized = (heatmap - min_signal) / (max_signal - min_signal)
        normalized = np.clip(normalized, 0, 1)
        height, width = heatmap.shape
        rgba = np.zeros((height, width, 4), dtype=np.uint8)
        
        # Smooth gradient color scheme: Green (good) -> Yellow -> Red -> Blue (no signal)
        # Using smooth interpolation for more natural look
        
        # Green channel: high for high signal, drops off at edges
        # Creates smooth green-to-yellow-to-red transition
        green = np.where(normalized > 0.5, 
                        255 * (1 - (normalized - 0.5) * 2), 
                        255 * normalized * 2)
        green = np.clip(green, 0, 255).astype(np.uint8)
        
        # Red channel: high for high and low values, low in middle
        red = np.where(normalized > 0.5,
                      255,
                      255 * normalized * 2)
        red = np.clip(red, 0, 255).astype(np.uint8)
        
        # Blue channel: inverse of signal (high for low signal)
        blue = (255 * (1 - normalized ** 0.7)).astype(np.uint8)
        
        rgba[:, :, 0] = red
        rgba[:, :, 1] = green
        rgba[:, :, 2] = blue
        
        # Smooth alpha with softer edges
        # Use smoothstep for softer falloff
        alpha = normalized ** 0.8 * 200
        # Apply smooth edge transition
        edge_mask = np.clip((normalized - 0.03) / 0.1, 0, 1)
        alpha = alpha * edge_mask
        rgba[:, :, 3] = np.clip(alpha, 0, 200).astype(np.uint8)
        
        # Apply Gaussian blur for smoother appearance
        try:
            from scipy.ndimage import gaussian_filter
            # Apply slight blur to alpha for softer edges
            rgba[:, :, 3] = gaussian_filter(rgba[:, :, 3].astype(float), sigma=1.5).astype(np.uint8)
        except ImportError:
            pass  # Fallback if scipy not available
        
        return rgba, rgba[:, :, 3]
    
    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)
        painter.translate(self.canvas_offset.x(), self.canvas_offset.y())
        painter.scale(self.zoom_factor, self.zoom_factor)
        
        if self.dark_background:
            painter.fillRect(self.rect(), QColor(45, 45, 45))
        else:
            painter.fillRect(self.rect(), Qt.white)
        
        if self.floor_plan is not None:
            painter.drawPixmap(0, 0, self.floor_plan)
        
        if self.show_grid:
            self._draw_grid(painter)
        
        if self.show_heatmap and self.heatmap_image is not None:
            target_width = self.floor_plan.width() if self.floor_plan else self.width()
            target_height = self.floor_plan.height() if self.floor_plan else self.height()
            # Use smooth transformation for interpolated scaling
            heatmap_scaled = self.heatmap_image.scaled(
                target_width,
                target_height, 
                Qt.KeepAspectRatio, 
                Qt.SmoothTransformation
            )
            # Enable smooth pixmap transform for better quality
            painter.setRenderHint(QPainter.SmoothPixmapTransform)
            painter.drawPixmap(0, 0, heatmap_scaled)
        
        self._draw_rooms(painter)
        self._draw_walls(painter)
        
        if self.mode == self.MODE_POLYGON and len(self.polygon_points) > 0:
            self._draw_polygon_preview(painter)
        
        if self.wall_preview is not None and self.wall_start is not None:
            pen = QPen(QColor(150, 150, 150, 180))
            pen.setWidth(3)
            pen.setStyle(Qt.DashLine)
            painter.setPen(pen)
            painter.drawLine(self.wall_start, self.wall_preview)
            
            length_text = self._get_wall_length_text(self.wall_start.x(), self.wall_start.y(), self.wall_preview.x(), self.wall_preview.y())
            mid_x = (self.wall_start.x() + self.wall_preview.x()) / 2
            mid_y = (self.wall_start.y() + self.wall_preview.y()) / 2
            
            font = QFont()
            font.setPointSize(10)
            painter.setFont(font)
            text_rect = painter.fontMetrics().boundingRect(length_text)
            bg_rect = QRect(int(mid_x) - text_rect.width()//2 - 4, int(mid_y) - text_rect.height() - 4, text_rect.width() + 8, text_rect.height() + 8)
            painter.fillRect(bg_rect, QColor(255, 255, 200, 220))
            painter.setPen(QColor(0, 0, 0))
            painter.drawText(int(mid_x) - text_rect.width()//2, int(mid_y) - 8, length_text)
        
        if self.room_preview is not None and self.room_start is not None:
            pen = QPen(QColor(150, 150, 150, 180))
            pen.setWidth(3)
            pen.setStyle(Qt.DashLine)
            painter.setPen(pen)
            
            x = min(self.room_start.x(), self.room_preview.x())
            y = min(self.room_start.y(), self.room_preview.y())
            w = abs(self.room_preview.x() - self.room_start.x())
            h = abs(self.room_preview.y() - self.room_start.y())
            painter.drawRect(int(x), int(y), int(w), int(h))
            
            dim_text = self._format_distance(np.sqrt(w*w + h*h))
            mid_x = (self.room_start.x() + self.room_preview.x()) / 2
            mid_y = (self.room_start.y() + self.room_preview.y()) / 2
            
            font = QFont()
            font.setPointSize(10)
            painter.setFont(font)
            text_rect = painter.fontMetrics().boundingRect(dim_text)
            bg_rect = QRect(int(mid_x) - text_rect.width()//2 - 4, int(mid_y) - text_rect.height() - 4, text_rect.width() + 8, text_rect.height() + 8)
            painter.fillRect(bg_rect, QColor(255, 255, 200, 220))
            painter.setPen(QColor(0, 0, 0))
            painter.drawText(int(mid_x) - text_rect.width()//2, int(mid_y) - 8, dim_text)
        
        if self.mode == self.MODE_RULER and self.ruler_start is not None and self.ruler_end is not None:
            pen = QPen(QColor(255, 0, 0, 200))
            pen.setWidth(2)
            pen.setStyle(Qt.DashLine)
            painter.setPen(pen)
            painter.drawLine(self.ruler_start, self.ruler_end)
            
            length_pixels = np.sqrt((self.ruler_end.x() - self.ruler_start.x())**2 + (self.ruler_end.y() - self.ruler_start.y())**2)
            length_text = self._format_distance(length_pixels)
            
            mid_x = (self.ruler_start.x() + self.ruler_end.x()) / 2
            mid_y = (self.ruler_start.y() + self.ruler_end.y()) / 2
            
            font = QFont()
            font.setPointSize(12)
            font.setBold(True)
            painter.setFont(font)
            text_rect = painter.fontMetrics().boundingRect(length_text)
            bg_rect = QRect(int(mid_x) - text_rect.width()//2 - 6, int(mid_y) - text_rect.height()//2 - 4, text_rect.width() + 12, text_rect.height() + 8)
            painter.fillRect(bg_rect, QColor(255, 255, 255, 240))
            painter.setPen(QColor(200, 0, 0))
            painter.drawText(int(mid_x) - text_rect.width()//2, int(mid_y) + text_rect.height()//2, length_text)
        
        if self.mode == self.MODE_RULER and self.ruler_start is not None and self.ruler_preview is not None:
            pen = QPen(QColor(255, 100, 100, 150))
            pen.setWidth(2)
            pen.setStyle(Qt.DashLine)
            painter.setPen(pen)
            painter.drawLine(self.ruler_start, self.ruler_preview)
            
            length_pixels = np.sqrt((self.ruler_preview.x() - self.ruler_start.x())**2 + (self.ruler_preview.y() - self.ruler_start.y())**2)
            length_text = self._format_distance(length_pixels)
            
            mid_x = (self.ruler_start.x() + self.ruler_preview.x()) / 2
            mid_y = (self.ruler_start.y() + self.ruler_preview.y()) / 2
            
            font = QFont()
            font.setPointSize(10)
            painter.setFont(font)
            text_rect = painter.fontMetrics().boundingRect(length_text)
            bg_rect = QRect(int(mid_x) - text_rect.width()//2 - 4, int(mid_y) - text_rect.height() - 4, text_rect.width() + 8, text_rect.height() + 8)
            painter.fillRect(bg_rect, QColor(255, 255, 200, 200))
            painter.setPen(QColor(0, 0, 0))
            painter.drawText(int(mid_x) - text_rect.width()//2, int(mid_y) - 8, length_text)
        
        self._draw_access_points(painter)
        
        # Draw ray paths if visualization is enabled
        if hasattr(self, '_show_rays') and self._show_rays and hasattr(self, '_simple_rays'):
            self._draw_rays(painter)
        
        painter.resetTransform()
        self._draw_zoom_indicator(painter)
        
    def _draw_zoom_indicator(self, painter: QPainter):
        # Dynamic zoom indicator that adapts to window size and zoom level
        zoom_text = f"Масштаб: {self.zoom_factor * 100:.0f}%"
        font = QFont()
        # Scale font size based on zoom level for better readability
        base_size = max(8, min(14, int(10 * self.zoom_factor)))
        font.setPointSize(base_size)
        font.setBold(True)
        painter.setFont(font)
        
        metrics = painter.fontMetrics()
        text_rect = metrics.boundingRect(zoom_text)
        
        # Calculate padding based on window size
        padding = max(10, int(min(self.width(), self.height()) * 0.02))
        
        # Position in bottom-right corner with dynamic offset
        x_pos = self.width() - text_rect.width() - padding - 10
        y_pos = self.height() - padding - 10
        
        # Ensure within bounds
        x_pos = max(padding, min(x_pos, self.width() - text_rect.width() - 5))
        y_pos = max(text_rect.height() + padding, min(y_pos, self.height() - 5))
        
        # Dynamic background color based on zoom level
        if self.zoom_factor >= 1.0:
            bg_color = QColor(100, 200, 100, 220)  # Green when zoomed in
        elif self.zoom_factor >= 0.5:
            bg_color = QColor(200, 200, 100, 220)  # Yellow at normal zoom
        else:
            bg_color = QColor(255, 150, 100, 220)  # Orange when zoomed out
        
        # Draw background with rounded corners effect
        bg_rect = QRect(x_pos - 8, y_pos - text_rect.height() - 4, text_rect.width() + 16, text_rect.height() + 10)
        painter.fillRect(bg_rect, bg_color)
        
        # Draw border
        pen = QPen(QColor(80, 80, 80, 180))
        pen.setWidth(1)
        painter.setPen(pen)
        painter.drawRect(bg_rect)
        
        # Draw text
        painter.setPen(QColor(0, 0, 0))
        painter.drawText(x_pos, y_pos, zoom_text)
        
        # Draw coordinates indicator in top-left when in select mode
        if self.mode == self.MODE_SELECT and hasattr(self, '_last_cursor_pos'):
            coord_text = f"X: {int(self._last_cursor_pos.x())}  Y: {int(self._last_cursor_pos.y())}"
            font_coord = QFont()
            font_coord.setPointSize(max(7, min(10, int(8 * self.zoom_factor))))
            painter.setFont(font_coord)
            coord_metrics = painter.fontMetrics()
            coord_rect = coord_metrics.boundingRect(coord_text)
            
            coord_padding = 8
            coord_bg_rect = QRect(coord_padding, coord_padding, coord_rect.width() + 12, coord_rect.height() + 8)
            painter.fillRect(coord_bg_rect, QColor(0, 0, 0, 150))
            painter.setPen(QColor(255, 255, 255))
            painter.drawText(coord_padding + 6, coord_padding + coord_rect.height() + 2, coord_text)
        
        # Draw signal meter value if in signal meter mode
        if self.signal_meter_mode and self.signal_meter_dbm is not None:
            signal_text = f"Сигнал: {self.signal_meter_dbm:.1f} dBm"
            
            # Determine color based on signal strength
            if self.signal_meter_dbm >= -50:
                signal_color = QColor(0, 180, 0)  # Green - excellent
            elif self.signal_meter_dbm >= -60:
                signal_color = QColor(100, 200, 0)  # Light green - good
            elif self.signal_meter_dbm >= -70:
                signal_color = QColor(200, 200, 0)  # Yellow - fair
            elif self.signal_meter_dbm >= -80:
                signal_color = QColor(255, 100, 0)  # Orange - weak
            else:
                signal_color = QColor(255, 0, 0)  # Red - very weak
            
            font_sm = QFont()
            font_sm.setPointSize(12)
            font_sm.setBold(True)
            painter.setFont(font_sm)
            
            sm_metrics = painter.fontMetrics()
            sm_rect = sm_metrics.boundingRect(signal_text)
            
            # Position in top-left corner
            sm_bg_rect = QRect(10, 10, sm_rect.width() + 20, sm_rect.height() + 10)
            painter.fillRect(sm_bg_rect, QColor(0, 0, 0, 180))
            painter.setPen(signal_color)
            painter.drawText(20, 20 + sm_rect.height(), signal_text)
        
    def _draw_grid(self, painter: QPainter):
        """Draw hierarchical grid: 0.5m cells, 1m cells (2x2), 2m cells (4x4)."""
        width = self.width()
        height = self.height()
        
        if self.dark_background:
            # Colors for dark background
            tiny_color = QColor(60, 60, 60, 40)      # 0.5m cells - very faint
            small_color = QColor(70, 70, 70, 80)     # 1m cells - faint
            large_color = QColor(90, 90, 90, 120)    # 2m cells - more visible
            meter_color = QColor(120, 120, 120, 150) # meter markers
        else:
            # Colors for light background
            tiny_color = QColor(240, 240, 240, 60)
            small_color = QColor(230, 230, 230, 100)
            large_color = QColor(200, 200, 200, 150)
            meter_color = QColor(160, 160, 160, 180)
        
        # Draw 0.5m cells (tiny grid)
        pen_tiny = QPen(tiny_color)
        pen_tiny.setWidth(1)
        painter.setPen(pen_tiny)
        
        for x in range(0, width + 1, self.cell_05m):
            painter.drawLine(x, 0, x, height)
        for y in range(0, height + 1, self.cell_05m):
            painter.drawLine(0, y, width, y)
        
        # Draw 1m cells (small grid - every 2 tiny cells)
        pen_small = QPen(small_color)
        pen_small.setWidth(1)
        painter.setPen(pen_small)
        
        for x in range(0, width + 1, self.cell_1m):
            painter.drawLine(x, 0, x, height)
        for y in range(0, height + 1, self.cell_1m):
            painter.drawLine(0, y, width, y)
        
        # Draw 2m cells (large grid - every 2 small cells or 4 tiny cells)
        pen_large = QPen(large_color)
        pen_large.setWidth(2)
        painter.setPen(pen_large)
        
        for x in range(0, width + 1, self.cell_2m):
            painter.drawLine(x, 0, x, height)
        for y in range(0, height + 1, self.cell_2m):
            painter.drawLine(0, y, width, y)
        
        # Draw meter labels on 1m cells
        pen_meter = QPen(meter_color)
        pen_meter.setWidth(2)
        painter.setPen(pen_meter)
        
        font = QFont()
        font.setPointSize(9)
        painter.setFont(font)
        
        # Vertical meter labels
        meter_label = 0
        x = 0
        while x <= width:
            if meter_label % 2 == 0:  # Label every 1m (not every 0.5m)
                meter_text = f"{meter_label // 2}м"
                text_rect = painter.fontMetrics().boundingRect(meter_text)
                # Draw vertical meter line
                painter.drawLine(x, 0, x, height)
                # Draw label at top
                painter.drawText(x + 3, 12, meter_text)
            x += self.cell_1m
            meter_label += 1
        
        # Horizontal meter labels
        meter_label = 0
        y = 0
        while y <= height:
            if meter_label % 2 == 0:
                meter_text = f"{meter_label // 2}м"
                text_rect = painter.fontMetrics().boundingRect(meter_text)
                # Draw horizontal meter line
                painter.drawLine(0, y, width, y)
                # Draw label at left
                painter.drawText(3, y + text_rect.height(), meter_text)
            y += self.cell_1m
            meter_label += 1
    
    def _draw_rooms(self, painter: QPainter):
        for room in self.rooms:
            is_selected = (room == self.selected_room)
            color = self._get_wall_color(room.material)
            fill_color = QColor(color.red(), color.green(), color.blue(), 25)
            painter.fillRect(int(room.x1), int(room.y1), int(room.x2 - room.x1), int(room.y2 - room.y1), fill_color)
            
            pen = QPen(color)
            pen.setWidth(4 if not is_selected else 6)
            if is_selected:
                pen.setColor(pen.color().darker(120))
            painter.setPen(pen)
            painter.drawRect(int(room.x1), int(room.y1), int(room.x2 - room.x1), int(room.y2 - room.y1))
            
            dim_text = self._get_room_dimensions_text(room)
            mid_x = (room.x1 + room.x2) / 2
            mid_y = (room.y1 + room.y2) / 2
            
            font = QFont()
            font.setPointSize(10)
            painter.setFont(font)
            text_rect = painter.fontMetrics().boundingRect(dim_text)
            bg_rect = QRect(int(mid_x) - text_rect.width()//2 - 4, int(mid_y) - text_rect.height() - 4, text_rect.width() + 8, text_rect.height() + 8)
            painter.fillRect(bg_rect, QColor(255, 255, 200, 220))
            painter.setPen(QColor(0, 0, 0))
            painter.drawText(int(mid_x) - text_rect.width()//2, int(mid_y) - 8, dim_text)
            
            if is_selected:
                painter.setPen(QPen(QColor(0, 120, 215), 2))
                painter.setBrush(QBrush(QColor(255, 255, 255)))
                r = self.handle_radius
                painter.drawEllipse(QPoint(int(room.x1), int(room.y1)), r, r)
                painter.drawEllipse(QPoint(int(room.x2), int(room.y1)), r, r)
                painter.drawEllipse(QPoint(int(room.x1), int(room.y2)), r, r)
                painter.drawEllipse(QPoint(int(room.x2), int(room.y2)), r, r)
        
    def _draw_polygon_preview(self, painter: QPainter):
        if len(self.polygon_points) < 2:
            return
        
        pen = QPen(QColor(150, 150, 150, 180))
        pen.setWidth(3)
        pen.setStyle(Qt.DashLine)
        painter.setPen(pen)
        
        for i in range(len(self.polygon_points) - 1):
            painter.drawLine(self.polygon_points[i], self.polygon_points[i + 1])
        
        if self.wall_preview is not None:
            painter.drawLine(self.polygon_points[-1], self.wall_preview)
        
        painter.setPen(QPen(QColor(0, 120, 215), 2))
        painter.setBrush(QBrush(QColor(255, 255, 255)))
        for point in self.polygon_points:
            painter.drawEllipse(point, 5, 5)
        
        if len(self.polygon_points) >= 3:
            close_text = "Enter - завершить"
            font = QFont()
            font.setPointSize(10)
            painter.setFont(font)
            painter.setPen(QColor(0, 150, 0))
            painter.drawText(self.polygon_points[0].x() + 10, self.polygon_points[0].y() - 10, close_text)
        
    def _draw_walls(self, painter: QPainter):
        for wall in self.walls:
            is_selected = (wall == self.selected_wall)
            color = self._get_wall_color(wall.material)
            pen = QPen(color)
            pen.setWidth(4)
            if is_selected:
                pen.setWidth(6)
                pen.setColor(pen.color().darker(120))
            painter.setPen(pen)
            painter.drawLine(int(wall.x1), int(wall.y1), int(wall.x2), int(wall.y2))
            
            if is_selected:
                self._draw_wall_handles(painter, wall)
    
    def _draw_wall_handles(self, painter: QPainter, wall: Wall):
        handle_radius = self.handle_radius
        painter.setPen(QPen(QColor(0, 120, 215), 2))
        painter.setBrush(QBrush(QColor(255, 255, 255)))
        painter.drawEllipse(QPoint(int(wall.x1), int(wall.y1)), handle_radius, handle_radius)
        painter.drawEllipse(QPoint(int(wall.x2), int(wall.y2)), handle_radius, handle_radius)
        
        length_text = self._get_wall_length_text(wall.x1, wall.y1, wall.x2, wall.y2)
        mid_x = (wall.x1 + wall.x2) / 2
        mid_y = (wall.y1 + wall.y2) / 2
        
        font = QFont()
        font.setPointSize(10)
        painter.setFont(font)
        text_rect = painter.fontMetrics().boundingRect(length_text)
        bg_rect = QRect(int(mid_x) - text_rect.width()//2 - 4, int(mid_y) - text_rect.height() - 4, text_rect.width() + 8, text_rect.height() + 8)
        painter.fillRect(bg_rect, QColor(255, 255, 200, 220))
        painter.setPen(QColor(0, 0, 0))
        painter.drawText(int(mid_x) - text_rect.width()//2, int(mid_y) - 8, length_text)
        
        material_text = wall.material
        text_rect2 = painter.fontMetrics().boundingRect(material_text)
        bg_rect2 = QRect(int(mid_x) - text_rect2.width()//2 - 4, int(mid_y) + 4, text_rect2.width() + 8, text_rect2.height() + 4)
        painter.fillRect(bg_rect2, QColor(200, 220, 255, 200))
        painter.setPen(QColor(0, 0, 150))
        painter.drawText(int(mid_x) - text_rect2.width()//2, int(mid_y) + text_rect2.height() + 2, material_text)
    
    def _draw_access_points(self, painter: QPainter):
        for i, ap in enumerate(self.access_points):
            pen = QPen(QColor(0, 120, 215))
            pen.setWidth(2)
            painter.setPen(pen)
            brush = QBrush(QColor(0, 120, 215, 200))
            painter.setBrush(brush)
            center = QPoint(int(ap.x), int(ap.y))
            painter.drawEllipse(center, self.ap_radius, self.ap_radius)
            painter.setPen(Qt.white)
            painter.drawText(center.x() - 4, center.y() + 4, str(i + 1))
    
    def _draw_rays(self, painter: QPainter):
        """Draw ray paths from access points to test points."""
        if not hasattr(self, '_simple_rays') or not self._simple_rays:
            return
        
        # Colors for different ray types
        direct_color = QColor(0, 200, 255, 150)    # Cyan - direct ray
        floor_color = QColor(0, 255, 100, 120)    # Green - floor reflection  
        wall_color = QColor(255, 100, 0, 100)      # Orange - wall reflection
        
        for ray_data in self._simple_rays:
            ap = ray_data['ap']
            tp = ray_data['tp']
            reflections = ray_data['reflections']
            
            # Convert test point from meters to pixels
            tp_x_px = tp[0] * self.pixels_per_meter
            tp_y_px = tp[1] * self.pixels_per_meter
            
            # Select color based on reflection type
            if reflections == 0:
                color = direct_color
            elif reflections == 1 and hasattr(ray_data['ray'], 'origin') and ray_data['ray'].origin[2] < 0:
                color = floor_color
            else:
                color = wall_color
            
            # Draw ray line
            pen = QPen(color)
            pen.setWidth(1)
            if reflections > 0:
                pen.setStyle(Qt.DashLine)
            painter.setPen(pen)
            painter.drawLine(int(ap.x), int(ap.y), int(tp_x_px), int(tp_y_px))
            
            # Draw test point
            painter.setPen(QPen(color.darker(150)))
            painter.setBrush(QBrush(color.darker(150)))
            painter.drawEllipse(QPoint(int(tp_x_px), int(tp_y_px)), 3, 3)
    
    def _get_wall_color(self, material: str) -> QColor:
        colors = {
            "Гипсокартон": QColor(200, 200, 200),
            "Кирпич": QColor(180, 80, 80),
            "Бетон": QColor(120, 120, 120),
            "Стекло": QColor(150, 200, 220, 150),
            "Дерево": QColor(160, 100, 50),
            "Пластик": QColor(200, 200, 180),
            "Металл": QColor(100, 100, 110),
            # Doors
            "Дверь межкомнатная": QColor(160, 100, 50),
            "Дверь тяжёлая": QColor(100, 70, 50),
            "Дверь металлическая": QColor(80, 80, 90),
            # Windows
            "Окно тонкое": QColor(180, 220, 240, 180),
            "Окно стеклопакет": QColor(160, 200, 220, 180),
        }
        return colors.get(material, QColor(150, 150, 150))
    
    def event(self, event):
        if event.type() == QEvent.MouseButtonPress and event.button() == Qt.MiddleButton:
            self.panning = True
            self.pan_offset = event.pos()
            self.setCursor(Qt.ClosedHandCursor)
            return True
        elif event.type() == QEvent.MouseButtonRelease and event.button() == Qt.MiddleButton:
            self.panning = False
            self.setCursor(Qt.ArrowCursor)
            return True
        elif event.type() == QEvent.MouseMove and self.panning:
            delta = event.pos() - self.pan_offset
            self.canvas_offset += delta
            self.pan_offset = event.pos()
            self.update()
            return True
        return super().event(event)
    
    def mousePressEvent(self, event):
        if event.type() == QEvent.MouseButtonDblClick:
            pos_x, pos_y = self._get_visual_coords(event.pos().x(), event.pos().y())
            pos = QPoint(int(pos_x), int(pos_y))
            if self.mode == self.MODE_EDIT_WALL:
                for wall in self.walls:
                    if self._is_near_wall(pos, wall):
                        self.selected_wall = wall
                        self._cycle_wall_material(wall)
                        self.update()
                        return
            elif self.mode == self.MODE_EDIT_ROOM:
                for room in self.rooms:
                    if self._is_near_room(pos, room):
                        self.selected_room = room
                        self._cycle_room_material(room)
                        self.update()
                        return
            return
        
        if event.button() == Qt.RightButton:
            return
        
        if event.button() == Qt.MiddleButton:
            return
        
        pos_x, pos_y = self._get_visual_coords(event.pos().x(), event.pos().y())
        pos = QPoint(int(pos_x), int(pos_y))
        
        if self.snap_to_grid and self.mode in [self.MODE_WALL, self.MODE_EDIT_WALL, self.MODE_ROOM, self.MODE_EDIT_ROOM, self.MODE_POLYGON]:
            pos = self._snap_to_grid_point(pos)
        
        if event.button() == Qt.LeftButton:
            if self.mode == self.MODE_WALL:
                self.wall_start = pos
            elif self.mode == self.MODE_ROOM:
                self.room_start = pos
            elif self.mode == self.MODE_POLYGON:
                if event.modifiers() == Qt.ControlModifier and len(self.polygon_points) >= 3:
                    self._finish_polygon()
                else:
                    self.polygon_points.append(pos)
            elif self.mode == self.MODE_AP:
                self._create_snapshot()  # Создаём снимок перед добавлением
                ap = AccessPoint(pos.x(), pos.y())
                ap.frequency_band = getattr(self, 'current_frequency_band', '2.4GHz')
                self.access_points.append(ap)
                self.aps_changed.emit(self.access_points)
                self.project_modified.emit()
                self.update()
            elif self.mode == self.MODE_DELETE:
                # Создаём снимок перед удалением
                self._create_snapshot()
                for i, ap in enumerate(self.access_points):
                    if self._is_near_ap(pos, ap):
                        self.access_points.pop(i)
                        self.aps_changed.emit(self.access_points)
                        self.update()
                        return
                for i, wall in enumerate(self.walls):
                    if self._is_near_wall(pos, wall):
                        self.walls.pop(i)
                        self.walls_changed.emit(self.walls)
                        self.project_modified.emit()
                        self.update()
                        return
                for i, room in enumerate(self.rooms):
                    if self._is_inside_room(pos, room):
                        self.rooms.pop(i)
                        self.walls_changed.emit(self.walls)
                        self.project_modified.emit()
                        self.update()
                        return
            elif self.mode == self.MODE_SELECT:
                for ap in self.access_points:
                    if self._is_near_ap(pos, ap):
                        self._create_snapshot()  # Создаём снимок перед перетаскиванием
                        self.dragging_ap = ap
                        self.drag_offset = QPoint(int(ap.x) - pos.x(), int(ap.y) - pos.y())
                        return
                for room in self.rooms:
                    if self._is_inside_room(pos, room):
                        self._create_snapshot()  # Создаём снимок перед перетаскиванием
                        self.dragging_room = room
                        center_x = (room.x1 + room.x2) / 2
                        center_y = (room.y1 + room.y2) / 2
                        self.room_drag_offset = QPoint(int(center_x) - pos.x(), int(center_y) - pos.y())
                        return
                for wall in self.walls:
                    if self._is_near_wall(pos, wall):
                        self._create_snapshot()  # Создаём снимок перед перетаскиванием
                        self.dragging_wall = wall
                        self.drag_offset = QPoint(int((wall.x1 + wall.x2)/2) - pos.x(), int((wall.y1 + wall.y2)/2) - pos.y())
                        return
            elif self.mode == self.MODE_EDIT_WALL:
                if self.selected_wall:
                    handle = self._get_wall_handle_at(pos, self.selected_wall)
                    if handle:
                        self._create_snapshot()  # Создаём снимок перед изменением
                        self.resizing_wall = self.selected_wall
                        self.resize_handle = handle
                        return
                for wall in self.walls:
                    if self._is_near_wall(pos, wall):
                        self._create_snapshot()  # Создаём снимок перед перетаскиванием
                        self.selected_wall = wall
                        self.dragging_wall = wall
                        center_x = (wall.x1 + wall.x2) / 2
                        center_y = (wall.y1 + wall.y2) / 2
                        self.drag_offset = QPoint(int(center_x) - pos.x(), int(center_y) - pos.y())
                        self.update()
                        return
                self.selected_wall = None
                self.update()
            elif self.mode == self.MODE_EDIT_ROOM:
                if self.selected_room:
                    handle = self._get_room_handle_at(pos, self.selected_room)
                    if handle:
                        self._create_snapshot()  # Создаём снимок перед изменением
                        self.resizing_room = self.selected_room
                        self.resize_handle = handle
                        return
                for room in self.rooms:
                    if self._is_inside_room(pos, room):
                        self._create_snapshot()  # Создаём снимок перед перетаскиванием
                        self.selected_room = room
                        self.dragging_room = room
                        center_x = (room.x1 + room.x2) / 2
                        center_y = (room.y1 + room.y2) / 2
                        self.room_drag_offset = QPoint(int(center_x) - pos.x(), int(center_y) - pos.y())
                        self.update()
                        return
                self.selected_room = None
                self.update()
            elif self.mode == self.MODE_RULER:
                self.ruler_start = pos
                self.ruler_end = pos
                self.ruler_preview = pos
            elif self.mode == self.MODE_MEASURE:
                # Call measure callback if set
                if self.measure_callback:
                    self.measure_callback(pos.x(), pos.y())
    
    def mouseReleaseEvent(self, event):
        """Handle mouse button release."""
        if event.button() == Qt.LeftButton:
            pos_x, pos_y = self._get_visual_coords(event.pos().x(), event.pos().y())
            pos = QPoint(int(pos_x), int(pos_y))
            
            if self.snap_to_grid and self.mode in [self.MODE_WALL, self.MODE_ROOM, self.MODE_POLYGON]:
                pos = self._snap_to_grid_point(pos)
            
            # Create wall on release
            if self.mode == self.MODE_WALL and self.wall_start is not None:
                dx = pos.x() - self.wall_start.x()
                dy = pos.y() - self.wall_start.y()
                if dx * dx + dy * dy > 25:  # At least 5 pixels movement
                    self._create_snapshot()
                    wall = Wall(self.wall_start.x(), self.wall_start.y(), pos.x(), pos.y(), self.selected_material)
                    self.walls.append(wall)
                    self.walls_changed.emit(self.walls)
                    self.project_modified.emit()
                self.wall_start = None
                self.wall_preview = None
                self.update()
            
            # Create room on release
            elif self.mode == self.MODE_ROOM and self.room_start is not None:
                dx = pos.x() - self.room_start.x()
                dy = pos.y() - self.room_start.y()
                if dx * dx + dy * dy > 25:
                    self._create_snapshot()
                    room = Room(self.room_start.x(), self.room_start.y(), pos.x(), pos.y(), self.selected_material)
                    self.rooms.append(room)
                    new_walls = room.to_walls()
                    self.walls.extend(new_walls)
                    self.walls_changed.emit(self.walls)
                    self.project_modified.emit()
                self.room_start = None
                self.room_preview = None
                self.update()
        
        super().mouseReleaseEvent(event)
    
    def _cycle_wall_material(self, wall: Wall):
        current_index = WALL_MATERIALS.index(wall.material) if wall.material in WALL_MATERIALS else 0
        next_index = (current_index + 1) % len(WALL_MATERIALS)
        wall.material = WALL_MATERIALS[next_index]
        self.project_modified.emit()
        self.walls_changed.emit(self.walls)
    
    def _cycle_room_material(self, room: Room):
        current_index = WALL_MATERIALS.index(room.material) if room.material in WALL_MATERIALS else 0
        next_index = (current_index + 1) % len(WALL_MATERIALS)
        room.material = WALL_MATERIALS[next_index]
        self.project_modified.emit()
        self.walls_changed.emit(self.walls)
    
    def _finish_polygon(self):
        if len(self.polygon_points) < 3:
            return
        for i in range(len(self.polygon_points) - 1):
            wall = Wall(self.polygon_points[i].x(), self.polygon_points[i].y(), self.polygon_points[i + 1].x(), self.polygon_points[i + 1].y(), self.selected_material)
            self.walls.append(wall)
        wall = Wall(self.polygon_points[-1].x(), self.polygon_points[-1].y(), self.polygon_points[0].x(), self.polygon_points[0].y(), self.selected_material)
        self.walls.append(wall)
        self.polygon_points = []
        self.wall_start = None
        self.wall_preview = None
        self.walls_changed.emit(self.walls)
        self.project_modified.emit()
        self.update()
    
    def _get_wall_handle_at(self, point: QPoint, wall: Wall) -> str:
        """Get which handle is near the point. Uses model method."""
        return wall.get_handle_at(point.x(), point.y(), self.handle_radius + 5)
    
    def _get_room_handle_at(self, point: QPoint, room: Room) -> str:
        """Get which corner handle is near the point. Uses model method."""
        return room.get_handle_at(point.x(), point.y(), self.handle_radius + 5)
    
    def mouseMoveEvent(self, event):
        # Track last mouse position for accurate release
        self._last_mouse_pos = event.pos()
        
        pos_x, pos_y = self._get_visual_coords(event.pos().x(), event.pos().y())
        pos = QPoint(int(pos_x), int(pos_y))
        
        if self.snap_to_grid and self.mode in [self.MODE_WALL, self.MODE_ROOM, self.MODE_POLYGON]:
            pos = self._snap_to_grid_point(pos)
        
        if self.mode == self.MODE_WALL and self.wall_start is not None:
            self.wall_preview = pos
            self.update()
        elif self.mode == self.MODE_ROOM and self.room_start is not None:
            self.room_preview = pos
            self.update()
        elif self.mode == self.MODE_POLYGON and len(self.polygon_points) > 0:
            self.wall_preview = pos
            self.update()
        elif self.mode == self.MODE_RULER and self.ruler_start is not None:
            self.ruler_preview = pos
            self.update()
        elif self.mode == self.MODE_EDIT_WALL:
            if self.dragging_wall is not None and self.drag_offset is not None:
                new_center_x = pos.x() + self.drag_offset.x()
                new_center_y = pos.y() + self.drag_offset.y()
                wall = self.dragging_wall
                wall_width = wall.x2 - wall.x1
                wall_height = wall.y2 - wall.y1
                wall.x1 = new_center_x - wall_width / 2
                wall.y1 = new_center_y - wall_height / 2
                wall.x2 = new_center_x + wall_width / 2
                wall.y2 = new_center_y + wall_height / 2
                self.update()
            elif self.resizing_wall is not None and self.resize_handle is not None:
                wall = self.resizing_wall
                if self.resize_handle == 'start':
                    wall.x1 = pos.x()
                    wall.y1 = pos.y()
                else:
                    wall.x2 = pos.x()
                    wall.y2 = pos.y()
                self.update()
            elif self.selected_wall:
                handle = self._get_wall_handle_at(pos, self.selected_wall)
                if handle:
                    self.setCursor(Qt.SizeAllCursor)
                elif self._is_near_wall(pos, self.selected_wall):
                    self.setCursor(Qt.OpenHandCursor)
                else:
                    self.setCursor(Qt.ArrowCursor)
            else:
                self.setCursor(Qt.ArrowCursor)
        elif self.mode == self.MODE_EDIT_ROOM:
            if self.dragging_room is not None and self.room_drag_offset is not None:
                new_center_x = pos.x() + self.room_drag_offset.x()
                new_center_y = pos.y() + self.room_drag_offset.y()
                room = self.dragging_room
                room_width = room.x2 - room.x1
                room_height = room.y2 - room.y1
                room.x1 = new_center_x - room_width / 2
                room.y1 = new_center_y - room_height / 2
                room.x2 = new_center_x + room_width / 2
                room.y2 = new_center_y + room_height / 2
                self.update()
            elif hasattr(self, 'resizing_room') and self.resize_handle is not None:
                room = self.resizing_room
                if self.resize_handle == 'tl':
                    room.x2 = max(pos.x() + (room.x2 - room.x1), room.x1 + 10)
                    room.y2 = max(pos.y() + (room.y2 - room.y1), room.y1 + 10)
                elif self.resize_handle == 'tr':
                    room.x1 = min(pos.x(), room.x2 - 10)
                    room.y2 = max(pos.y() + (room.y2 - room.y1), room.y1 + 10)
                elif self.resize_handle == 'bl':
                    room.x2 = max(pos.x() + (room.x2 - room.x1), room.x1 + 10)
                    room.y1 = min(pos.y(), room.y2 - 10)
                elif self.resize_handle == 'br':
                    room.x1 = min(pos.x(), room.x2 - 10)
                    room.y1 = min(pos.y(), room.y2 - 10)
                self.update()
            elif self.selected_room:
                handle = self._get_room_handle_at(pos, self.selected_room)
                if handle:
                    self.setCursor(Qt.SizeAllCursor)
                elif self._is_inside_room(pos, self.selected_room):
                    self.setCursor(Qt.OpenHandCursor)
                else:
                    self.setCursor(Qt.ArrowCursor)
            else:
                self.setCursor(Qt.ArrowCursor)
        elif self.dragging_ap is not None:
            new_x = pos.x() + self.drag_offset.x()
            new_y = pos.y() + self.drag_offset.y()
            if self.floor_plan:
                new_x = max(0, min(new_x, self.floor_plan.width()))
                new_y = max(0, min(new_y, self.floor_plan.height()))
            self.dragging_ap.x = new_x
            self.dragging_ap.y = new_y
            self.update()
        elif self.dragging_room is not None:
            new_center_x = pos.x() + self.room_drag_offset.x()
            new_center_y = pos.y() + self.room_drag_offset.y()
            room = self.dragging_room
            room_width = room.x2 - room.x1
            room_height = room.y2 - room.y1
            room.x1 = new_center_x - room_width / 2
            room.y1 = new_center_y - room_height / 2
            room.x2 = new_center_x + room_width / 2
            room.y2 = new_center_y + room_height / 2
            self.update()
        elif self.dragging_wall is not None:
            new_center_x = pos.x() + self.drag_offset.x()
            new_center_y = pos.y() + self.drag_offset.y()
            wall = self.dragging_wall
            wall_width = wall.x2 - wall.x1
            wall_height = wall.y2 - wall.y1
            wall.x1 = new_center_x - wall_width / 2
            wall.y1 = new_center_y - wall_height / 2
            wall.x2 = new_center_x + wall_width / 2
            wall.y2 = new_center_y + wall_height / 2
            self.update()
        
        # Signal meter mode - calculate signal at cursor position
        if self.signal_meter_mode:
            self.signal_meter_position = pos
            self.signal_meter_dbm = self._calculate_signal_at_position(pos.x(), pos.y())
            self.update()
    
    def wheelEvent(self, event):
        if event.angleDelta().y() > 0:
            self.zoom_in()
        else:
            self.zoom_out()
        event.accept()
    
    def keyPressEvent(self, event):
        # Ctrl+Z - Undo
        if event.modifiers() == Qt.ControlModifier and event.key() == Qt.Key_Z:
            self.undo()
            return
        # Ctrl+Y - Redo
        if event.modifiers() == Qt.ControlModifier and event.key() == Qt.Key_Y:
            self.redo()
            return
        
        if event.key() == Qt.Key_Delete or event.key() == Qt.Key_Backspace:
            if self.mode == self.MODE_EDIT_WALL and self.selected_wall is not None:
                if self.selected_wall in self.walls:
                    self.walls.remove(self.selected_wall)
                    self.selected_wall = None
                    self.walls_changed.emit(self.walls)
                    self.project_modified.emit()
                    self.update()
            elif self.mode == self.MODE_EDIT_ROOM and self.selected_room is not None:
                if self.selected_room in self.rooms:
                    self.rooms.remove(self.selected_room)
                    self.selected_room = None
                    self.walls = []
                    for room in self.rooms:
                        self.walls.extend(room.to_walls())
                    self.walls_changed.emit(self.walls)
                    self.project_modified.emit()
                    self.update()
        elif event.key() == Qt.Key_Escape:
            if self.mode == self.MODE_EDIT_WALL:
                self.selected_wall = None
                self.update()
            elif self.mode == self.MODE_EDIT_ROOM:
                self.selected_room = None
                self.update()
            elif self.mode == self.MODE_POLYGON:
                self.polygon_points = []
                self.wall_preview = None
                self.update()
        elif event.key() == Qt.Key_Return or event.key() == Qt.Key_Enter:
            if self.mode == self.MODE_POLYGON and len(self.polygon_points) >= 3:
                self._finish_polygon()
        else:
            super().keyPressEvent(event)
    
    def _is_near_ap(self, point: QPoint, ap: AccessPoint) -> bool:
        """Check if point is near access point. Uses model method."""
        return ap.is_near_point(point.x(), point.y(), self.ap_radius + 10)
    
    def _is_near_wall(self, point: QPoint, wall: Wall) -> bool:
        """Check if point is near wall. Uses model method."""
        return wall.is_near_point(point.x(), point.y(), 10)
    
    def _is_inside_room(self, point: QPoint, room: Room) -> bool:
        """Check if point is inside room. Uses model method."""
        return room.contains_point(point.x(), point.y())
    
    def _is_near_room(self, point: QPoint, room: Room) -> bool:
        """Check if point is near room boundary. Uses model method."""
        return room.is_near_point(point.x(), point.y(), 10)
    
    # ============== Access Point Settings ==============
    
    def set_ap_model(self, model):
        """Set the current access point model."""
        self.current_ap_model = model
        # Update existing APs if any
        for ap in self.access_points:
            if ap.model is None:
                ap.model = model
        self.update()
    
    def set_frequency_band(self, band: str):
        """Set the current frequency band for new APs."""
        if not band:
            return
        self.current_frequency_band = band
        # Update existing APs to use this band
        for ap in self.access_points:
            ap.frequency_band = band
        # Recalculate heatmap if visible
        if self.show_heatmap and self.access_points:
            self.calculate_coverage()
        self.update()
    
    def set_ap_channel(self, channel: int):
        """Set the current channel for new APs."""
        self.current_ap_channel = channel
        for ap in self.access_points:
            ap.channel = channel
        self.update()
    
    def set_ap_power(self, power: float):
        """Set the current power for new APs."""
        self.current_ap_power = power
        for ap in self.access_points:
            ap.power = power
        self.update()
    
    def set_signal_meter_mode(self, enabled: bool):
        """Enable or disable signal meter mode."""
        self.signal_meter_mode = enabled
        if enabled:
            self.setCursor(Qt.CrossCursor)
        else:
            self.setCursor(Qt.ArrowCursor)
            self.signal_meter_position = None
            self.signal_meter_dbm = None
        self.update()
    
    def _calculate_signal_at_position(self, x_px: float, y_px: float) -> float:
        """Calculate signal strength (in dBm) at a given position."""
        if not self.access_points:
            return -100.0
        
        # Convert pixels to meters
        x_m = x_px / self.pixels_per_meter
        y_m = y_px / self.pixels_per_meter
        
        # Find the strongest signal from all APs
        best_signal = -100.0
        
        for ap in self.access_points:
            # Get AP frequency
            freq_band = getattr(ap, 'frequency_band', '2.4GHz')
            freq_mhz = 5200 if freq_band == "5GHz" else 2400
            
            # Calculate distance
            ap_x_m = ap.x / self.pixels_per_meter
            ap_y_m = ap.y / self.pixels_per_meter
            distance = np.sqrt((x_m - ap_x_m)**2 + (y_m - ap_y_m)**2)
            
            if distance < 0.1:  # Very close to AP
                signal = ap.power
            else:
                # Calculate free space path loss
                signal = ap.power - self._calculate_path_loss(distance, freq_mhz)
                
                # Add wall attenuation
                for wall in self.walls:
                    if self._wall_blocks_path(ap_x_m, ap_y_m, x_m, y_m, wall):
                        signal -= wall.attenuation_db if hasattr(wall, 'attenuation_db') else 5.0
            
            if signal > best_signal:
                best_signal = signal
        
        return best_signal
    
    def _calculate_path_loss(self, distance_m: float, frequency_mhz: float) -> float:
        """Calculate free space path loss using standard FSPL formula."""
        if distance_m < 0.01:
            return 0
        # Standard FSPL formula: 20*log10(d_km) + 20*log10(f_MHz) + 32.44
        distance_km = distance_m / 1000.0
        return 20 * np.log10(distance_km) + 20 * np.log10(frequency_mhz) + 32.44
    
    def _wall_blocks_path(self, x1: float, y1: float, x2: float, y2: float, wall: Wall) -> bool:
        """Check if a wall blocks the path between two points."""
        # Simple check: does the line from (x1,y1) to (x2,y2) intersect the wall?
        wall_x1 = wall.x1 / self.pixels_per_meter
        wall_y1 = wall.y1 / self.pixels_per_meter
        wall_x2 = wall.x2 / self.pixels_per_meter
        wall_y2 = wall.y2 / self.pixels_per_meter
        
        # Check if lines intersect
        def ccw(A, B, C):
            return (C[1]-A[1]) * (B[0]-A[0]) > (B[1]-A[1]) * (C[0]-A[0])
        
        A = (x1, y1)
        B = (x2, y2)
        C = (wall_x1, wall_y1)
        D = (wall_x2, wall_y2)
        
        return ccw(A,C,D) != ccw(B,C,D) and ccw(A,B,C) != ccw(A,B,D)
    
    # ============== Undo/Redo System ==============
    
    def _create_snapshot(self):
        """Create a snapshot of current state for undo."""
        import copy
        snapshot = {
            'walls': copy.deepcopy([{'x1': w.x1, 'y1': w.y1, 'x2': w.x2, 'y2': w.y2, 'material': w.material} for w in self.walls]),
            'rooms': copy.deepcopy([{'x1': r.x1, 'y1': r.y1, 'x2': r.x2, 'y2': r.y2, 'material': r.material} for r in self.rooms]),
            'access_points': copy.deepcopy([{'x': ap.x, 'y': ap.y, 'power': ap.power, 'frequency_band': getattr(ap, 'frequency_band', '2.4GHz')} for ap in self.access_points])
        }
        
        # Remove any redo states
        if self._history_index < len(self._history) - 1:
            self._history = self._history[:self._history_index + 1]
        
        # Add new snapshot
        self._history.append(snapshot)
        
        # Limit history size
        if len(self._history) > self._max_history:
            self._history.pop(0)
        else:
            self._history_index += 1
    
    def _restore_snapshot(self, snapshot):
        """Restore state from a snapshot."""
        import copy
        
        self.walls = []
        for w_data in snapshot.get('walls', []):
            self.walls.append(Wall(w_data['x1'], w_data['y1'], w_data['x2'], w_data['y2'], w_data['material']))
        
        self.rooms = []
        for r_data in snapshot.get('rooms', []):
            self.rooms.append(Room(r_data['x1'], r_data['y1'], r_data['x2'], r_data['y2'], r_data['material']))
        
        self.access_points = []
        for ap_data in snapshot.get('access_points', []):
            ap = AccessPoint(ap_data['x'], ap_data['y'], ap_data['power'])
            ap.frequency_band = ap_data.get('frequency_band', '2.4GHz')
            self.access_points.append(ap)
        
        self.walls_changed.emit(self.walls)
        self.aps_changed.emit(self.access_points)
        self.update()
    
    def undo(self):
        """Undo last action."""
        if self._history_index > 0:
            self._is_undo_redo = True
            self._history_index -= 1
            self._restore_snapshot(self._history[self._history_index])
            self._is_undo_redo = False
            self.project_modified.emit()
    
    def redo(self):
        """Redo previously undone action."""
        if self._history_index < len(self._history) - 1:
            self._is_undo_redo = True
            self._history_index += 1
            self._restore_snapshot(self._history[self._history_index])
            self._is_undo_redo = False
            self.project_modified.emit()
    
    def can_undo(self):
        """Check if undo is available."""
        return self._history_index > 0
    
    def can_redo(self):
        """Check if redo is available."""
        return self._history_index < len(self._history) - 1
