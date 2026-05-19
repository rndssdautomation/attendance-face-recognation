# import datetime
# from PyQt5.QtWidgets import *
# from PyQt5.QtCore import *
# from PyQt5.QtGui import *

# # Import halaman & logic kamu
# from .employee import EmployeePage 
# from .history import HistoryPage 
# from .setting import SettingPage 
# from .photo import CameraApp
# from style.style import MAIN_GRADIENT, SIDEBAR_STYLE, NAV_BTN_STYLE

# class MainWindow(QMainWindow):
#     def __init__(self):
#         super().__init__()
#         self.init_core()
#         self.init_ui()
#         self.setMinimumSize(1280, 720)

#     def init_core(self):
#         # Inisialisasi controller dan engine (seperti kode lama kamu)
#         # self.logic = AttendanceLogic(self)
#         pass

#     def init_ui(self):
#         self.setWindowTitle("Attendance System Pro")
#         self.central_widget = QWidget()
#         self.central_widget.setObjectName("MainPage")
#         self.central_widget.setStyleSheet(f"QWidget#MainPage {{ {MAIN_GRADIENT} }}")
#         self.setCentralWidget(self.central_widget)
        
#         self.main_layout = QHBoxLayout(self.central_widget)
#         self.main_layout.setContentsMargins(0, 0, 0, 0)
#         self.main_layout.setSpacing(0)

#         self.setup_sidebar()
#         self.setup_content_area()

#     def setup_sidebar(self):
#         self.sidebar = QFrame()
#         self.sidebar.setFixedWidth(260)
#         self.sidebar.setObjectName("Sidebar")
#         self.sidebar.setStyleSheet(SIDEBAR_STYLE)
        
#         layout = QVBoxLayout(self.sidebar)
        
#         # --- Logo Area ---
#         self.logo_label = QLabel(" SSD LOGO ")
#         self.logo_label.setAlignment(Qt.AlignCenter)
#         self.logo_label.setStyleSheet("color: white; font-weight: bold; font-size: 18px;")
#         layout.addWidget(self.logo_label)
#         layout.addSpacing(30)

#         # --- Navigation Buttons ---
#         self.nav_group = QButtonGroup(self)
#         menus = [
#             ("Home", "home.png", 0),
#             ("Master Data", "user.png", 1),
#             ("History", "file.png", 2),
#             ("Photo", "camera.png", 3),
#             ("Setting", "setting.png", 4)
#         ]

#         for text, icon, index in menus:
#             btn = QPushButton(f"  {text}")
#             btn.setIcon(QIcon(f"./assets/menu/{icon}"))
#             btn.setIconSize(QSize(22, 22))
#             btn.setStyleSheet(NAV_BTN_STYLE)
#             btn.setCursor(Qt.PointingHandCursor)
            
#             # Hubungkan ke fungsi navigasi tunggal
#             btn.clicked.connect(lambda checked, idx=index: self.switch_page(idx))
            
#             layout.addWidget(btn)

#         layout.addStretch()
        
#         # Exit Button
#         btn_exit = QPushButton(" Exit System")
#         btn_exit.setStyleSheet("color: #fab1a0; border: none; padding: 20px; font-weight: bold; background: transparent;")
#         btn_exit.clicked.connect(self.close)
#         layout.addWidget(btn_exit)

#         self.main_layout.addWidget(self.sidebar)

#     def setup_content_area(self):
#         self.stacked_widget = QStackedWidget()
        
#         # Inisialisasi halaman-halaman
#         self.page_attendance = QWidget() # Buat fungsi setup_attendance_ui secara terpisah
#         self.page_employee = EmployeePage(self)
#         self.page_history = HistoryPage(self)
#         self.page_photo = CameraApp(self)
#         self.page_setting = SettingPage(self)

#         # Tambahkan ke stack
#         self.stacked_widget.addWidget(self.page_attendance)
#         self.stacked_widget.addWidget(self.page_employee)
#         self.stacked_widget.addWidget(self.page_history)
#         self.stacked_widget.addWidget(self.page_photo)
#         self.stacked_widget.addWidget(self.page_setting)
        
#         self.main_layout.addWidget(self.stacked_widget)

#     def switch_page(self, index):
#         """Fungsi pusat untuk mengatur perpindahan halaman"""
#         # 1. Matikan semua kamera aktif sebelum pindah halaman
#         if hasattr(self, 'stop_all_active_cameras'):
#             self.stop_all_active_cameras()
        
#         # 2. Pindah index
#         self.stacked_widget.setCurrentIndex(index)
        
#         # 3. Logika khusus per halaman (Contoh: Refresh data)
#         if index == 1: # Employee
#             self.page_employee.load_employee_data()
#         elif index == 3: # Photo
#             if hasattr(self.page_photo, 'start_camera'):
#                 self.page_photo.start_camera(0)