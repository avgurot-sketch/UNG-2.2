"""
Unit-тесты для модуля моделей данных.

Запуск тестов: python -m pytest tests/test_models.py -v
"""
import unittest
from core.models import Wall, Room, AccessPoint, AccessPointModel, Zone


class TestWall(unittest.TestCase):
    """Тесты для класса Wall."""
    
    def test_create_wall(self):
        """Тест: создание стены."""
        wall = Wall(x1=100, y1=100, x2=200, y2=200, material="Кирпич")
        self.assertEqual(wall.x1, 100)
        self.assertEqual(wall.y1, 100)
        self.assertEqual(wall.x2, 200)
        self.assertEqual(wall.y2, 200)
        self.assertEqual(wall.material, "Кирпич")
    
    def test_default_material(self):
        """Тест: материал по умолчанию."""
        wall = Wall(x1=100, y1=100, x2=200, y2=200)
        self.assertEqual(wall.material, "Гипсокартон")
    
    def test_get_attenuation_24g(self):
        """Тест: затухание для 2.4 ГГц."""
        wall = Wall(x1=100, y1=100, x2=200, y2=200, material="Кирпич")
        self.assertEqual(wall.get_attenuation(), 10)
    
    def test_get_attenuation_5g(self):
        """Тест: затухание для 5 ГГц."""
        wall = Wall(x1=100, y1=100, x2=200, y2=200, material="Кирпич")
        self.assertEqual(wall.get_attenuation(band="5g"), 15)
    
    def test_is_near_point(self):
        """Тест: проверка близости точки."""
        wall = Wall(x1=100, y1=100, x2=200, y2=100, material="Гипсокартон")
        # Точка на стене
        self.assertTrue(wall.is_near_point(150, 100, 5))
        # Точка рядом со стеной
        self.assertTrue(wall.is_near_point(150, 105, 5))
        # Точка далеко
        self.assertFalse(wall.is_near_point(150, 200, 5))
    
    def test_get_midpoint(self):
        """Тест: получение середины стены."""
        wall = Wall(x1=100, y1=100, x2=200, y2=200, material="Гипсокартон")
        mx, my = wall.get_midpoint()
        self.assertEqual(mx, 150)
        self.assertEqual(my, 150)


class TestRoom(unittest.TestCase):
    """Тесты для класса Room."""
    
    def test_create_room(self):
        """Тест: создание комнаты."""
        room = Room(x1=100, y1=100, x2=300, y2=250, material="Кирпич")
        self.assertEqual(room.x1, 100)
        self.assertEqual(room.y1, 100)
        self.assertEqual(room.x2, 300)
        self.assertEqual(room.y2, 250)
        self.assertEqual(room.material, "Кирпич")
    
    def test_default_material(self):
        """Тест: материал по умолчанию."""
        room = Room(x1=100, y1=100, x2=300, y2=250)
        self.assertEqual(room.material, "Гипсокартон")
    
    def test_center(self):
        """Тест: центр комнаты."""
        room = Room(x1=100, y1=100, x2=300, y2=250)
        self.assertEqual(room.center_x(), 200)
        self.assertEqual(room.center_y(), 175)
    
    def test_contains_point(self):
        """Тест: проверка точки внутри."""
        room = Room(x1=100, y1=100, x2=300, y2=250)
        # Внутри
        self.assertTrue(room.contains_point(150, 150))
        # Снаружи
        self.assertFalse(room.contains_point(50, 50))
        # На границе
        self.assertTrue(room.contains_point(100, 100))
    
    def test_to_walls(self):
        """Тест: преобразование в стены."""
        room = Room(x1=100, y1=100, x2=300, y2=250, material="Кирпич")
        walls = room.to_walls()
        
        self.assertEqual(len(walls), 4)
        
        # Проверяем координаты стен (стены идут по часовой стрелке)
        self.assertEqual(walls[0].x1, 100)
        self.assertEqual(walls[0].y1, 100)
        self.assertEqual(walls[0].x2, 300)
        
        # 3-я стена: от (300, 250) к (100, 250)
        self.assertEqual(walls[2].x1, 300)
        self.assertEqual(walls[2].y1, 250)
        self.assertEqual(walls[2].x2, 100)
    
    def test_is_near_point(self):
        """Тест: проверка близости точки к комнате."""
        room = Room(x1=100, y1=100, x2=300, y2=250)
        # Внутри (точка внутри комнаты считается "near" по текущей логике)
        self.assertTrue(room.is_near_point(150, 150, 5))
        # Снаружи рядом (x=305 в пределах margin=5 от x2=300)
        self.assertTrue(room.is_near_point(305, 175, 5))
        # Далеко
        self.assertFalse(room.is_near_point(400, 175, 5))


class TestAccessPoint(unittest.TestCase):
    """Тесты для класса AccessPoint."""
    
    def test_create_ap(self):
        """Тест: создание точки доступа."""
        ap = AccessPoint(x=150, y=150, power=20, model=None)
        self.assertEqual(ap.x, 150)
        self.assertEqual(ap.y, 150)
        self.assertEqual(ap.power, 20)
    
    def test_default_power(self):
        """Тест: мощность по умолчанию."""
        ap = AccessPoint(x=150, y=150)
        self.assertEqual(ap.power, 20.0)
    
    def test_is_near_point(self):
        """Тест: проверка близости точки."""
        ap = AccessPoint(x=150, y=150, power=20)
        # Рядом с AP
        self.assertTrue(ap.is_near_point(155, 155, 10))
        # Далеко от AP
        self.assertFalse(ap.is_near_point(200, 200, 10))


class TestAccessPointModel(unittest.TestCase):
    """Тесты для класса AccessPointModel."""
    
    def test_create_model(self):
        """Тест: создание модели ТД."""
        model = AccessPointModel(
            model_name="AP-1234",
            manufacturer="TestCorp",
            bands=["2.4GHz", "5GHz"],
            ap_type="indoor",
            max_power=23,
            antenna_gain=5
        )
        self.assertEqual(model.model_name, "AP-1234")
        self.assertEqual(model.manufacturer, "TestCorp")
        self.assertEqual(model.bands, ["2.4GHz", "5GHz"])
        self.assertEqual(model.ap_type, "indoor")
        self.assertEqual(model.max_power, 23)
        self.assertEqual(model.antenna_gain, 5)
    
    def test_is_dual_band(self):
        """Тест: проверка dual band."""
        model = AccessPointModel(
            model_name="Test",
            manufacturer="Test",
            bands=["2.4GHz", "5GHz"],
            ap_type="indoor",
            max_power=20,
            antenna_gain=5
        )
        self.assertTrue(model.is_dual_band())
    
    def test_not_dual_band(self):
        """Тест: не dual band."""
        model = AccessPointModel(
            model_name="Test",
            manufacturer="Test",
            bands=["2.4GHz"],
            ap_type="indoor",
            max_power=20,
            antenna_gain=5
        )
        self.assertFalse(model.is_dual_band())


class TestZone(unittest.TestCase):
    """Тесты для класса Zone."""
    
    def test_create_zone(self):
        """Тест: создание зоны."""
        points = [(100, 100), (200, 100), (200, 200), (100, 200)]
        zone = Zone(id="1", name="Test Zone", zone_type="coverage", points=points)
        self.assertEqual(zone.id, "1")
        self.assertEqual(zone.name, "Test Zone")
        self.assertEqual(zone.zone_type, "coverage")
        self.assertEqual(len(zone.points), 4)
    
    def test_default_zone_type(self):
        """Тест: тип зоны по умолчанию."""
        zone = Zone(id="1", name="Test", points=[(0, 0)])
        self.assertEqual(zone.zone_type, "coverage")
    
    def test_contains_point_inside(self):
        """Тест: точка внутри зоны."""
        points = [(100, 100), (200, 100), (200, 200), (100, 200)]
        zone = Zone(id="1", name="Test", zone_type="coverage", points=points)
        # Центр зоны
        self.assertTrue(zone.contains_point(150, 150))
    
    def test_contains_point_outside(self):
        """Тест: точка снаружи зоны."""
        points = [(100, 100), (200, 100), (200, 200), (100, 200)]
        zone = Zone(id="1", name="Test", zone_type="coverage", points=points)
        # Вне зоны
        self.assertFalse(zone.contains_point(50, 50))
    
    def test_get_attenuation_factor(self):
        """Тест: коэффициент затухания."""
        zone = Zone(id="1", name="Test", zone_type="exclusion", points=[(0, 0)])
        self.assertEqual(zone.get_attenuation_factor(), 100)


class TestSerialization(unittest.TestCase):
    """Тесты для сериализации/десериализации."""
    
    def test_wall_to_dict(self):
        """Тест: преобразование стены в словарь."""
        wall = Wall(x1=100, y1=100, x2=200, y2=200, material="Кирпич")
        data = wall.to_dict()
        
        self.assertEqual(data['x1'], 100)
        self.assertEqual(data['y1'], 100)
        self.assertEqual(data['x2'], 200)
        self.assertEqual(data['y2'], 200)
        self.assertEqual(data['material'], "Кирпич")
    
    def test_wall_from_dict(self):
        """Тест: создание стены из словаря."""
        data = {
            'x1': 100,
            'y1': 100,
            'x2': 200,
            'y2': 200,
            'material': 'Кирпич'
        }
        wall = Wall.from_dict(data)
        
        self.assertEqual(wall.x1, 100)
        self.assertEqual(wall.material, "Кирпич")
    
    def test_room_to_dict(self):
        """Тест: преобразование комнаты в словарь."""
        room = Room(x1=100, y1=100, x2=300, y2=250, material="Бетон")
        data = room.to_dict()
        
        self.assertEqual(data['x1'], 100)
        self.assertEqual(data['y1'], 100)
        self.assertEqual(data['x2'], 300)
        self.assertEqual(data['y2'], 250)
        self.assertEqual(data['material'], "Бетон")
    
    def test_ap_to_dict(self):
        """Тест: преобразование ТД в словарь."""
        ap = AccessPoint(x=150, y=150, power=23)
        data = ap.to_dict()
        
        self.assertEqual(data['x'], 150)
        self.assertEqual(data['y'], 150)
        self.assertEqual(data['power'], 23)


if __name__ == '__main__':
    unittest.main()
