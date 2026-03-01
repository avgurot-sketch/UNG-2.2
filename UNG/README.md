# 📡 UNG (Universal Network Planner)

Приложение для проектирования Wi-Fi покрытия на Python + PyQt5.

---

## Возможности

- Загрузка плана помещения
- Рисование стен, комнат, полигонов
- Размещение точек доступа
- Расчёт тепловой карты покрытия
- Учёт затухания сигнала в стенах (18 материалов)
- SINR анализ
- 3D визуализация
- Ray Tracing (LOS + отражения 1-2 кратные)
- Дифракция на краях
- Advisor (авторасстановка ТД)
- Калибровка модели
- Редактирование толщины стен

---

## Запуск

```bash
cd UNG
python main.py
```

или

```bash
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
python main.py
```

---

## Тесты

```bash
python -m pytest tests -v
```

---

## Структура проекта

```
UNG/
├── main.py              # Точка входа
├── ui/                 # Интерфейс
│   ├── main_window.py
│   └── canvas.py
├── core/               # Логика
│   ├── models.py       # Модели данных
│   ├── calculator.py   # Расчёты
│   ├── sinr.py         # SINR
│   ├── ray_tracer.py   # Ray Tracing
│   ├── advisor.py      # Advisor
│   ├── calibration.py  # Калибровка
│   └── visualization.py
├── tests/              # Тесты
├── assets/             # Ресурсы
└── projects/           # Примеры проектов
```

---

## Клавиши

| Клавиша | Действие |
|---------|----------|
| Ctrl+Z | Отменить |
| Ctrl+Y | Повторить |
| Delete | Удалить |
| Enter | Завершить полигон |
| Esc | Отмена |
| Колесо | Зум |
| Средняя кнопка | Панорамирование |

---

## Требования

- Python 3.8+
- PyQt5
- numpy
- matplotlib
- scipy

---

*UNG - бесплатная альтернатива коммерческим решениям (Ekahau, NetSpot)*
