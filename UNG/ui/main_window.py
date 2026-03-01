"""
Main application window for Wi-Fi coverage planner.
"""
import os
import json
from PyQt5.QtWidgets import (
    QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
    QPushButton, QToolBar, QAction, QLabel, QComboBox,
    QFileDialog, QMessageBox, QScrollArea, QFrame,
    QStatusBar, QToolButton, QCheckBox, QSpinBox
)
from PyQt5.QtCore import Qt, QSize
from PyQt5.QtGui import QIcon, QFont, QKeySequence

from .canvas import PlanCanvas
from core.models import WALL_MATERIALS, AccessPointModel, DEFAULT_AP_MODEL


class MainWindow(QMainWindow):
    """
    Main window for Wi-Fi coverage planner application.
    """
    
    def __init__(self):
        super().__init__()
        
        # Current project file path
        self.current_project_file = None
        self.project_modified = False
        
        self.setWindowTitle("Wi-Fi Планировщик Покрытия")
        self.setMinimumSize(1024, 768)
        
        # Set default dark mode
        self.dark_background = True
        
        # Set dark theme for the entire application
        self._apply_dark_theme()
        
        # Create central widget and layout
        self.central_widget = QWidget()
        self.setCentralWidget(self.central_widget)
        
        self.main_layout = QHBoxLayout(self.central_widget)
        self.main_layout.setContentsMargins(0, 0, 0, 0)
        
        # Create toolbar area (left panel)
        self._create_toolbar()
        
        # Create canvas area (right)
        self._create_canvas_area()
        
        # Connect canvas signals
        self.canvas.project_modified.connect(self._on_project_modified)
        
        # Create menu bar
        self._create_menu()
        
        # Create status bar
        self.statusBar().showMessage("Готов")
        
        # Load default project
        self._load_default_project()
        
        # Apply dark mode to canvas at startup
        self.canvas.set_dark_background(True)
        
    def _create_toolbar(self):
        """Create left toolbar with tools - scrollable."""
        # Toolbar scroll area
        toolbar_scroll = QScrollArea()
        toolbar_scroll.setWidgetResizable(True)
        toolbar_scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        toolbar_scroll.setVerticalScrollBarPolicy(Qt.ScrollBarAsNeeded)
        toolbar_scroll.setStyleSheet("background-color: #3c3c3c; border: none;")
        toolbar_scroll.setFixedWidth(230)
        
        # Toolbar container
        toolbar_frame = QFrame()
        toolbar_frame.setFrameShape(QFrame.NoFrame)
        toolbar_frame.setStyleSheet("background-color: #3c3c3c;")
        
        toolbar_layout = QVBoxLayout(toolbar_frame)
        toolbar_layout.setContentsMargins(10, 10, 10, 10)
        toolbar_layout.setSpacing(8)
        toolbar_layout.setSizeConstraint(QVBoxLayout.SetMinAndMaxSize)
        
        # Title
        title_label = QLabel("Инструменты")
        title_label.setFont(QFont("Arial", 12, QFont.Bold))
        title_label.setMinimumHeight(25)
        toolbar_layout.addWidget(title_label)
        
        toolbar_layout.addSpacing(10)
        
        # Mode buttons
        self.mode_group = []
        
        # Common button style with border
        btn_style = "QPushButton { background-color: #3c3c3c; color: #d4d4d4; border: 2px solid #666666; border-radius: 4px; padding: 6px; } QPushButton:hover { border: 2px solid #999999; background-color: #4a4a4a; } QPushButton:checked { border: 2px solid #0078d4; background-color: #4a4a4a; }"
        
        # Style for combo boxes and spin boxes
        input_style = "QComboBox, QSpinBox { background-color: #3c3c3c; color: #d4d4d4; border: 2px solid #666666; border-radius: 3px; padding: 4px; } QComboBox:hover, QSpinBox:hover { border: 2px solid #999999; } QComboBox::drop-down { border: none; }"
        
        # Select/Move mode
        self.btn_select = QPushButton("📍 Выбор / Перемещение")
        self.btn_select.setToolTip("Выбор и перемещение объектов на плане")
        self.btn_select.setCheckable(True)
        self.btn_select.setChecked(True)
        self.btn_select.setStyleSheet(btn_style)
        self.btn_select.clicked.connect(lambda: self._set_mode(PlanCanvas.MODE_SELECT))
        toolbar_layout.addWidget(self.btn_select)
        self.mode_group.append(self.btn_select)
        
        # Wall mode
        self.btn_wall = QPushButton("Стена (линия)")
        self.btn_wall.setToolTip("Рисование стены - проведите линию")
        self.btn_wall.setCheckable(True)
        self.btn_wall.setStyleSheet(btn_style)
        self.btn_wall.clicked.connect(lambda: self._set_mode(PlanCanvas.MODE_WALL))
        toolbar_layout.addWidget(self.btn_wall)
        self.mode_group.append(self.btn_wall)
        
        # Room mode
        self.btn_room = QPushButton("Комната (прямоугольник)")
        self.btn_room.setToolTip("Рисование комнаты - прямоугольник")
        self.btn_room.setCheckable(True)
        self.btn_room.setStyleSheet(btn_style)
        self.btn_room.clicked.connect(lambda: self._set_mode(PlanCanvas.MODE_ROOM))
        toolbar_layout.addWidget(self.btn_room)
        self.mode_group.append(self.btn_room)
        
        # Polygon mode
        self.btn_polygon = QPushButton("Полигон (сложная форма)")
        self.btn_polygon.setToolTip("Рисование полигона - сложная форма")
        self.btn_polygon.setCheckable(True)
        self.btn_polygon.setStyleSheet(btn_style)
        self.btn_polygon.clicked.connect(lambda: self._set_mode(PlanCanvas.MODE_POLYGON))
        toolbar_layout.addWidget(self.btn_polygon)
        self.mode_group.append(self.btn_polygon)
        
        toolbar_layout.addSpacing(5)
        
        # Edit wall mode
        self.btn_edit_wall = QPushButton("Редактировать стены")
        self.btn_edit_wall.setCheckable(True)
        self.btn_edit_wall.setStyleSheet(btn_style)
        self.btn_edit_wall.clicked.connect(lambda: self._set_mode(PlanCanvas.MODE_EDIT_WALL))
        toolbar_layout.addWidget(self.btn_edit_wall)
        self.mode_group.append(self.btn_edit_wall)
        
        # Edit room mode
        self.btn_edit_room = QPushButton("Редактировать комнаты")
        self.btn_edit_room.setCheckable(True)
        self.btn_edit_room.setStyleSheet(btn_style)
        self.btn_edit_room.clicked.connect(lambda: self._set_mode(PlanCanvas.MODE_EDIT_ROOM))
        toolbar_layout.addWidget(self.btn_edit_room)
        self.mode_group.append(self.btn_edit_room)
        
        toolbar_layout.addSpacing(5)
        
        # AP mode
        self.btn_ap = QPushButton("Точка доступа")
        self.btn_ap.setCheckable(True)
        self.btn_ap.setStyleSheet(btn_style)
        self.btn_ap.clicked.connect(lambda: self._set_mode(PlanCanvas.MODE_AP))
        toolbar_layout.addWidget(self.btn_ap)
        self.mode_group.append(self.btn_ap)
        
        # Delete mode
        self.btn_delete = QPushButton("Удалить")
        self.btn_delete.setCheckable(True)
        self.btn_delete.setStyleSheet(btn_style)
        self.btn_delete.clicked.connect(lambda: self._set_mode(PlanCanvas.MODE_DELETE))
        toolbar_layout.addWidget(self.btn_delete)
        self.mode_group.append(self.btn_delete)
        
        # Ruler mode
        self.btn_ruler = QPushButton("Линейка")
        self.btn_ruler.setCheckable(True)
        self.btn_ruler.setStyleSheet(btn_style)
        self.btn_ruler.clicked.connect(lambda: self._set_mode(PlanCanvas.MODE_RULER))
        toolbar_layout.addWidget(self.btn_ruler)
        self.mode_group.append(self.btn_ruler)
        
        toolbar_layout.addSpacing(15)
        
        # Material selector (for walls)
        material_label = QLabel("Материал стен:")
        material_label.setFixedHeight(20)
        toolbar_layout.addWidget(material_label)
        
        self.material_combo = QComboBox()
        self.material_combo.setStyleSheet(input_style)
        self.material_combo.addItems(WALL_MATERIALS)
        self.material_combo.currentTextChanged.connect(self._on_material_changed)
        toolbar_layout.addWidget(self.material_combo)
        
        toolbar_layout.addSpacing(15)
        
        # Access Point section
        ap_section_label = QLabel("Точка доступа")
        ap_section_label.setFont(QFont("Arial", 10, QFont.Bold))
        ap_section_label.setFixedHeight(20)
        toolbar_layout.addWidget(ap_section_label)
        
        # AP Model selector
        ap_model_label = QLabel("Модель:")
        ap_model_label.setFixedHeight(20)
        toolbar_layout.addWidget(ap_model_label)
        
        self.ap_model_combo = QComboBox()
        self.ap_model_combo.setStyleSheet(input_style)
        self._load_ap_models()
        self.ap_model_combo.currentIndexChanged.connect(self._on_ap_model_changed)
        toolbar_layout.addWidget(self.ap_model_combo)
        
        # AP Info label
        self.ap_info_label = QLabel("")
        self.ap_info_label.setStyleSheet("color: #888; font-size: 9px;")
        self.ap_info_label.setFixedHeight(16)
        toolbar_layout.addWidget(self.ap_info_label)
        
        # Frequency band selector
        band_label = QLabel("Диапазон:")
        band_label.setFixedHeight(20)
        toolbar_layout.addWidget(band_label)
        
        self.band_combo = QComboBox()
        self.band_combo.setStyleSheet(input_style)
        self.band_combo.addItems(["2.4 ГГц", "5 ГГц"])
        self.band_combo.currentIndexChanged.connect(self._on_band_changed)
        toolbar_layout.addWidget(self.band_combo)
        
        # Channel selector
        channel_label = QLabel("Канал:")
        channel_label.setFixedHeight(20)
        toolbar_layout.addWidget(channel_label)
        
        self.channel_combo = QComboBox()
        self.channel_combo.setStyleSheet(input_style)
        self.channel_combo.addItem("Авто", 0)
        self._populate_24g_channels()
        self.channel_combo.currentIndexChanged.connect(self._on_channel_changed)
        toolbar_layout.addWidget(self.channel_combo)
        
        # Power selector
        power_label = QLabel("Мощность (dBm):")
        power_label.setFixedHeight(20)
        toolbar_layout.addWidget(power_label)
        
        self.power_spin = QSpinBox()
        self.power_spin.setStyleSheet(input_style)
        self.power_spin.setRange(5, 30)
        self.power_spin.setValue(20)
        self.power_spin.valueChanged.connect(self._on_power_changed)
        toolbar_layout.addWidget(self.power_spin)
        
        toolbar_layout.addSpacing(15)
        
        # Calculate button
        self.btn_calculate = QPushButton("Рассчитать покрытие")
        self.btn_calculate.setStyleSheet("""
            QPushButton {
                background-color: #4CAF50;
                color: white;
                padding: 10px;
                border-radius: 4px;
                font-weight: bold;
                border: 2px solid #2e7d32;
            }
            QPushButton:hover {
                background-color: #45a049;
                border: 2px solid #4caf50;
            }
            QPushButton:pressed {
                background-color: #2e7d32;
            }
        """)
        self.btn_calculate.clicked.connect(self._on_calculate)
        toolbar_layout.addWidget(self.btn_calculate)
        
        # Visualize rays button
        self.btn_rays = QPushButton("Показать лучи")
        self.btn_rays.setStyleSheet("""
            QPushButton {
                background-color: #2196F3;
                color: white;
                padding: 10px;
                border-radius: 4px;
                font-weight: bold;
                border: 2px solid #1976D2;
            }
            QPushButton:hover {
                background-color: #42A5F5;
                border: 2px solid #2196F3;
            }
            QPushButton:pressed {
                background-color: #1976D2;
            }
        """)
        self.btn_rays.clicked.connect(self._on_visualize_rays)
        toolbar_layout.addWidget(self.btn_rays)
        
        toolbar_layout.addSpacing(15)
        
        # ====== SINR Section ======
        sinr_label = QLabel("📡 Анализ")
        sinr_label.setFont(QFont("Arial", 10, QFont.Bold))
        sinr_label.setFixedHeight(20)
        toolbar_layout.addWidget(sinr_label)
        
        # SINR Coverage button
        self.btn_sinr = QPushButton("📊 SINR карта")
        toolbar_layout.addSpacing(10)
        
        # ====== Interference Section ======
        interference_label = QLabel("⚡ Помехи")
        interference_label.setFont(QFont("Arial", 10, QFont.Bold))
        interference_label.setFixedHeight(20)
        toolbar_layout.addWidget(interference_label)
        
        # Interference button with menu
        self.btn_interference = QPushButton("⚡ Источники помех")
        self.btn_interference.setStyleSheet("""
            QPushButton {
                background-color: #E91E63;
                color: white;
                padding: 10px;
                border-radius: 4px;
                font-weight: bold;
                border: 2px solid #C2185B;
            }
            QPushButton:hover {
                background-color: #F06292;
                border: 2px solid #E91E63;
            }
            QPushButton:pressed {
                background-color: #C2185B;
            }
        """)
        self.btn_interference.setCheckable(True)
        self.btn_interference.clicked.connect(self._on_interference_mode)
        toolbar_layout.addWidget(self.btn_interference)
        
        # Interference status
        self.interference_status_label = QLabel("Помехи: выкл")
        self.interference_status_label.setStyleSheet("color: #888; font-size: 9px;")
        self.interference_status_label.setFixedHeight(16)
        toolbar_layout.addWidget(self.interference_status_label)
        
        # Add interference source buttons
        self.btn_add_interference = QPushButton("➕ Добавить источник")
        self.btn_add_interference.setStyleSheet("""
            QPushButton {
                background-color: #9C27B0;
                color: white;
                padding: 8px;
                border-radius: 4px;
                border: 2px solid #7B1FA2;
            }
            QPushButton:hover {
                background-color: #BA68C8;
            }
        """)
        self.btn_add_interference.clicked.connect(self._on_add_interference_source)
        toolbar_layout.addWidget(self.btn_add_interference)
        
        toolbar_layout.addSpacing(10)

        self.btn_sinr.setStyleSheet("""
            QPushButton {
                background-color: #FF9800;
                color: white;
                padding: 10px;
                border-radius: 4px;
                font-weight: bold;
                border: 2px solid #F57C00;
            }
            QPushButton:hover {
                background-color: #FFB74D;
                border: 2px solid #FF9800;
            }
            QPushButton:pressed {
                background-color: #F57C00;
            }
        """)
        self.btn_sinr.clicked.connect(self._on_sinr_coverage)
        toolbar_layout.addWidget(self.btn_sinr)
        
        # 3D Visualization button
        self.btn_3d = QPushButton("🌐 3D визуализация")
        self.btn_3d.setStyleSheet("""
            QPushButton {
                background-color: #00BCD4;
                color: white;
                padding: 10px;
                border-radius: 4px;
                font-weight: bold;
                border: 2px solid #00ACC1;
            }
            QPushButton:hover {
                background-color: #4DD0E1;
                border: 2px solid #00BCD4;
            }
            QPushButton:pressed {
                background-color: #00ACC1;
            }
        """)
        self.btn_3d.clicked.connect(self._on_3d_visualization)
        toolbar_layout.addWidget(self.btn_3d)
        
        # Advisor button
        self.btn_advisor = QPushButton("🤖 Advisor")
        self.btn_advisor.setStyleSheet("""
            QPushButton {
                background-color: #E91E63;
                color: white;
                padding: 10px;
                border-radius: 4px;
                font-weight: bold;
                border: 2px solid #C2185B;
            }
            QPushButton:hover {
                background-color: #F06292;
                border: 2px solid #E91E63;
            }
            QPushButton:pressed {
                background-color: #C2185B;
            }
        """)
        self.btn_advisor.clicked.connect(self._on_advisor)
        toolbar_layout.addWidget(self.btn_advisor)
        
        toolbar_layout.addSpacing(10)
        
        # ====== Calibration Section ======
        calib_label = QLabel("⚙️ Калибровка")
        calib_label.setFont(QFont("Arial", 10, QFont.Bold))
        calib_label.setFixedHeight(20)
        toolbar_layout.addWidget(calib_label)
        
        # Import measurements button
        self.btn_import_measurements = QPushButton("📥 Импорт замеров")
        self.btn_import_measurements.setStyleSheet("""
            QPushButton {
                background-color: #607D8B;
                color: white;
                padding: 8px;
                border-radius: 4px;
                border: 2px solid #546E7A;
            }
            QPushButton:hover {
                background-color: #78909C;
            }
        """)
        self.btn_import_measurements.clicked.connect(self._on_import_measurements)
        toolbar_layout.addWidget(self.btn_import_measurements)
        
        # Calibrate button
        self.btn_calibrate = QPushButton("🔧 Калибровать")
        self.btn_calibrate.setStyleSheet("""
            QPushButton {
                background-color: #009688;
                color: white;
                padding: 8px;
                border-radius: 4px;
                font-weight: bold;
                border: 2px solid #00796B;
            }
            QPushButton:hover {
                background-color: #26A69A;
            }
        """)
        self.btn_calibrate.clicked.connect(self._on_calibrate)
        toolbar_layout.addWidget(self.btn_calibrate)
        
        # Calibration status
        self.calib_status_label = QLabel("Калибровка: нет точек")
        self.calib_status_label.setStyleSheet("color: #888; font-size: 9px;")
        self.calib_status_label.setFixedHeight(16)
        toolbar_layout.addWidget(self.calib_status_label)
        
        # Add measurement point mode
        self.btn_add_measure = QPushButton("📍 + Точка замера")
        self.btn_add_measure.setStyleSheet("""
            QPushButton {
                background-color: #FF5722;
                color: white;
                padding: 8px;
                border-radius: 4px;
                border: 2px solid #E64A19;
            }
            QPushButton:hover {
                background-color: #FF8A65;
            }
        """)
        self.btn_add_measure.setCheckable(True)
        self.btn_add_measure.clicked.connect(self._on_add_measure_mode)
        toolbar_layout.addWidget(self.btn_add_measure)
        
        # Add measurement input
        measure_layout = QHBoxLayout()
        self.measure_x = QSpinBox()
        self.measure_x.setStyleSheet(input_style)
        self.measure_x.setRange(0, 10000)
        self.measure_x.setPrefix("X: ")
        self.measure_x.setFixedHeight(25)
        
        self.measure_y = QSpinBox()
        self.measure_y.setStyleSheet(input_style)
        self.measure_y.setRange(0, 10000)
        self.measure_y.setPrefix("Y: ")
        self.measure_y.setFixedHeight(25)
        
        self.measure_signal = QSpinBox()
        self.measure_signal.setStyleSheet(input_style)
        self.measure_signal.setRange(-100, 0)
        self.measure_signal.setValue(-50)
        self.measure_signal.setPrefix("dBm: ")
        self.measure_signal.setFixedHeight(25)
        
        measure_layout.addWidget(self.measure_x)
        measure_layout.addWidget(self.measure_y)
        measure_layout.addWidget(self.measure_signal)
        toolbar_layout.addLayout(measure_layout)
        
        # Add point button
        self.btn_add_measure_point = QPushButton("Добавить точку")
        self.btn_add_measure_point.setStyleSheet("""
            QPushButton {
                background-color: #4CAF50;
                color: white;
                padding: 5px;
                border-radius: 3px;
                border: 1px solid #388E3C;
            }
            QPushButton:hover {
                background-color: #66BB6A;
            }
        """)
        self.btn_add_measure_point.clicked.connect(self._on_add_measure_point)
        toolbar_layout.addWidget(self.btn_add_measure_point)
        
        toolbar_layout.addSpacing(15)
        
        # Signal meter mode button
        self.btn_signal_meter = QPushButton("Измеритель сигнала")
        self.btn_signal_meter.setStyleSheet("""
            QPushButton {
                background-color: #9C27B0;
                color: white;
                padding: 10px;
                border-radius: 4px;
                font-weight: bold;
                border: 2px solid #7B1FA2;
            }
            QPushButton:hover {
                background-color: #BA68C8;
                border: 2px solid #9C27B0;
            }
            QPushButton:pressed {
                background-color: #7B1FA2;
            }
            QPushButton:checked {
                background-color: #7B1FA2;
                border: 2px solid #E040FB;
            }
        """)
        self.btn_signal_meter.setCheckable(True)
        self.btn_signal_meter.clicked.connect(self._on_signal_meter_mode)
        toolbar_layout.addWidget(self.btn_signal_meter)
        
        # Clear button
        self.btn_clear = QPushButton("Очистить всё")
        self.btn_clear.setStyleSheet("""
            QPushButton {
                background-color: #f44336;
                color: white;
                padding: 10px;
                border-radius: 4px;
                border: 2px solid #c62828;
            }
            QPushButton:hover {
                background-color: #da190b;
                border: 2px solid #f44336;
            }
            QPushButton:pressed {
                background-color: #c62828;
            }
        """)
        self.btn_clear.clicked.connect(self._on_clear)
        toolbar_layout.addWidget(self.btn_clear)
        
        toolbar_layout.addSpacing(15)
        
        # Zoom controls
        zoom_label = QLabel("Масштаб:")
        zoom_label.setFixedHeight(20)
        toolbar_layout.addWidget(zoom_label)
        
        zoom_btn_layout = QHBoxLayout()
        zoom_btn_layout.setSpacing(2)
        
        small_btn_style = "QPushButton { background-color: #3c3c3c; color: #d4d4d4; border: 2px solid #666666; border-radius: 3px; } QPushButton:hover { border: 2px solid #999999; }"
        
        self.btn_zoom_out = QPushButton("-")
        self.btn_zoom_out.setFixedSize(35, 28)
        self.btn_zoom_out.setStyleSheet(small_btn_style)
        self.btn_zoom_out.clicked.connect(self._on_zoom_out)
        zoom_btn_layout.addWidget(self.btn_zoom_out)
        
        self.btn_zoom_reset = QPushButton("100%")
        self.btn_zoom_reset.setFixedSize(50, 28)
        self.btn_zoom_reset.setStyleSheet(small_btn_style)
        self.btn_zoom_reset.clicked.connect(self._on_zoom_reset)
        zoom_btn_layout.addWidget(self.btn_zoom_reset)
        
        self.btn_zoom_in = QPushButton("+")
        self.btn_zoom_in.setFixedSize(35, 28)
        self.btn_zoom_in.setStyleSheet(small_btn_style)
        self.btn_zoom_in.clicked.connect(self._on_zoom_in)
        zoom_btn_layout.addWidget(self.btn_zoom_in)
        
        toolbar_layout.addLayout(zoom_btn_layout)
        
        toolbar_layout.addSpacing(10)
        
        # Canvas size controls
        size_label = QLabel("Размер холста:")
        size_label.setFixedHeight(20)
        toolbar_layout.addWidget(size_label)
        
        size_layout = QHBoxLayout()
        size_layout.setSpacing(2)
        
        self.width_spin = QSpinBox()
        self.width_spin.setStyleSheet(input_style)
        self.width_spin.setRange(100, 5000)
        self.width_spin.setValue(2400)
        self.width_spin.setToolTip("Ширина")
        self.width_spin.setFixedHeight(28)
        size_layout.addWidget(self.width_spin)
        
        self.height_spin = QSpinBox()
        self.height_spin.setStyleSheet(input_style)
        self.height_spin.setRange(100, 5000)
        self.height_spin.setValue(2400)
        self.height_spin.setToolTip("Высота")
        self.height_spin.setFixedHeight(28)
        size_layout.addWidget(self.height_spin)
        
        self.btn_resize = QPushButton("ОК")
        self.btn_resize.setToolTip("Изменить размер холста")
        self.btn_resize.setFixedSize(40, 28)
        self.btn_resize.setStyleSheet(small_btn_style)
        self.btn_resize.clicked.connect(self._on_resize_canvas)
        size_layout.addWidget(self.btn_resize)
        
        toolbar_layout.addLayout(size_layout)
        
        toolbar_layout.addSpacing(10)
        
        # Dark background toggle
        self.chk_dark_bg = QCheckBox("Тёмный фон")
        self.chk_dark_bg.setFixedHeight(20)
        self.chk_dark_bg.setChecked(True)
        self.chk_dark_bg.stateChanged.connect(self._on_dark_background_changed)
        toolbar_layout.addWidget(self.chk_dark_bg)
        
        # Spacer
        toolbar_layout.addStretch()
        
        # Info label
        info_label = QLabel(
            "Масштаб: 100 пикс. = 1 м\n"
            "Колесо мыши - зум\n"
            "Средняя кнопка - панорамирование\n"
            "Enter - завершить полигон\n"
            "Esc - отмена"
        )
        info_label.setStyleSheet("color: #888; font-size: 10px;")
        info_label.setFixedHeight(80)
        toolbar_layout.addWidget(info_label)
        
        # Set the widget for scroll area
        toolbar_scroll.setWidget(toolbar_frame)
        
        # Save reference for dynamic resizing
        self.toolbar_scroll = toolbar_scroll
        
        # Add toolbar scroll to main layout (fixed width)
        self.main_layout.addWidget(toolbar_scroll, 0)
        
    def _create_canvas_area(self):
        """Create canvas scroll area."""
        # Scroll area for canvas
        scroll = QScrollArea()
        scroll.setWidgetResizable(False)
        scroll.setAlignment(Qt.AlignCenter)
        
        # Canvas
        self.canvas = PlanCanvas()
        self.canvas.setMinimumSize(2400, 2400)
        self.canvas.setStyleSheet("background-color: #3c3c3c;")
        
        scroll.setWidget(self.canvas)
        
        # Add to main layout
        self.main_layout.addWidget(scroll, 1)
        
        # Apply initial font settings after canvas is created
        self._update_toolbar_font()
        
    def _create_menu(self):
        """Create menu bar."""
        menubar = self.menuBar()
        
        # File menu
        file_menu = menubar.addMenu("Файл")
        
        # New project
        new_action = QAction("Новый проект", self)
        new_action.setShortcut("Ctrl+N")
        new_action.triggered.connect(self._on_new_project)
        file_menu.addAction(new_action)
        
        # Undo
        self.undo_action = QAction("Отменить", self)
        self.undo_action.setShortcut("Ctrl+Z")
        self.undo_action.triggered.connect(self._on_undo)
        file_menu.addAction(self.undo_action)
        
        # Redo
        self.redo_action = QAction("Повторить", self)
        self.redo_action.setShortcut("Ctrl+Y")
        self.redo_action.triggered.connect(self._on_redo)
        file_menu.addAction(self.redo_action)
        
        file_menu.addSeparator()
        
        # Open project
        open_proj_action = QAction("Открыть проект...", self)
        open_proj_action.setShortcut("Ctrl+Shift+O")
        open_proj_action.triggered.connect(self._on_open_project)
        file_menu.addAction(open_proj_action)
        
        # Save project
        save_action = QAction("Сохранить проект", self)
        save_action.setShortcut("Ctrl+S")
        save_action.triggered.connect(self._on_save_project)
        file_menu.addAction(save_action)
        
        # Save as
        save_as_action = QAction("Сохранить как...", self)
        save_as_action.setShortcut("Ctrl+Shift+S")
        save_as_action.triggered.connect(self._on_save_project_as)
        file_menu.addAction(save_as_action)
        
        file_menu.addSeparator()
        
        # Open floor plan
        open_action = QAction("Открыть план...", self)
        open_action.setShortcut("Ctrl+O")
        open_action.triggered.connect(self._on_open_plan)
        file_menu.addAction(open_action)
        
        file_menu.addSeparator()
        
        exit_action = QAction("Выход", self)
        exit_action.setShortcut("Ctrl+Q")
        exit_action.triggered.connect(self.close)
        file_menu.addAction(exit_action)
        
        # View menu
        view_menu = menubar.addMenu("Вид")
        
        # Grid toggle
        self.grid_action = QAction("Показать сетку", self)
        self.grid_action.setCheckable(True)
        self.grid_action.setChecked(True)
        self.grid_action.triggered.connect(self._on_toggle_grid)
        view_menu.addAction(self.grid_action)
        
        # Snap toggle
        self.snap_action = QAction("Привязка к сетке", self)
        self.snap_action.setCheckable(True)
        self.snap_action.setChecked(True)
        self.snap_action.triggered.connect(self._on_toggle_snap)
        view_menu.addAction(self.snap_action)
        
        view_menu.addSeparator()
        
        # Zoom actions
        zoom_in_action = QAction("Увеличить", self)
        zoom_in_action.setShortcut(QKeySequence.ZoomIn)
        zoom_in_action.triggered.connect(self._on_zoom_in)
        view_menu.addAction(zoom_in_action)
        
        zoom_out_action = QAction("Уменьшить", self)
        zoom_out_action.setShortcut(QKeySequence.ZoomOut)
        zoom_out_action.triggered.connect(self._on_zoom_out)
        view_menu.addAction(zoom_out_action)
        
        zoom_reset_action = QAction("Сбросить масштаб", self)
        zoom_reset_action.setShortcut("Ctrl+0")
        zoom_reset_action.triggered.connect(self._on_zoom_reset)
        view_menu.addAction(zoom_reset_action)
        
        view_menu.addSeparator()
        
        # Dark background toggle
        self.dark_bg_action = QAction("Тёмный фон", self)
        self.dark_bg_action.setCheckable(True)
        self.dark_bg_action.setChecked(True)
        self.dark_bg_action.triggered.connect(self._on_dark_background_toggled)
        view_menu.addAction(self.dark_bg_action)
        
        # Help menu
        help_menu = menubar.addMenu("Справка")
        
        about_action = QAction("О программе", self)
        about_action.triggered.connect(self._on_about)
        help_menu.addAction(about_action)
        
    def _apply_dark_theme(self):
        """Apply dark gray theme to the entire application."""
        dark_style = """
        QMainWindow {
            background-color: #2b2b2b;
        }
        QWidget {
            background-color: #2b2b2b;
            color: #d4d4d4;
        }
        QMenuBar {
            background-color: #2b2b2b;
            color: #d4d4d4;
        }
        QMenuBar::item:selected {
            background-color: #3c3c3c;
        }
        QMenu {
            background-color: #2b2b2b;
            color: #d4d4d4;
            border: 1px solid #3c3c3c;
        }
        QMenu::item:selected {
            background-color: #3c3c3c;
        }
        QStatusBar {
            background-color: #2b2b2b;
            color: #d4d4d4;
        }
        QFrame {
            background-color: #3c3c3c;
            color: #d4d4d4;
        }
        QLabel {
            background-color: transparent;
            color: #d4d4d4;
        }
        QPushButton {
            background-color: #3c3c3c;
            color: #d4d4d4;
            border: 2px solid #555555;
            padding: 5px 10px;
            border-radius: 4px;
            font-weight: bold;
        }
        QPushButton:hover {
            background-color: #4a4a4a;
            border: 2px solid #888888;
        }
        QPushButton:checked {
            background-color: #4a4a4a;
            border: 2px solid #0078d4;
        }
        QPushButton:pressed {
            background-color: #2a2a2a;
            border: 2px solid #00aaff;
        }
        QComboBox {
            background-color: #3c3c3c;
            color: #d4d4d4;
            border: 1px solid #555555;
            padding: 3px 5px;
            border-radius: 3px;
        }
        QComboBox:hover {
            border: 1px solid #666666;
        }
        QComboBox::drop-down {
            border: none;
        }
        QComboBox::down-arrow {
            image: none;
            border-left: 4px solid transparent;
            border-right: 4px solid transparent;
            border-top: 6px solid #888888;
            margin-right: 5px;
        }
        QCheckBox {
            background-color: transparent;
            color: #d4d4d4;
        }
        QCheckBox::indicator {
            background-color: #3c3c3c;
            border: 1px solid #555555;
            border-radius: 2px;
        }
        QCheckBox::indicator:checked {
            background-color: #0078d4;
            border: 1px solid #0078d4;
        }
        QScrollArea {
            background-color: #1e1e1e;
            border: none;
        }
        QScrollBar:vertical {
            background-color: #2b2b2b;
            width: 12px;
            border: none;
        }
        QScrollBar::handle:vertical {
            background-color: #555555;
            border-radius: 5px;
            min-height: 20px;
        }
        QScrollBar::handle:vertical:hover {
            background-color: #666666;
        }
        QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {
            height: 0px;
        }
        QScrollBar:horizontal {
            background-color: #2b2b2b;
            height: 12px;
            border: none;
        }
        QScrollBar::handle:horizontal {
            background-color: #555555;
            border-radius: 5px;
            min-width: 20px;
        }
        QScrollBar::handle:horizontal:hover {
            background-color: #666666;
        }
        QScrollBar::add-line:horizontal, QScrollBar::sub-line:horizontal {
            width: 0px;
        }
        """
        self.setStyleSheet(dark_style)
        
    def _set_mode(self, mode: str):
        """Set canvas mode and update button states."""
        # Update button states
        for btn in self.mode_group:
            btn.setAutoExclusive(False)
            btn.setChecked(False)
            btn.setAutoExclusive(True)
        
        # Set canvas mode
        self.canvas.set_mode(mode)
        
        # Update status
        mode_names = {
            PlanCanvas.MODE_SELECT: "Режим выбора/перемещения - кликните на объект для перемещения",
            PlanCanvas.MODE_WALL: "Режим стены - кликните и потяните для рисования линии",
            PlanCanvas.MODE_ROOM: "Режим комнаты - кликните и потяните для рисования прямоугольника",
            PlanCanvas.MODE_POLYGON: "Режим полигона - кликайте для добавления точек, Enter для завершения",
            PlanCanvas.MODE_EDIT_WALL: "Режим редактирования стен - кликните для выбора, перетащите для перемещения",
            PlanCanvas.MODE_EDIT_ROOM: "Режим редактирования комнат - кликните для выбора, перетащите для перемещения",
            PlanCanvas.MODE_AP: "Режим точек доступа - кликните для добавления",
            PlanCanvas.MODE_DELETE: "Режим удаления - кликните на объект для удаления",
            PlanCanvas.MODE_RULER: "Режим линейки - кликните и потяните для измерения"
        }
        self.statusBar().showMessage(mode_names.get(mode, ""))
        
    def _on_material_changed(self, material: str):
        """Handle material selection change."""
        self.canvas.set_material(material)
        
    def _on_calculate(self):
        """Handle calculate button click."""
        self.canvas.calculate_coverage()
        ap_count = len(self.canvas.access_points)
        wall_count = len(self.canvas.walls)
        room_count = len(self.canvas.rooms)
        self.statusBar().showMessage(f"Расчет завершен. Точек доступа: {ap_count}, Стен: {wall_count}, Комнат: {room_count}")
    
    def _on_visualize_rays(self):
        """Handle visualize rays button click."""
        self.canvas.visualize_rays(num_points=8)
        self.statusBar().showMessage("Визуализация путей распространения сигнала включена")
        
    def _on_clear(self):
        """Handle clear button click."""
        reply = QMessageBox.question(
            self, "Подтверждение",
            "Очистить все стены, комнаты и точки доступа?",
            QMessageBox.Yes | QMessageBox.No,
            QMessageBox.No
        )
        
        if reply == QMessageBox.Yes:
            self.canvas.clear_all()
            self.statusBar().showMessage("Все элементы удалены")
    
    def _on_zoom_in(self):
        """Zoom in."""
        self.canvas.zoom_in()
        self._update_toolbar_font()
        self.statusBar().showMessage(f"Масштаб: {self.canvas.zoom_factor * 100:.0f}%")
        
    def _on_zoom_out(self):
        """Zoom out."""
        self.canvas.zoom_out()
        self._update_toolbar_font()
        self.statusBar().showMessage(f"Масштаб: {self.canvas.zoom_factor * 100:.0f}%")
        
    def _on_zoom_reset(self):
        """Reset zoom to 100%."""
        self.canvas.zoom_reset()
        self._update_toolbar_font()
        self.statusBar().showMessage("Масштаб: 100%")
    
    def _update_toolbar_font(self):
        """Update button font sizes based on canvas zoom factor."""
        zoom = self.canvas.zoom_factor
        
        # Calculate dynamic font size (between 8 and 14 based on zoom)
        font_size = max(8, min(14, int(10 * zoom)))
        
        # Update mode buttons
        for btn in self.mode_group:
            font = QFont()
            font.setPointSize(font_size)
            btn.setFont(font)
        
        # Update calculate button
        calc_font = QFont()
        calc_font.setPointSize(max(8, min(12, int(10 * zoom))))
        calc_font.setBold(True)
        self.btn_calculate.setFont(calc_font)
        
        # Update other important buttons
        for btn in [self.btn_rays, self.btn_sinr, self.btn_3d, self.btn_advisor, 
                    self.btn_signal_meter, self.btn_clear]:
            font = QFont()
            font.setPointSize(max(8, min(11, int(9 * zoom))))
            font.setBold(True)
            btn.setFont(font)
        
        # Update section labels
        section_font = QFont()
        section_font.setPointSize(max(8, min(11, int(9 * zoom))))
        section_font.setBold(True)
        
        # Update labels
        if hasattr(self, '_section_labels'):
            for label in self._section_labels:
                label.setFont(section_font)
        
        # Dynamically adjust toolbar width based on zoom
        base_width = 230
        dynamic_width = int(base_width * (0.8 + 0.4 * zoom))
        dynamic_width = max(180, min(300, dynamic_width))
        
        # Update toolbar scroll area width
        if hasattr(self, 'toolbar_scroll'):
            self.toolbar_scroll.setFixedWidth(dynamic_width)
    
    def _on_resize_canvas(self):
        """Handle canvas resize button click."""
        width = self.width_spin.value()
        height = self.height_spin.value()
        self.canvas.resize(width, height)
        self.statusBar().showMessage(f"Размер холста: {width} x {height}")
    
    def resizeEvent(self, event):
        """Handle window resize event to adjust UI."""
        super().resizeEvent(event)
        # Update canvas size spinboxes with current canvas size
        if hasattr(self, 'width_spin') and hasattr(self, 'height_spin'):
            self.width_spin.blockSignals(True)
            self.height_spin.blockSignals(True)
            self.width_spin.setValue(self.canvas.width())
            self.height_spin.setValue(self.canvas.height())
            self.width_spin.blockSignals(False)
            self.height_spin.blockSignals(False)
        
    def _on_dark_background_changed(self, state):
        """Handle dark background checkbox."""
        self.canvas.set_dark_background(state == Qt.Checked)
        self.dark_bg_action.setChecked(state == Qt.Checked)
        
    def _on_dark_background_toggled(self, checked):
        """Handle dark background menu toggle."""
        self.canvas.set_dark_background(checked)
        self.chk_dark_bg.setChecked(checked)
        
    def _on_open_plan(self):
        """Handle open plan action."""
        filepath, _ = QFileDialog.getOpenFileName(
            self,
            "Выбрать план помещения",
            "",
            "Images (*.png *.jpg *.jpeg *.bmp)"
        )
        
        if filepath:
            if self.canvas.load_floor_plan(filepath):
                self.statusBar().showMessage(f"Загружено: {filepath}")
            else:
                QMessageBox.critical(
                    self,
                    "Ошибка",
                    "Не удалось загрузить изображение!"
                )
                
    def _on_about(self):
        """Show about dialog."""
        QMessageBox.about(
            self,
            "О программе",
            "Wi-Fi Планировщик Покрытия\n\n"
            "Приложение для проектирования\n"
            "Wi-Fi покрытия на Python с PyQt5.\n\n"
            "Функции:\n"
            "- Загрузка плана помещения\n"
            "- Рисование стен (линии)\n"
            "- Рисование комнат (прямоугольники)\n"
            "- Рисование полигонов (сложные формы)\n"
            "- Редактирование стен и комнат\n"
            "- Размещение точек доступа\n"
            "- Расчет тепловой карты покрытия\n"
            "- Учёт затухания сигнала в стенах\n"
            "- Масштабирование (колесо мыши)\n"
            "- Панорамирование (средняя кнопка)\n"
            "- Инструмент линейка\n"
            "- Тёмный фон"
        )
    
    def _on_new_project(self):
        """Create new project."""
        if self.project_modified:
            reply = QMessageBox.question(
                self, "Сохранить изменения?",
                "Сохранить изменения в текущем проекте?",
                QMessageBox.Save | QMessageBox.Discard | QMessageBox.Cancel
            )
            if reply == QMessageBox.Save:
                self._on_save_project()
            elif reply == QMessageBox.Cancel:
                return
        
        self.canvas.clear_all()
        self.current_project_file = None
        self.project_modified = False
        self._update_window_title()
        self.statusBar().showMessage("Создан новый проект")
        
    def _on_open_project(self):
        """Open existing project."""
        if self.project_modified:
            reply = QMessageBox.question(
                self, "Сохранить изменения?",
                "Сохранить изменения в текущем проекте?",
                QMessageBox.Save | QMessageBox.Discard | QMessageBox.Cancel
            )
            if reply == QMessageBox.Save:
                self._on_save_project()
            elif reply == QMessageBox.Cancel:
                return
        
        filepath, _ = QFileDialog.getOpenFileName(
            self,
            "Открыть проект",
            "",
            "Wi-Fi Planner Project (*.wfp)"
        )
        
        if filepath:
            if self.canvas.load_project(filepath):
                self.current_project_file = filepath
                self.project_modified = False
                self._update_window_title()
                self.statusBar().showMessage(f"Проект загружен: {filepath}")
            else:
                QMessageBox.critical(
                    self,
                    "Ошибка",
                    "Не удалось загрузить проект!"
                )
                
    def _on_save_project(self):
        """Save current project."""
        if self.current_project_file is None:
            self._on_save_project_as()
        else:
            if self.canvas.save_project(self.current_project_file):
                self.project_modified = False
                self._update_window_title()
                self.statusBar().showMessage(f"Проект сохранен: {self.current_project_file}")
            else:
                QMessageBox.critical(
                    self,
                    "Ошибка",
                    "Не удалось сохранить проект!"
                )
                
    def _on_save_project_as(self):
        """Save project with new name."""
        filepath, _ = QFileDialog.getSaveFileName(
            self,
            "Сохранить проект как",
            "",
            "Wi-Fi Planner Project (*.wfp)"
        )
        
        if filepath:
            # Add extension if not present
            if not filepath.endswith('.wfp'):
                filepath += '.wfp'
            
            if self.canvas.save_project(filepath):
                self.current_project_file = filepath
                self.project_modified = False
                self._update_window_title()
                self.statusBar().showMessage(f"Проект сохранен: {filepath}")
            else:
                QMessageBox.critical(
                    self,
                    "Ошибка",
                    "Не удалось сохранить проект!"
                )
    
    def _on_toggle_grid(self, checked):
        """Toggle grid visibility."""
        self.canvas.set_grid_visible(checked)
        
    def _on_toggle_snap(self, checked):
        """Toggle snap to grid."""
        self.canvas.set_snap_to_grid(checked)
        
    def _update_window_title(self):
        """Update window title with project info."""
        title = "Wi-Fi Планировщик Покрытия"
        
        if self.current_project_file:
            filename = os.path.basename(self.current_project_file)
            title = f"{filename} - {title}"
        
        if self.project_modified:
            title = "* " + title
            
        self.setWindowTitle(title)
        
    def _load_default_project(self):
        """Load default sample project."""
        # Check for babaxa project in app directory (as demo project)
        app_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        
        # First try projects folder
        projects_dir = os.path.join(app_dir, "projects")
        babaxa_project = os.path.join(projects_dir, "babaxa.wfp")
        default_project = os.path.join(projects_dir, "default.wfp")
        
        if os.path.exists(babaxa_project):
            if self.canvas.load_project(babaxa_project):
                self.current_project_file = babaxa_project
                self.project_modified = False
                self._update_window_title()
                self.statusBar().showMessage("Загружен пример проекта")
                
                # Auto-calculate coverage for demo project
                if self.canvas.access_points:
                    self.canvas.calculate_coverage()
                    self.statusBar().showMessage("Загружен пример проекта - покрытие рассчитано")
                
                # Sync UI with loaded frequency band
                self._sync_band_combo()
                return
        
        # Fallback to default.wfp 
        if os.path.exists(default_project):
            if self.canvas.load_project(default_project):
                self.current_project_file = default_project
                self.project_modified = False
                self._update_window_title()
                self.statusBar().showMessage("Загружен пример проекта")
                
                # Auto-calculate coverage for demo project
                if self.canvas.access_points:
                    self.canvas.calculate_coverage()
                    self.statusBar().showMessage("Загружен пример проекта - покрытие рассчитано")
                
                # Sync UI with loaded frequency band
                self._sync_band_combo()
                return
        
        # Also check root directory (for backward compatibility)
        babaxa_project = os.path.join(app_dir, "babaxa.wfp")
        default_project = os.path.join(app_dir, "default.wfp")
        
        if os.path.exists(babaxa_project):
            if self.canvas.load_project(babaxa_project):
                self.current_project_file = babaxa_project
                self.project_modified = False
                self._update_window_title()
                self.statusBar().showMessage("Загружен пример проекта")
                if self.canvas.access_points:
                    self.canvas.calculate_coverage()
                self._sync_band_combo()
                return
        
        if os.path.exists(default_project):
            if self.canvas.load_project(default_project):
                self.current_project_file = default_project
                self.project_modified = False
                self._update_window_title()
                self.statusBar().showMessage("Загружен пример проекта")
                if self.canvas.access_points:
                    self.canvas.calculate_coverage()
                self._sync_band_combo()
                return
        
        # If no default project, set canvas to reasonable default size
        self.canvas.resize(2400, 2400)
        
    def _on_undo(self):
        """Handle undo action."""
        self.canvas.undo()
        self.statusBar().showMessage("Отменено")
        
    def _on_redo(self):
        """Handle redo action."""
        self.canvas.redo()
        self.statusBar().showMessage("Повторено")
        
    def _on_project_modified(self):
        """Handle project modification."""
        if not self.project_modified:
            self.project_modified = True
            self._update_window_title()
            
    def closeEvent(self, event):
        """Handle window close event."""
        if self.project_modified:
            reply = QMessageBox.question(
                self, "Сохранить изменения?",
                "Сохранить изменения перед выходом?",
                QMessageBox.Save | QMessageBox.Discard | QMessageBox.Cancel
            )
            if reply == QMessageBox.Save:
                self._on_save_project()
                event.accept()
            elif reply == QMessageBox.Discard:
                event.accept()
            else:
                event.ignore()
        else:
            event.accept()
    
    # ============== Access Point Methods ==============
    
    def _load_ap_models(self):
        """Load access point models from database."""
        try:
            app_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
            db_path = os.path.join(app_dir, "core", "access_points_db.json")
            
            if os.path.exists(db_path):
                with open(db_path, 'r', encoding='utf-8') as f:
                    db = json.load(f)
                
                self.ap_models = []
                for ap_data in db.get('access_points', []):
                    model = AccessPointModel(
                        model_name=ap_data.get('model_name', 'Unknown'),
                        manufacturer=ap_data.get('manufacturer', 'Generic'),
                        bands=ap_data.get('bands', ['2.4GHz', '5GHz']),
                        ap_type=ap_data.get('type', 'Indoor'),
                        max_power=ap_data.get('max_power', 20.0),
                        antenna_gain=ap_data.get('antenna_gain', 3.0)
                    )
                    self.ap_models.append(model)
                    
                    # Add to combo box with manufacturer prefix
                    display_name = f"{model.manufacturer} {model.model_name}"
                    self.ap_model_combo.addItem(display_name)
            else:
                self.ap_models = [DEFAULT_AP_MODEL]
                self.ap_model_combo.addItem("Generic AP")
        except Exception as e:
            print(f"Error loading AP models: {e}")
            self.ap_models = [DEFAULT_AP_MODEL]
            self.ap_model_combo.addItem("Generic AP")
    
    def _on_ap_model_changed(self, index):
        """Handle access point model selection change."""
        if 0 <= index < len(self.ap_models):
            model = self.ap_models[index]
            
            # Update info label
            bands_str = "/".join(model.bands)
            info = f"{model.ap_type} | {bands_str} | {model.max_power} dBm"
            self.ap_info_label.setText(info)
            
            # Update power spin to model max
            self.power_spin.setValue(int(model.max_power))
            
            # Update band combo based on model capabilities
            current_band = self.band_combo.currentText()
            self.band_combo.clear()
            
            if "2.4GHz" in model.bands:
                self.band_combo.addItem("2.4 ГГц", "2.4GHz")
            if "5GHz" in model.bands:
                self.band_combo.addItem("5 ГГц", "5GHz")
            
            # Restore selection if possible
            if current_band == "2.4 ГГц" and "2.4GHz" in model.bands:
                self.band_combo.setCurrentText("2.4 ГГц")
            elif current_band == "5 ГГц" and "5GHz" in model.bands:
                self.band_combo.setCurrentText("5 ГГц")
            
            # Update canvas AP settings
            self.canvas.set_ap_model(model)
            self._on_band_changed(self.band_combo.currentIndex())
    
    def _on_band_changed(self, index):
        """Handle frequency band selection change."""
        band = self.band_combo.currentData()
        if band:
            # Update channel combo
            self.channel_combo.blockSignals(True)
            self.channel_combo.clear()
            self.channel_combo.addItem("Авто", 0)
            
            if band == "2.4GHz":
                self._populate_24g_channels()
            else:
                self._populate_5g_channels()
            
            self.channel_combo.blockSignals(False)
            
            # Update canvas
            self.canvas.set_frequency_band(band)
    
    def _on_channel_changed(self, index):
        """Handle channel selection change."""
        channel = self.channel_combo.currentData()
        self.canvas.set_ap_channel(channel)
    
    def _on_power_changed(self, value):
        """Handle power level change."""
        self.canvas.set_ap_power(value)
    
    def _populate_24g_channels(self):
        """Populate 2.4GHz channels."""
        channels_24g = [1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13]
        for ch in channels_24g:
            self.channel_combo.addItem(f"CH {ch}", ch)
    
    def _populate_5g_channels(self):
        """Populate 5GHz channels."""
        channels_5g = [36, 40, 44, 48, 52, 56, 60, 64, 100, 104, 108, 112, 
                      116, 120, 124, 128, 132, 136, 140, 144, 149, 153, 157, 161, 165]
        for ch in channels_5g:
            self.channel_combo.addItem(f"CH {ch}", ch)
    
    def _sync_band_combo(self):
        """Sync band combo with loaded frequency band from canvas."""
        loaded_band = getattr(self.canvas, 'current_frequency_band', '2.4GHz')
        self.band_combo.blockSignals(True)
        if loaded_band == "5GHz":
            self.band_combo.setCurrentText("5 ГГц")
        else:
            self.band_combo.setCurrentText("2.4 ГГц")
        self.band_combo.blockSignals(False)
    
    def _on_signal_meter_mode(self, checked):
        """Handle signal meter mode toggle."""
        if checked:
            self.canvas.set_signal_meter_mode(True)
            self.statusBar().showMessage("Режим измерителя сигнала - наведите курсор на схему")
        else:
            self.canvas.set_signal_meter_mode(False)
            self.statusBar().showMessage("Готов")
    
    def _on_sinr_coverage(self):
        """Handle SINR coverage button click."""
        try:
            from core.sinr import calculate_sinr_map
            import numpy as np
            
            if not self.canvas.access_points:
                QMessageBox.warning(self, "Предупреждение", "Нет точек доступа для расчёта!")
                return
            
            # Get canvas dimensions
            width = self.canvas.width()
            height = self.canvas.height()
            step = 20
            
            # Calculate SINR map
            sinr_map, signal_map, x_coords, y_coords = calculate_sinr_map(
                self.canvas.access_points,
                self.canvas.walls,
                width, height,
                step,
                self.canvas.pixels_per_meter
            )
            
            # Show visualization
            from core.visualization import plot_sinr_map
            fig = plot_sinr_map(
                sinr_map, x_coords, y_coords,
                walls=self.canvas.walls,
                access_points=self.canvas.access_points,
                title="SINR Coverage Map",
                save_path="sinr_map.png"
            )
            
            import matplotlib.pyplot as plt
            plt.show()
            
            self.statusBar().showMessage("SINR карта построена")
            
        except Exception as e:
            QMessageBox.critical(self, "Ошибка", f"Не удалось построить SINR карту: {e}")
    
    def _on_3d_visualization(self):
        """Handle 3D visualization button click."""
        try:
            from core.visualization import plot_3d_coverage
            from core.calculator import calculate_heatmap
            import numpy as np
            
            if not self.canvas.access_points:
                QMessageBox.warning(self, "Предупреждение", "Нет точек доступа для визуализации!")
                return
            
            # Get canvas dimensions
            width = self.canvas.width()
            height = self.canvas.height()
            step = 25
            
            # Calculate heatmap
            heatmap, x_coords, y_coords = calculate_heatmap(
                self.canvas.access_points,
                self.canvas.walls,
                width, height,
                step,
                self.canvas.pixels_per_meter
            )
            
            # Show 3D visualization
            fig = plot_3d_coverage(
                heatmap, x_coords, y_coords,
                title="3D Wi-Fi Coverage",
                save_path="demo_3d_coverage.png"
            )
            
            import matplotlib.pyplot as plt
            plt.show()
            
            self.statusBar().showMessage("3D визуализация открыта")
            
        except Exception as e:
            QMessageBox.critical(self, "Ошибка", f"Не удалось построить 3D визуализацию: {e}")
    
    def _on_advisor(self):
        """Handle Advisor button click."""
        try:
            from core.advisor import AccessPointAdvisor
            from core.models import AccessPoint
            
            # Get canvas dimensions
            width = self.canvas.width()
            height = self.canvas.height()
            
            # Create advisor
            advisor = AccessPointAdvisor(
                width, height,
                self.canvas.walls,
                self.canvas.pixels_per_meter
            )
            
            # Get recommendations
            recommended_aps = advisor.recommend_placement(
                target_coverage=95.0,
                min_signal=-70.0,
                frequency_band=self.canvas.current_frequency_band,
                power=self.power_spin.value()
            )
            
            # Ask user to confirm
            reply = QMessageBox.question(
                self, "Advisor",
                f"Рекомендуется разместить {len(recommended_aps)} точек доступа.\n\n"
                f"Добавить их на план?",
                QMessageBox.Yes | QMessageBox.No,
                QMessageBox.Yes
            )
            
            if reply == QMessageBox.Yes:
                # Add recommended APs
                for ap in recommended_aps:
                    self.canvas.access_points.append(ap)
                
                # Update canvas
                self.canvas.aps_changed.emit(self.canvas.access_points)
                self.canvas.calculate_coverage()
                
                self.statusBar().showMessage(f"Добавлено {len(recommended_aps)} точек доступа")
            
        except Exception as e:
            QMessageBox.critical(self, "Ошибка", f"Advisor не работает: {e}")
    
    def _on_import_measurements(self):
        """Handle import measurements button click."""
        try:
            from core.calibration import MeasurementImporter, get_calibration
            
            # Open file dialog
            filepath, _ = QFileDialog.getOpenFileName(
                self,
                "Импорт замеров",
                "",
                "CSV Files (*.csv);;All Files (*)"
            )
            
            if not filepath:
                return
            
            # Import measurements
            measurements = MeasurementImporter.import_csv(filepath)
            
            if not measurements:
                QMessageBox.warning(self, "Ошибка", "Не удалось загрузить замеры из файла!")
                return
            
            # Add to calibration
            calib = get_calibration()
            for x, y, signal in measurements:
                calib.add_measurement(x, y, signal)
            
            self.calib_status_label.setText(f"Загружено: {len(measurements)} точек")
            self.statusBar().showMessage(f"Импортировано {len(measurements)} замеров")
            
        except Exception as e:
            QMessageBox.critical(self, "Ошибка", f"Не удалось импортировать замеры: {e}")
    
    def _on_calibrate(self):
        """Handle calibrate button click."""
        try:
            from core.calibration import get_calibration
            
            if not self.canvas.access_points:
                QMessageBox.warning(self, "Предупреждение", "Нет точек доступа для калибровки!")
                return
            
            calib = get_calibration()
            
            if len(calib.points) < 3:
                QMessageBox.warning(
                    self, "Предупреждение",
                    "Нужно минимум 3 точки для калибровки!"
                )
                return
            
            # Run calibration
            calib.calibrate(
                self.canvas.access_points,
                self.canvas.walls,
                self.canvas.pixels_per_meter
            )
            
            # Get statistics
            stats = calib.get_statistics()
            
            # Show results
            msg = f"""Калибровка выполнена!

Точек: {stats['num_points']}
Средняя ошибка: {stats['mean_error']:.1f} dB
СКО ошибки: {stats['std_error']:.1f} dB
Макс. ошибка: {stats['max_error']:.1f} dB
Коррекция: {stats['offset_db']:.1f} dB"""
            
            QMessageBox.information(self, "Калибровка", msg)
            
            self.calib_status_label.setText(
                f"Калибровка: {stats['num_points']} точек, корр. {stats['offset_db']:.1f} dB"
            )
            self.statusBar().showMessage(f"Калибровка: средняя ошибка {stats['mean_error']:.1f} dB")
            
        except Exception as e:
            QMessageBox.critical(self, "Ошибка", f"Калибровка не удалась: {e}")
    
    def _on_add_measure_mode(self, checked):
        """Handle add measurement point mode toggle."""
        if checked:
            self.canvas.set_mode(PlanCanvas.MODE_MEASURE)
            self.canvas.set_measure_callback(self._on_canvas_measure_clicked)
            self.statusBar().showMessage("Режим замера - кликните на точку для измерения")
        else:
            self.canvas.set_measure_callback(None)
            self.statusBar().showMessage("Готов")
    
    def _on_canvas_measure_clicked(self, x, y):
        """Handle click on canvas in measure mode."""
        try:
            from core.calibration import get_calibration
            
            # Get signal at this position (if APs exist)
            signal = self.canvas._calculate_signal_at_position(x, y)
            
            # Update the input fields
            self.measure_x.setValue(int(x))
            self.measure_y.setValue(int(y))
            
            # Show signal if APs exist
            if self.canvas.access_points:
                self.measure_signal.setValue(int(signal))
                self.statusBar().showMessage(f"Клик: ({x}, {y}) = {signal:.0f} dBm")
                
                # Auto-add to calibration
                calib = get_calibration()
                calib.add_measurement(x, y, signal)
                self.calib_status_label.setText(f"Точек: {len(calib.points)}")
            else:
                self.statusBar().showMessage(f"Клик: ({x}, {y}) - добавьте точки доступа для расчёта")
            
        except Exception as e:
            print(f"Measure click error: {e}")
    
    # ============== Interference Methods ==============
    
    def _on_interference_mode(self, checked):
        """Handle interference mode toggle."""
        if checked:
            self.statusBar().showMessage("Режим помех - выберите источник из меню")
        else:
            self.statusBar().showMessage("Готов")
    
    def _on_add_interference_source(self):
        """Handle add interference source button click - shows menu."""
        from PyQt5.QtWidgets import QMenu
        
        menu = QMenu(self)
        menu.setStyleSheet("""
            QMenu {
                background-color: #2b2b2b;
                color: #d4d4d4;
                border: 1px solid #3c3c3c;
            }
            QMenu::item:selected {
                background-color: #3c3c3c;
            }
        """)
        
        # Add interference source options
        menu.addAction("📶 Соседний роутер (Wi-Fi)").triggered.connect(lambda: self._add_interference_source("neighbor_wifi"))
        menu.addAction("🍳 Микроволновка").triggered.connect(lambda: self._add_interference_source("microwave"))
        menu.addAction("📱 Bluetooth устройство").triggered.connect(lambda: self._add_interference_source("bluetooth"))
        menu.addAction("📞 Беспроводной телефон (DECT)").triggered.connect(lambda: self._add_interference_source("dect"))
        menu.addAction("👶 Радионяня").triggered.connect(lambda: self._add_interference_source("baby_monitor"))
        menu.addAction("🏭 Промышленное оборудование").triggered.connect(lambda: self._add_interference_source("industrial"))
        menu.addAction("🔌 Высоковольтная линия").triggered.connect(lambda: self._add_interference_source("power_line"))
        menu.addAction("🏥 Медицинское оборудование").triggered.connect(lambda: self._add_interference_source("medical"))
        
        menu.exec_(self.btn_add_interference.mapToGlobal(self.btn_add_interference.rect().bottomLeft()))
    
    def _add_interference_source(self, source_type):
        """Add an interference source to the canvas."""
        from core.models import InterferenceSource
        
        # Get interference type info
        from core.models import INTERFERENCE_TYPES
        info = INTERFERENCE_TYPES.get(source_type, {
            "name": "Источник", "power_dbm": -70, "band": "2.4GHz"
        })
        
        # For now, add at center of canvas
        x = self.canvas.width() // 2
        y = self.canvas.height() // 2
        
        # Create InterferenceSource object
        source = InterferenceSource.create(source_type, x, y)
        
        # Initialize interference sources list if not exists
        if not hasattr(self.canvas, 'interference_sources'):
            self.canvas.interference_sources = []
        
        # Add the source
        self.canvas.interference_sources.append(source)
        
        # Update status
        self.interference_status_label.setText(f"Помехи: {len(self.canvas.interference_sources)} источников")
        self.statusBar().showMessage(f"Добавлен источник: {source.name}")
        
        # Redraw canvas
        self.canvas.update()
        
        # Recalculate coverage with interference
        self.canvas.calculate_coverage()
        
        from PyQt5.QtWidgets import QMessageBox
        QMessageBox.information(
            self, "Источник помех",
            f"Добавлен источник: {source.name}\n"
            f"Мощность: {source.power_dbm} dBm\n"
            f"Диапазон: {source.band}\n"
            f"Рабочий цикл: {int(source.duty_cycle * 100)}%\n\n"
            f"Покрытие пересчитано с учётом помех!"
        )

    def _on_add_measure_point(self):
        """Handle add measurement point button click."""
        try:
            from core.calibration import get_calibration
            
            x = self.measure_x.value()
            y = self.measure_y.value()
            signal = self.measure_signal.value()
            
            calib = get_calibration()
            calib.add_measurement(x, y, signal)
            
            self.calib_status_label.setText(f"Точек: {len(calib.points)}")
            self.statusBar().showMessage(f"Добавлена точка ({x}, {y}) = {signal} dBm")
            
        except Exception as e:
            QMessageBox.critical(self, "Ошибка", f"Не удалось добавить точку: {e}")
