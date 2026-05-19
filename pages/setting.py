import os
from PyQt5.QtWidgets import *
from PyQt5.QtCore import *
from PyQt5.QtGui import *
from .setting_logic import SettingLogic

class SettingPage(QWidget):
    def __init__(self, main_window):
        super().__init__()
        self.main_window = main_window
        self.init_ui()
        self.logic = SettingLogic(self)
        self.init_logic_connections()
        self.logic.load_settings()
        self.handle_fov_ui_state()

        self.time_auto_sync.timeChanged.connect(self.logic.check_auto_power_schedule)
        self.check_auto_power.stateChanged.connect(self.logic.check_auto_power_schedule)

    def get_common_style(self, widget_type):
        styles = {
            "spin": "QSpinBox, QDoubleSpinBox { background: rgba(0,0,0,120); color: white; border: 1px solid rgba(255,255,255,30); border-radius: 8px; padding: 10px; font-weight: bold; min-width: 120px; font-size: 18px; }",
            "time": "QTimeEdit, QDateTimeEdit { background: rgba(0,0,0,100); color: white; border: 1px solid #ff9f43; padding: 10px; border-radius: 8px; font-weight: bold; min-width: 120px; font-size: 18px; }",
            "date": "QDateEdit { background: rgba(0,0,0,120); color: white; border: 1px solid rgba(255,255,255,30); padding: 10px; border-radius: 8px; font-size: 18px; min-width: 150px; }",
            "combo": """
                    QComboBox { 
                        background: rgba(0,0,0,120); 
                        color: white; 
                        padding: 10px; sys
                        border: 1px solid rgba(255,255,255,30); 
                        border-radius: 8px; 
                        font-size: 18px; 
                    }
                    QComboBox::drop-down { border: none; }
                    QComboBox QAbstractItemView {
                        background: #2c3e50;
                        color: white;
                        selection-background-color: #ff9f43;
                        outline: none;
                    }
                """,
            "input": "QLineEdit { background: rgba(0,0,0,120); color: white; padding: 12px; border: 1px solid rgba(255,255,255,30); border-radius: 8px; font-size: 18px; }",
            "toggle": "QCheckBox { color: white; font-weight: bold; spacing: 15px; font-size: 18px; } QCheckBox::indicator { width: 65px; height: 35px; } QCheckBox::indicator:unchecked { image: url(assets/toggle/off-button.png); } QCheckBox::indicator:checked { image: url(assets/toggle/on-button.png); }",
            "slider": "QSlider::groove:horizontal { height: 10px; background: rgba(255,255,255,20); border-radius: 5px; } QSlider::handle:horizontal { background: #ff9f43; width: 22px; height: 22px; margin: -6px 0; border-radius: 11px; }"
        }
        return styles.get(widget_type, "")

    def init_ui(self):
        self.outer_layout = QVBoxLayout(self)
        self.scroll = QScrollArea()
        self.scroll.setWidgetResizable(True)
        self.scroll.setStyleSheet("QScrollArea { border: none; background: transparent; }")
        
        self.scroll_content = QWidget()
        self.scroll_content.setStyleSheet("background: transparent;")
        self.main_layout = QVBoxLayout(self.scroll_content)
        self.main_layout.setContentsMargins(50, 30, 50, 30)
        self.main_layout.setSpacing(25)

        header = QLabel("SYSTEM SETTINGS")
        header.setStyleSheet("font-size: 36px; font-weight: 800; color: white; margin-bottom: 10px;")
        self.main_layout.addWidget(header)

        label_style = "color: white; font-size: 18px; font-weight: 500;"

        # --- SECTION 1: ATTENDANCE SETTINGS ---
        group_time = self.create_group_box("Attendance Configuration")
        v_lay_time = QVBoxLayout(group_time)
        v_lay_time.setSpacing(15)
        
        grid_t = QGridLayout()
        grid_t.setSpacing(15)
        self.time_in_start, self.time_in_end = QTimeEdit(QTime(8,0)), QTimeEdit(QTime(10,0))
        self.time_out_start, self.time_out_end = QTimeEdit(QTime(15,0)), QTimeEdit(QTime(18,0))
        
        self.spin_interval = QSpinBox()
        self.spin_interval.setRange(5, 3600); self.spin_interval.setValue(30)
        self.spin_interval.setSuffix(" Sec"); self.spin_interval.setStyleSheet(self.get_common_style("spin"))
        
        times = [("Clock-In Range:", self.time_in_start, self.time_in_end, 0), 
                 ("Clock-Out Range:", self.time_out_start, self.time_out_end, 1)]
        
        for label, start, end, row in times:
            grid_t.addWidget(QLabel(label, styleSheet=label_style), row, 0)
            grid_t.addWidget(start, row, 1)
            grid_t.addWidget(QLabel("s/d", styleSheet="color: #ff9f43; font-weight: bold; font-size: 18px;"), row, 2)
            grid_t.addWidget(end, row, 3)
            for w in [start, end]: 
                w.setStyleSheet(self.get_common_style("time"))
                w.setCursor(Qt.PointingHandCursor)

        grid_t.addWidget(QLabel("Attendance Interval:", styleSheet=label_style), 2, 0)
        grid_t.addWidget(self.spin_interval, 2, 1)
        v_lay_time.addLayout(grid_t)

        foot_lay = QHBoxLayout()
        self.toggle_realtime = QCheckBox(" Real-time Attendance")
        self.check_auto_power = QCheckBox(" Auto Camera Power")
        self.check_auto_power.setObjectName("check_auto_power") # Opsional untuk debugging
        for t in [self.toggle_realtime, self.check_auto_power]:
            t.setStyleSheet(self.get_common_style("toggle"))
            t.setCursor(Qt.PointingHandCursor)
            foot_lay.addWidget(t)
        
        foot_lay.addStretch()
        self.btn_save_time = self.create_action_btn("SAVE ATTENDANCE SETTINGS", "#f39c12", "#e67e22")
        foot_lay.addWidget(self.btn_save_time)
        v_lay_time.addLayout(foot_lay)
        self.main_layout.addWidget(group_time)

        # --- SECTION 2: DATA MANAGEMENT & SYNC ---
        group_data = self.create_group_box("Data Management & Sync")
        v_lay_data = QVBoxLayout(group_data)
        
        data_grid = QGridLayout()
        data_grid.setSpacing(15)
        
        self.time_auto_sync = QTimeEdit(QTime(23, 59))
        self.time_auto_sync.setStyleSheet(self.get_common_style("time"))
        
        # Variabel Tanggal Clear (Hanya UI Date)
        self.date_clear_var = QDateEdit(QDate.currentDate())
        self.date_clear_var.setCalendarPopup(True)
        self.date_clear_var.setStyleSheet(self.get_common_style("date"))
        
        data_grid.addWidget(QLabel("Auto Store:", styleSheet=label_style), 0, 0)
        data_grid.addWidget(self.time_auto_sync, 0, 1)
        data_grid.addWidget(QLabel("(Trigger DB Storage)", styleSheet="color: #ff9f43; font-size: 14px;"), 0, 2)
        
        data_grid.addWidget(QLabel("Clear Data Date:", styleSheet=label_style), 1, 0)
        data_grid.addWidget(self.date_clear_var, 1, 1)
        data_grid.addWidget(QLabel("(Variable for data clearing)", styleSheet="color: #ff9f43; font-size: 14px;"), 1, 2)
        
        v_lay_data.addLayout(data_grid)
        
        data_btn_lay = QHBoxLayout()
        data_btn_lay.addStretch()
        self.btn_save_data = self.create_action_btn("SAVE SYNC SETTINGS", "#f39c12", "#e67e22")
        data_btn_lay.addWidget(self.btn_save_data)
        v_lay_data.addLayout(data_btn_lay)
        self.main_layout.addWidget(group_data)

        group_cam = self.create_group_box("Camera Settings")
        cam_grid = QGridLayout(group_cam)
        cam_grid.setSpacing(15)

        def create_cam_row(prefix, row):
            combo = QComboBox(); combo.setStyleSheet(self.get_common_style("combo"))
            combo.setCursor(Qt.PointingHandCursor)
            fv, fh = QCheckBox("Flip V"), QCheckBox("Flip H")
            en_fov = QCheckBox("FOV")
            for c in [fv, fh, en_fov]: 
                c.setStyleSheet("color: white; font-size: 16px; font-weight: bold;")
                c.setCursor(Qt.PointingHandCursor)
            
            sld = QSlider(Qt.Horizontal); sld.setRange(65, 90); sld.setValue(90)
            sld.setStyleSheet(self.get_common_style("slider"))
            lbl_v = QLabel("90°", styleSheet="color: white; font-weight: bold; min-width: 45px; font-size: 18px;")
            
            cam_grid.addWidget(QLabel(f"Cam {prefix}:", styleSheet=label_style), row, 0)
            cam_grid.addWidget(combo, row, 1)
            cam_grid.addWidget(fv, row, 2)
            cam_grid.addWidget(fh, row, 3)
            
            fov_box = QHBoxLayout()
            fov_box.addWidget(en_fov); fov_box.addWidget(sld); fov_box.addWidget(lbl_v)
            cam_grid.addLayout(fov_box, row+1, 0, 1, 4)
            return combo, fv, fh, en_fov, sld, lbl_v

        self.combo_in, self.check_flip_h_in, self.check_flip_v_in, self.check_fov_in, self.slider_fov_in, self.lbl_fov_in_val = create_cam_row("IN", 0)
        self.combo_out, self.check_flip_h_out, self.check_flip_v_out, self.check_fov_out, self.slider_fov_out, self.lbl_fov_out_val = create_cam_row("OUT", 2)

        self.spin_confidence = QDoubleSpinBox()
        self.spin_confidence.setRange(0.1, 0.99); self.spin_confidence.setValue(0.5)
        self.spin_confidence.setSingleStep(0.01); self.spin_confidence.setStyleSheet(self.get_common_style("spin"))
        cam_grid.addWidget(QLabel("Confidence Threshold:", styleSheet=label_style), 4, 0)
        cam_grid.addWidget(self.spin_confidence, 4, 1)
        
        self.btn_save_cam = self.create_action_btn("APPLY CAMERA SETTINGS", "#f39c12", "#e67e22")
        cam_grid.addWidget(self.btn_save_cam, 5, 3)
        self.main_layout.addWidget(group_cam)

        # --- SECTION 4: LOCATION ---
        group_loc = self.create_group_box("Office Location")
        loc_grid = QGridLayout(group_loc)
        loc_grid.setSpacing(15)
        
        self.edit_location_name = QLineEdit(); self.edit_location_name.setPlaceholderText("Office Name...")
        self.edit_latitude = QLineEdit(); self.edit_longitude = QLineEdit()
        inputs = [("Location:", self.edit_location_name, 0, 0, 1, 3), ("Lat:", self.edit_latitude, 1, 0, 1, 1), ("Long:", self.edit_longitude, 1, 2, 1, 1)]
        for lbl, edit, r, c, rs, cs in inputs:
            edit.setStyleSheet(self.get_common_style("input"))
            loc_grid.addWidget(QLabel(lbl, styleSheet=label_style), r, c)
            loc_grid.addWidget(edit, r, c+1, rs, cs)

        self.btn_save_loc = self.create_action_btn("SAVE LOCATION", "#f39c12", "#e67e22")
        loc_grid.addWidget(self.btn_save_loc, 2, 3)
        self.main_layout.addWidget(group_loc)

        self.main_layout.addStretch()
        self.scroll.setWidget(self.scroll_content)
        self.outer_layout.addWidget(self.scroll)

    def init_logic_connections(self):
        self.btn_save_time.clicked.connect(self.logic.save_time_settings)
        self.btn_save_data.clicked.connect(self.logic.save_data_settings)
        self.btn_save_cam.clicked.connect(self.logic.save_camera_settings)
        self.btn_save_loc.clicked.connect(self.logic.save_location_settings)
        
        self.slider_fov_in.valueChanged.connect(lambda v: self.lbl_fov_in_val.setText(f"{v}°"))
        self.slider_fov_out.valueChanged.connect(lambda v: self.lbl_fov_out_val.setText(f"{v}°"))
        self.check_fov_in.toggled.connect(self.handle_fov_ui_state)
        self.check_fov_out.toggled.connect(self.handle_fov_ui_state)
        self.toggle_realtime.toggled.connect(self.logic.handle_realtime_ui_state)

    def handle_fov_ui_state(self):
        for chk, sld, lbl in [(self.check_fov_in, self.slider_fov_in, self.lbl_fov_in_val), (self.check_fov_out, self.slider_fov_out, self.lbl_fov_out_val)]:
            state = chk.isChecked()
            sld.setEnabled(state); lbl.setEnabled(state)

    def create_group_box(self, title):
        group = QGroupBox(title)
        group.setStyleSheet("QGroupBox { color: #ff9f43; font-weight: bold; font-size: 20px; border: 1px solid rgba(255,255,255,20); margin-top: 25px; padding-top: 20px; }")
        return group

    def create_action_btn(self, text, color, h_color):
        btn = QPushButton(text); btn.setCursor(Qt.PointingHandCursor)
        btn.setFixedHeight(50); btn.setMinimumWidth(250)
        btn.setStyleSheet(f"QPushButton {{ background-color: {color}; color: white; font-weight: bold; border-radius: 10px; font-size: 14px; padding: 0 15px; }} QPushButton:hover {{ background-color: {h_color}; }}")
        return btn

    def refresh_cameras(self):
        self.logic.load_available_cameras()
        if hasattr(self.main_window, 'update_camera_status_labels'):
            self.main_window.update_camera_status_labels()