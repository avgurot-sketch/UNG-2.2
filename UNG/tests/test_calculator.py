"""
Unit-тесты для модуля расчёта тепловой карты.

Запуск тестов: python -m pytest tests/test_calculator.py -v
"""
import unittest
import numpy as np
from core.calculator import (
    line_intersects_wall,
    count_wall_crossings,
    calculate_heatmap,
    heatmap_to_rgba
)
from core.models import Wall, AccessPoint


class TestLineIntersection(unittest.TestCase):
    """Тесты для функции проверки пересечения линий."""
    
    def setUp(self):
        """Создание тестовых объектов."""
        # Горизонтальная стена
        self.wall_horizontal = Wall(x1=100, y1=100, x2=200, y2=100, material="Гипсокартон")
        # Вертикальная стена
        self.wall_vertical = Wall(x1=150, y1=50, x2=150, y2=150, material="Кирпич")
        # Диагональная стена
        self.wall_diagonal = Wall(x1=100, y1=100, x2=200, y2=200, material="Бетон")
    
    def test_horizontal_line_intersects_horizontal_wall(self):
        """Тест: горизонтальная линия пересекает горизонтальную стену."""
        # Линия от (50, 50) до (250, 150) пересекает горизонтальную стену y=100
        result = line_intersects_wall(250, 150, 50, 50, self.wall_horizontal)
        self.assertTrue(result)
    
    def test_horizontal_line_no_intersection(self):
        """Тест: линия не пересекает стену."""
        # Линия выше стены
        result = line_intersects_wall(150, 50, 50, 50, self.wall_horizontal)
        self.assertFalse(result)
    
    def test_perpendicular_lines_intersect(self):
        """Тест: перпендикулярные линии пересекаются."""
        # Вертикальная линия пересекает горизонтальную стену
        result = line_intersects_wall(150, 200, 150, 0, self.wall_horizontal)
        self.assertTrue(result)
    
    def test_diagonal_intersection(self):
        """Тест: диагональная линия пересекает вертикальную стену."""
        # Диагональная линия пересекает вертикальную стену
        result = line_intersects_wall(200, 200, 100, 0, self.wall_vertical)
        self.assertTrue(result)
    
    def test_parallel_lines_no_intersection(self):
        """Тест: параллельные линии не пересекаются."""
        # Линия параллельна горизонтальной стене
        result = line_intersects_wall(150, 200, 50, 200, self.wall_horizontal)
        self.assertFalse(result)


class TestWallCrossings(unittest.TestCase):
    """Тесты для подсчёта пересечений со стенами."""
    
    def setUp(self):
        """Создание тестовых объектов."""
        self.walls = [
            Wall(x1=100, y1=100, x2=200, y2=100, material="Гипсокартон"),
            Wall(x1=200, y1=100, x2=200, y2=200, material="Кирпич"),
            Wall(x1=200, y1=200, x2=100, y2=200, material="Бетон"),
        ]
    
    def test_no_walls(self):
        """Тест: нет стен."""
        result = count_wall_crossings(50, 50, 0, 0, [])
        self.assertEqual(result, 0.0)
    
    def test_no_crossings(self):
        """Тест: линия не пересекает стены."""
        # Точка далеко от стен
        result = count_wall_crossings(50, 50, 0, 0, self.walls)
        self.assertEqual(result, 0.0)
    
    def test_one_crossing(self):
        """Тест: одно пересечение."""
        # Линия от (50, 50) до (150, 150) - диагональная линия, пересекает только вертикальную стену
        result = count_wall_crossings(150, 150, 50, 50, self.walls)
        self.assertEqual(result, 3.0)  # Гипсокартон = 3 дБ
    
    def test_multiple_crossings(self):
        """Тест: несколько пересечений."""
        # Линия от (50, 50) до (250, 250) по диагонали пересекает все три стены
        result = count_wall_crossings(250, 250, 50, 50, self.walls)
        # Гипсокартон (3) + Кирпич (10) + Бетон (15) = 28 дБ
        self.assertEqual(result, 28.0)


class TestHeatmapCalculation(unittest.TestCase):
    """Тесты для расчёта тепловой карты."""
    
    def test_empty_access_points(self):
        """Тест: нет точек доступа."""
        walls = [Wall(x1=100, y1=100, x2=200, y2=100, material="Гипсокартон")]
        heatmap, x_coords, y_coords = calculate_heatmap(
            [], walls, 100, 100
        )
        self.assertEqual(len(heatmap), 0)
        self.assertEqual(len(x_coords), 0)
    
    def test_single_access_point(self):
        """Тест: одна точка доступа."""
        aps = [AccessPoint(x=50, y=50, power=20)]
        heatmap, x_coords, y_coords = calculate_heatmap(
            aps, [], 100, 100, step=10
        )
        
        # Проверяем размеры
        self.assertEqual(heatmap.shape, (10, 10))
        self.assertEqual(len(x_coords), 10)
        self.assertEqual(len(y_coords), 10)
    
    def test_signal_strong_near_ap(self):
        """Тест: сильный сигнал рядом с точкой доступа."""
        aps = [AccessPoint(x=50, y=50, power=20)]
        heatmap, _, _ = calculate_heatmap(aps, [], 100, 100, step=10)
        
        # Сигнал должен быть сильнее в центре (где AP)
        center_value = heatmap[5, 5]  # Ближе к AP
        corner_value = heatmap[0, 0]  # Далеко от AP
        
        self.assertGreater(center_value, corner_value)
    
    def test_wall_attenuation(self):
        """Тест: затухание от стен."""
        walls = [Wall(x1=60, y1=40, x2=60, y2=60, material="Кирпич")]
        aps = [AccessPoint(x=50, y=50, power=20)]
        
        # Без стен
        heatmap_no_walls, _, _ = calculate_heatmap(aps, [], 100, 100, step=10)
        
        # Со стеной (AP слева от стены, точка справа)
        heatmap_with_walls, _, _ = calculate_heatmap(aps, walls, 100, 100, step=10)
        
        # Точка за стеной должна иметь меньший сигнал
        point_behind_wall = heatmap_with_walls[6, 7]  # x=70, y=60 (справа от стены x=60)
        point_similar_no_wall = heatmap_no_walls[6, 7]
        
        self.assertLess(point_behind_wall, point_similar_no_wall)


class TestHeatmapToRGBA(unittest.TestCase):
    """Тесты для преобразования тепловой карты в цвета."""
    
    def test_empty_heatmap(self):
        """Тест: пустая тепловая карта."""
        rgba, alpha = heatmap_to_rgba(np.array([]))
        self.assertEqual(len(rgba), 0)
    
    def test_signal_to_color(self):
        """Тест: преобразование значений в цвета."""
        heatmap = np.array([
            [-30, -50, -70],
            [-40, -60, -80],
            [-50, -70, -90]
        ])
        
        rgba, alpha = heatmap_to_rgba(heatmap, min_signal=-90, max_signal=-30)
        
        # Проверяем размеры
        self.assertEqual(rgba.shape, (3, 3, 4))
        
        # Провяем, что сильный сигнал имеет высокую альфу
        self.assertGreater(rgba[0, 0, 3], rgba[2, 2, 3])
    
    def test_color_gradient(self):
        """Тест: градиент цветов."""
        heatmap = np.array([
            [-30, -45, -60, -75, -90]
        ])
        
        rgba, alpha = heatmap_to_rgba(heatmap, min_signal=-90, max_signal=-30)
        
        # Проверяем, что альфа уменьшается с уменьшением сигнала
        for i in range(4):
            self.assertGreater(rgba[0, i, 3], rgba[0, i+1, 3])


if __name__ == '__main__':
    unittest.main()
