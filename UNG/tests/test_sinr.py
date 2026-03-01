"""
Unit-тесты для модуля SINR.

Запуск тестов: python -m pytest tests/test_sinr.py -v
"""
import unittest
import numpy as np
from core.sinr import (
    calculate_fspl,
    calculate_wavelength,
    calculate_phase,
    calculate_los_field,
    calculate_signal_power,
    calculate_noise_power,
    get_channel_weight,
    calculate_sinr,
    calculate_sinr_map
)
from core.models import AccessPoint, Wall


class TestFSPL(unittest.TestCase):
    """Тесты для расчёта FSPL."""
    
    def test_fspl_24ghz(self):
        """Тест: FSPL для 2.4GHz на 1 км."""
        fspl = calculate_fspl(1.0, 2400)
        # FSPL = 20*log10(1) + 20*log10(2400) + 32.44 = 0 + 67.6 + 32.44 ≈ 100
        self.assertAlmostEqual(fspl, 100, delta=5)
    
    def test_fspl_5ghz(self):
        """Тест: FSPL для 5GHz на 1 км."""
        fspl = calculate_fspl(1.0, 5200)
        # FSPL = 20*log10(1) + 20*log10(5200) + 32.44 ≈ 74 + 32.44 ≈ 106
        self.assertAlmostEqual(fspl, 106, delta=5)
    
    def test_fspl_distance(self):
        """Тест: зависимость FSPL от расстояния."""
        fspl_100m = calculate_fspl(0.1, 2400)  # 100m = 0.1 km
        fspl_1km = calculate_fspl(1.0, 2400)
        
        # На расстоянии 100м затухание меньше на 20 дБ
        self.assertLess(fspl_100m, fspl_1km)
    
    def test_fspl_zero_distance(self):
        """Тест: FSPL при нулевом расстоянии."""
        fspl = calculate_fspl(0, 2400)
        self.assertEqual(fspl, 0)


class TestWavelength(unittest.TestCase):
    """Тесты для расчёта длины волны."""
    
    def test_wavelength_24ghz(self):
        """Тест: длина волны для 2.4GHz."""
        wavelength = calculate_wavelength("2.4GHz")
        # λ = c/f = 3e8 / 2.4e9 = 0.125 м
        self.assertAlmostEqual(wavelength, 0.125, delta=0.01)
    
    def test_wavelength_5ghz(self):
        """Тест: длина волны для 5GHz."""
        wavelength = calculate_wavelength("5GHz")
        # λ = c/f = 3e8 / 5e9 = 0.06 м
        self.assertAlmostEqual(wavelength, 0.06, delta=0.01)


class TestPhase(unittest.TestCase):
    """Тесты для расчёта фазы."""
    
    def test_phase_1m(self):
        """Тест: фаза на расстоянии 1м."""
        phase = calculate_phase(1.0, "2.4GHz")
        # phase = 2*pi*d/lambda = 2*pi*1/0.125 ≈ 50 рад
        self.assertGreater(phase, 0)
    
    def test_phase_zero_distance(self):
        """Тест: фаза при нулевом расстоянии."""
        phase = calculate_phase(0, "2.4GHz")
        self.assertEqual(phase, 0)


class TestLOSField(unittest.TestCase):
    """Тесты для расчёта поля LOS."""
    
    def setUp(self):
        """Создание тестовых объектов."""
        self.ap = AccessPoint(x=100, y=100, power=20, frequency_band="2.4GHz")
        self.walls = []
    
    def test_los_field_at_ap(self):
        """Тест: поле в точке размещения AP."""
        # При расстоянии 0 поле должно быть 1
        field = calculate_los_field(self.ap, 100, 100, self.walls, 100)
        self.assertAlmostEqual(np.abs(field), 1.0, delta=0.1)
    
    def test_los_field_far_away(self):
        """Тест: поле далеко от AP."""
        # На расстоянии 10м поле должно быть меньше
        field_1m = calculate_los_field(self.ap, 100, 200, self.walls, 100)  # 1m
        field_10m = calculate_los_field(self.ap, 1000, 100, self.walls, 100)  # 10m
        
        # При большем расстоянии амплитуда меньше
        self.assertGreater(np.abs(field_1m), np.abs(field_10m))


class TestSignalPower(unittest.TestCase):
    """Тесты для расчёта мощности сигнала."""
    
    def setUp(self):
        """Создание тестовых объектов."""
        self.ap = AccessPoint(x=100, y=100, power=20, frequency_band="2.4GHz")
        self.walls = []
    
    def test_signal_power_at_ap(self):
        """Тест: мощность в точке размещения AP."""
        power = calculate_signal_power(self.ap, 100, 100, self.walls, 100)
        # При нулевом расстоянии мощность меньше из-за калибровки
        self.assertLess(power, 30)
    
    def test_signal_power_decreases_with_distance(self):
        """Тест: мощность уменьшается с расстоянием."""
        power_1m = calculate_signal_power(self.ap, 100, 200, self.walls, 100)  # 1m
        power_10m = calculate_signal_power(self.ap, 1000, 100, self.walls, 100)  # 10m
        
        self.assertGreater(power_1m, power_10m)


class TestNoisePower(unittest.TestCase):
    """Тесты для расчёта мощности шума."""
    
    def test_noise_power_default(self):
        """Тест: мощность шума по умолчанию."""
        noise = calculate_noise_power()
        # P = 10^(-90/10) = 10^(-9) = 1e-9 мВт
        self.assertAlmostEqual(noise, 1e-9, places=2)
    
    def test_noise_power_custom(self):
        """Тест: мощность шума сustom."""
        noise = calculate_noise_power(-100)
        # P = 10^(-100/10) = 10^(-10) = 1e-10 мВт
        self.assertAlmostEqual(noise, 1e-10, places=2)


class TestChannelWeight(unittest.TestCase):
    """Тесты для расчёта веса канала."""
    
    def test_same_channel(self):
        """Тест: одинаковые каналы."""
        weight = get_channel_weight(1, 1, "2.4GHz")
        self.assertEqual(weight, 1.0)
    
    def test_non_overlapping_24ghz(self):
        """Тест: неперекрывающиеся каналы 2.4GHz."""
        weight = get_channel_weight(1, 6, "2.4GHz")
        self.assertEqual(weight, 0.0)
    
    def test_adjacent_channels(self):
        """Тест: соседние каналы."""
        weight = get_channel_weight(1, 2, "2.4GHz")
        self.assertGreater(weight, 0)


class TestSINR(unittest.TestCase):
    """Тесты для расчёта SINR."""
    
    def setUp(self):
        """Создание тестовых объектов."""
        self.ap1 = AccessPoint(x=100, y=100, power=20, frequency_band="2.4GHz", channel=1)
        self.ap2 = AccessPoint(x=500, y=500, power=20, frequency_band="2.4GHz", channel=1)
        self.walls = []
    
    def test_sinr_no_interference(self):
        """Тест: SINR без интерференции."""
        # Только одна AP - нет интерференции
        sinr = calculate_sinr(
            self.ap1,
            [self.ap1],  # та же AP
            100, 200,
            self.walls,
            100
        )
        self.assertGreater(sinr, 0)
    
    def test_sinr_with_interference(self):
        """Тест: SINR с интерференцией."""
        sinr = calculate_sinr(
            self.ap1,
            [self.ap1, self.ap2],
            100, 200,
            self.walls,
            100
        )
        # Должен быть меньше, чем без интерференции
        self.assertLess(sinr, 50)
    
    def test_sinr_different_channels(self):
        """Тест: SINR с разными каналами."""
        self.ap2.channel = 1  # Тот же канал
        sinr_same_ch = calculate_sinr(self.ap1, [self.ap1, self.ap2], 100, 200, self.walls, 100)
        
        self.ap2.channel = 6  # Неперекрывающийся канал
        sinr_diff_ch = calculate_sinr(self.ap1, [self.ap1, self.ap2], 100, 200, self.walls, 100)
        
        # С разными каналами SINR выше (меньше интерференции)
        self.assertGreater(sinr_diff_ch, sinr_same_ch)


class TestSINRMap(unittest.TestCase):
    """Тесты для расчёта карты SINR."""
    
    def test_sinr_map_empty(self):
        """Тест: пустая карта SINR."""
        sinr_map, signal_map, x_coords, y_coords = calculate_sinr_map(
            [], [], 100, 100
        )
        self.assertEqual(len(sinr_map), 0)
    
    def test_sinr_map_single_ap(self):
        """Тест: карта SINR с одной AP."""
        ap = AccessPoint(x=100, y=100, power=20, frequency_band="2.4GHz")
        
        sinr_map, signal_map, x_coords, y_coords = calculate_sinr_map(
            [ap], [], 200, 200, step=20
        )
        
        # Проверяем размеры
        self.assertGreater(len(sinr_map), 0)
        self.assertGreater(len(x_coords), 0)
    
    def test_sinr_map_multiple_aps(self):
        """Тест: карта SINR с несколькими AP."""
        ap1 = AccessPoint(x=100, y=100, power=20, frequency_band="2.4GHz", channel=1)
        ap2 = AccessPoint(x=300, y=300, power=20, frequency_band="2.4GHz", channel=6)
        
        sinr_map, signal_map, x_coords, y_coords = calculate_sinr_map(
            [ap1, ap2], [], 400, 400, step=40
        )
        
        # Проверяем, что SINR определён
        self.assertTrue(np.all(np.isfinite(sinr_map)))


if __name__ == '__main__':
    unittest.main()
