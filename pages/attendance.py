import cv2, datetime, numpy as np
from PyQt5.QtWidgets import *
from PyQt5.QtCore import *
from PyQt5.QtGui import *
from core.camera_thread import CameraThread
from core.face_detection import FaceEngine
from controller.server_controller import ServerController
from controller.attendance_controller import AttendanceController
from components.sidebar import Sidebar
from .attendance_logic import AttendanceLogic 
from .employee import EmployeePage 
from .history import HistoryPage 
from .setting import SettingPage 
from .photo import CameraApp
from utils.ui_helper import StyleScaler

class AttendancePages(QMainWindow):
    def __init__(self):
        super().__init__()
        self.init_core()
        self.init_ui()
        self.init_signals()
        self.setMinimumSize(1024, 600) 
        self.showMaximized() 
        QTimer.singleShot(100, self.apply_responsive_styles)

    def init_core(self):
        self.server_controller = ServerController()
        self.engine = FaceEngine(self.server_controller)
        self.attendance_controller = AttendanceController()
        self.last_seen_id, self.last_seen_time = None, datetime.datetime(2000, 1, 1)
        self.logic = AttendanceLogic(self)
        self.thread_in = CameraThread(engine=self.engine)
        self.thread_out = CameraThread(engine=self.engine)
        self.current_locked_conf = 0
        self.stop_all_cameras = self.stop_all_active_cameras

    def init_ui(self):
        self.setWindowTitle("Attendance System - PT. Surya Sarana Dinamika")
        self.gradient_css = "background-color: qlineargradient(spread:pad, x1:1, y1:0, x2:0, y2:0, stop:0 #f97316, stop:1 #b91c1c);"
        
        self.bg_container = QWidget()
        self.bg_container.setObjectName("BgContainer")
        self.bg_container.setStyleSheet(f"QWidget#BgContainer {{ {self.gradient_css} }}")
        self.setCentralWidget(self.bg_container)

        self.main_layout = QHBoxLayout(self.bg_container)
        self.main_layout.setContentsMargins(0, 0, 0, 0)
        self.main_layout.setSpacing(0)

        self.setup_sidebar()
        self.setup_content_area()

    def setup_sidebar(self):
        menus = [
            ("Home", "home.png", self.switch_to_attendance), 
            ("Master Data", "user.png", self.switch_to_employee), 
            ("History", "file.png", self.switch_to_history), 
            ("Photo", "camera.png", self.switch_to_photo), 
            ("Setting", "setting.png", self.switch_to_setting)
        ]

        self.sidebar = Sidebar(self, menus)
        self.sidebar.btn_exit.clicked.connect(self.handle_exit)
        self.main_layout.addWidget(self.sidebar)
    
    def get_icon_name(self, name):  
        return {"Home": "home.png", "Master Data": "user.png", "History": "file.png", "Photo": "camera.png", "Setting": "setting.png"}.get(name, "")

    def create_nav_btn(self, text, icon_path):
        btn = QPushButton(text)
        btn.setCursor(Qt.PointingHandCursor)
        btn.setIcon(QIcon(icon_path))
        btn.setIconSize(QSize(26, 26))
        btn.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)
        return btn

    def setup_content_area(self):
        self.stacked_widget = QStackedWidget()
        self.stacked_widget.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)

        self.page_attendance = QWidget()
        self.setup_attendance_page()
        
        self.page_employee = EmployeePage(self)
        self.page_photo = CameraApp(self)
        self.page_setting = SettingPage(self)

        self.stacked_widget.addWidget(self.page_attendance)
        self.stacked_widget.addWidget(self.page_employee)
        self.stacked_widget.addWidget(self.page_photo)
        self.stacked_widget.addWidget(self.page_setting)
        
        self.main_layout.addWidget(self.stacked_widget, stretch=1)

    def setup_attendance_page(self):
        layout = QVBoxLayout(self.page_attendance)
        layout.setContentsMargins(30, 20, 30, 20)
        layout.setSpacing(15)
        
        self.lbl_main_title = QLabel("HOME ATTENDANCE")
        
        self.status_bar = QLabel("STATUS IDLE")
        self.status_bar.setAlignment(Qt.AlignCenter)
        self.status_bar.setMinimumHeight(60)
        
        mon_container = QHBoxLayout()
        mon_container.setSpacing(20)
        self.view_in = self.create_cam_view(mon_container, "CLOCK-IN MONITOR", "IN")
        self.view_out = self.create_cam_view(mon_container, "CLOCK-OUT MONITOR", "OUT")
        
        self.table_recent = QTableWidget(0, 4)
        self.table_recent.setHorizontalHeaderLabels(["Name", "Department", "Time", "Status"])
        self.table_recent.verticalHeader().setVisible(False)
        self.table_recent.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        self.table_recent.setMinimumHeight(150)
        self.table_recent.setStyleSheet("""
            QTableWidget { background: rgba(0, 0, 0, 120); color: white; border-radius: 12px; gridline-color: rgba(255, 255, 255, 10); }
            QHeaderView::section { background-color: #4b0000; color: white; padding: 8px; font-weight: bold; border: none; }
        """)

        self.last_log_label = QLabel()
        self.last_log_label.setAlignment(Qt.AlignCenter)
        self.last_log_label.setMinimumHeight(80)
        
        layout.addWidget(self.lbl_main_title)
        layout.addWidget(self.status_bar)
        layout.addLayout(mon_container, stretch=2)
        layout.addSpacing(10)
        self.lbl_recent_title = QLabel("RECENT ACTIVITY")
        layout.addWidget(self.lbl_recent_title)
        layout.addWidget(self.table_recent, stretch=1)
        layout.addWidget(self.last_log_label)

        self.timer_clock = QTimer(self)
        self.timer_clock.timeout.connect(self.update_live_clock)
        self.timer_clock.start(1000)

    def create_cam_view(self, parent_layout, title, mode):
        container = QWidget()
        lay = QVBoxLayout(container)
        lay.setContentsMargins(0,0,0,0)
        lay.setSpacing(7)

        lbl_title = QLabel(title)
        lbl_title.setStyleSheet("color: white; font-weight: bold; font-size: 18px;")
        lay.addWidget(lbl_title)
        
        cam_info = QLabel("Camera: assigned from setting")
        if mode == "IN": self.label_cam_in = cam_info
        else: self.label_cam_out = cam_info
        lay.addWidget(cam_info)
        
        view = QLabel("CONNECTING...")
        view.setAlignment(Qt.AlignCenter)
        view.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)
        view.setMinimumSize(256, 144)
        view.setMaximumSize(1280, 720)
        clr = "#ff9f43" if mode == "IN" else "#b91c1c"
        view.setStyleSheet(f"background: rgba(0,0,0,150); border: 3px solid {clr}; border-radius: 15px; color: white; font-weight: bold;")
        lay.addWidget(view, stretch=1)
        
        btn = QPushButton(f"START CLOCK-{mode}")
        btn.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)
        btn.setMinimumHeight(45)
        btn.setMaximumHeight(50)
        btn.setCursor(Qt.PointingHandCursor)
        if mode == "IN": self.btn_toggle_in = btn
        else: self.btn_toggle_out = btn

        lay.addSpacing(5)
        lay.addWidget(btn)
        btn.clicked.connect(self.logic.toggle_camera_in if mode == "IN" else self.logic.toggle_camera_out)
        parent_layout.addWidget(container, stretch=1)
        return view

    def apply_responsive_styles(self):
        try:
            f_32 = StyleScaler.get_font_size(32)
            f_24 = StyleScaler.get_font_size(24)
            f_18 = StyleScaler.get_font_size(18)
            f_16 = StyleScaler.get_font_size(16)
            f_clock = StyleScaler.get_font_size(40, weight=0.9)

            self.lbl_main_title.setStyleSheet(f"font-size: {f_32}px; font-weight: bold; color: white;")
            self.status_bar.setStyleSheet(f"background-color: rgba(0,0,0,100); color: #ecf0f1; font-size: {f_24}px; font-weight: bold; border-radius: 12px; border: 2px solid rgba(255,255,255,30);")
            self.last_log_label.setStyleSheet(f"background-color: rgba(255,255,255,15); color: white; font-size: {f_clock}px; font-weight: bold; border-radius: 15px; border: 1px solid rgba(255,255,255,20);")

            t_font = self.table_recent.font()
            t_font.setPointSize(f_16)
            self.table_recent.setFont(t_font)
            self.table_recent.horizontalHeader().setFont(t_font)
            self.lbl_recent_title.setStyleSheet(f"color: white; font-weight: bold; font-size: {f_16}px")

            for btn, orig_text, icon in self.sidebar.nav_buttons.values():
                btn.setStyleSheet(f"""
                    QPushButton {{ 
                        color: rgba(255, 255, 255, 200); 
                        border: none; 
                        padding: 12px 15px; 
                        text-align: left; 
                        font-size: {f_18}px; 
                        font-weight: bold; 
                        background: transparent; 
                    }} 
                    QPushButton:hover {{ 
                        color: white; 
                        background-color: rgba(255, 255, 255, 30); 
                        border-radius: 10px; 
                    }}
                """)
            
            self.sidebar.btn_exit.setStyleSheet(f"color: #fab1a0; border: none; padding: 15px; text-align: left; font-size: {f_18}px; font-weight: bold; background: transparent;")
            self.sidebar.logo_text.setStyleSheet(f"color: white; font-size: {f_18}px; font-weight: bold; letter-spacing: 1px;")

            btn_style = f"background-color: #f39c12; color: white; font-weight: bold; font-size: {f_16}px; border-radius: 10px;"
            self.btn_toggle_in.setStyleSheet(btn_style)
            self.btn_toggle_out.setStyleSheet(btn_style)

        except Exception as e:
            print(f"UI Scaling Error: {e}")

    def resizeEvent(self, event):
        super().resizeEvent(event)
        self.apply_responsive_styles()

    def convert_cv_to_pixmap(self, frame, label):
        if frame is None: return QPixmap()
        rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        h, w, ch = rgb.shape
        q_img = QImage(rgb.data, w, h, ch * w, QImage.Format_RGB888)
        return QPixmap.fromImage(q_img).scaled(label.width(), label.height(), Qt.KeepAspectRatio, Qt.SmoothTransformation)

    def common_switch_logic(self, index, recognition=False):
        if index != 0: self.stop_all_active_cameras()
        self.engine.enable_recognition = recognition
        self.stacked_widget.setCurrentIndex(index)
        if hasattr(self.page_photo, 'stop_camera'): self.page_photo.stop_camera()

    def switch_to_attendance(self):
        if hasattr(self.page_setting, 'logic'): 
            self.page_setting.logic.check_auto_power_schedule()
        self.common_switch_logic(0, True) 
        self.connect_attendance_signals()
        self.logic.sync_button_states()
        self.logic.load_logs()
        self.update_camera_status_labels()

    def switch_to_employee(self):
        self.common_switch_logic(1)
        self.page_employee.load_employee_data()
        self.page_employee.refresh_camera_list()

    def switch_to_history(self):
        dialog = HistoryPage(self)
        self.engine_recognition = False
        if hasattr(dialog, 'logic'):
            dialog.logic.load_history_data()
        dialog.exec_()

    def switch_to_photo(self):
        self.common_switch_logic(2)
        if hasattr(self.page_photo, 'start_default_camera'): self.page_photo.start_default_camera()

    def switch_to_setting(self):
        self.common_switch_logic(3)
        self.page_setting.logic.load_available_cameras()
        self.page_setting.logic.load_settings()

    def connect_attendance_signals(self):
        for thread in [self.thread_in, self.thread_out]:
            try: thread.frame_signal.disconnect()
            except: pass
        self.thread_in.frame_signal.connect(lambda f, r: self.logic.handle_camera_process(f, r, "IN"))
        self.thread_out.frame_signal.connect(lambda f, r: self.logic.handle_camera_process(f, r, "OUT"))

    def stop_all_active_cameras(self):
        for t in [self.thread_in, self.thread_out]: 
            if t.isRunning(): t.stop()
        for v in [self.view_in, self.view_out]: 
            v.setText("OFF (POWER SAVING)")
            v.setPixmap(QPixmap())
        self.btn_toggle_in.setText("START CLOCK-IN")
        self.btn_toggle_out.setText("START CLOCK-OUT")

    def start_all_cameras(self):
        is_auto_on = self.page_setting.check_auto_power.isChecked()
        if is_auto_on and self.stacked_widget.currentIndex() == 0:
            if not self.thread_in.isRunning(): self.logic.toggle_camera_in()
            if not self.thread_out.isRunning(): self.logic.toggle_camera_out()

    def init_signals(self):
        self.connect_attendance_signals()
        self.clear_logs_timer = QTimer(self)
        self.clear_logs_timer.timeout.connect(self.server_controller._sync_local_logs)
        self.clear_logs_timer.start(1800000)
        self.logic.load_logs()
        QTimer.singleShot(1000, self.start_all_cameras)
        QTimer.singleShot(500, self.update_camera_status_labels)
        self.schedule_timer = QTimer(self)
        self.schedule_timer.timeout.connect(self.page_setting.logic.check_auto_power_schedule)
        self.schedule_timer.start(30000)
    
    def create_table_item(self, text):
        item = QTableWidgetItem(str(text))
        item.setFlags(Qt.ItemIsEnabled | Qt.ItemIsSelectable)
        item.setTextAlignment(Qt.AlignCenter)
        item.setForeground(QColor("white"))
        return item

    def update_recent_table(self, logs):
        self.table_recent.setRowCount(0)
        
        for log in logs[:10]:
            row = self.table_recent.rowCount()
            self.table_recent.insertRow(row)
            
            name = log.get('name', 'Unknown')
            dept = log.get('department', '-')
            status = log.get('status', 'CLOCK-IN')
            raw_time = log.get('datetime', '')
            
            time_display = "--:--:--"
            if raw_time:
                try:
                    clean_dt = raw_time.replace('Z', '').split('.')[0]
                    sep = 'T' if 'T' in clean_dt else ' '
                    dt_obj = datetime.datetime.strptime(clean_dt, f"%Y-%m-%d{sep}%H:%M:%S")
                    wib_dt = dt_obj + datetime.timedelta(hours=7)
                    time_display = wib_dt.strftime("%H:%M:%S")
                except:
                    time_display = raw_time.split('T')[-1][:8] if 'T' in raw_time else raw_time[-8:]

            self.table_recent.setItem(row, 0, self.create_table_item(name))
            self.table_recent.setItem(row, 1, self.create_table_item(dept))
            self.table_recent.setItem(row, 2, self.create_table_item(time_display))
            
            status_item = self.create_table_item(status)
            status_item.setForeground(QColor("#55efc4" if status == "CLOCK-IN" else "#ff7675"))
            self.table_recent.setItem(row, 3, status_item)

    def update_camera_status_labels(self):
        try:
            pairs = [(self.label_cam_in, self.page_setting.combo_in), (self.label_cam_out, self.page_setting.combo_out)]
            for label, combo in pairs:
                name = combo.currentText()
                if name:
                    label.setText(f"Camera: {name}")
                    label.setStyleSheet("color: #2ecc71; font-weight: bold; font-size: 14px;")
        except: pass

    def update_live_clock(self):
        now = datetime.datetime.now()
        if (now - self.last_seen_time).total_seconds() > 3:
            self.last_log_label.setText(now.strftime("%H:%M:%S"))

    def handle_exit(self):
        if QMessageBox.question(self, 'Exit', "Close system?") == QMessageBox.Yes:
            self.stop_all_active_cameras()
            self.close()