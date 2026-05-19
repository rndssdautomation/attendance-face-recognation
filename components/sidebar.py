from PyQt5.QtWidgets import *
from PyQt5.QtCore import *
from PyQt5.QtGui import *

class Sidebar(QFrame):
    def __init__(self, parent, menus_config):
        super().__init__(parent)
        self.parent = parent
        self.menus_config = menus_config # Berisi [(Text, Icon, Function), ...]
        self.nav_buttons = {}
        self.init_ui()

    def init_ui(self):
        self.setObjectName("Sidebar")
        self.setFixedWidth(260)
        gradient = "background-color: qlineargradient(spread:pad, x1:1, y1:0, x2:0, y2:0, stop:0 #f97316, stop:1 #b91c1c);"
        self.setStyleSheet(f"QFrame#Sidebar {{ {gradient} border-right: 1px solid rgba(255, 255, 255, 20); }}")
        
        self.main_layout = QVBoxLayout(self)
        self.main_layout.setContentsMargins(15, 20, 15, 20)

        # Tombol Toggle
        t_row = QHBoxLayout()
        t_row.addStretch()
        self.btn_toggle = QPushButton("<<")
        self.btn_toggle.setFixedSize(40, 40)
        self.btn_toggle.setCursor(Qt.PointingHandCursor)
        self.btn_toggle.setStyleSheet("background-color: #ff9f43; color: white; border-radius: 20px; font-weight: bold; border: 2px solid white;")
        self.btn_toggle.clicked.connect(self.toggle_sidebar)
        t_row.addWidget(self.btn_toggle)
        self.main_layout.addLayout(t_row)

        # Logo Area
        self.logo_img = QLabel()
        self.logo_img.setAlignment(Qt.AlignCenter)
        pix = QPixmap("./assets/company-logo.png")
        if not pix.isNull():
            self.logo_img.setPixmap(pix.scaled(100, 100, Qt.KeepAspectRatio, Qt.SmoothTransformation))
        
        self.logo_text = QLabel("PT. SURYA SARANA\nDINAMIKA")
        self.logo_text.setAlignment(Qt.AlignCenter)
        self.logo_text.setStyleSheet("color: white; font-weight: bold;")
        
        self.main_layout.addWidget(self.logo_img)
        self.main_layout.addWidget(self.logo_text)
        self.main_layout.addSpacing(20)

        # Nav Buttons
        for text, icon, func in self.menus_config:
            btn = QPushButton(f"   {text}")
            btn.setIcon(QIcon(f"./assets/menu/{icon}"))
            btn.setIconSize(QSize(26, 26))
            btn.setCursor(Qt.PointingHandCursor)
            btn.clicked.connect(func) # Menjalankan fungsi di kelas Utama
            self.main_layout.addWidget(btn)
            self.nav_buttons[text] = (btn, text, icon)

        self.main_layout.addStretch()
        
        # Tombol Exit
        self.btn_exit = QPushButton(" Exit System")
        self.btn_exit.setStyleSheet("color: #fab1a0; text-align: left; font-weight: bold; background: transparent;")
        self.btn_exit.setCursor(Qt.PointingHandCursor)
        self.main_layout.addWidget(self.btn_exit)

    def toggle_sidebar(self):
        is_expanded = self.width() <= 70
        self.setFixedWidth(260 if is_expanded else 70)
        self.btn_toggle.setText("<<" if is_expanded else ">>")

        self.logo_img.setVisible(is_expanded)
        self.logo_text.setVisible(is_expanded)
        
        for name, (btn, orig_text, icon) in self.nav_buttons.items():
            btn.setText(f"   {orig_text}" if is_expanded else "")
        self.btn_exit.setText(" Exit System" if is_expanded else "")