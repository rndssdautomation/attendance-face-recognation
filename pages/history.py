import os
from PyQt5.QtWidgets import *
from PyQt5.QtCore import *
from PyQt5.QtGui import *
from .history_logic import HistoryLogic

class HistoryPage(QDialog):
    def __init__(self, main_window):
        super().__init__(main_window)
        self.main_window = main_window
        
        self.setWindowTitle("Attendance System - PT. Surya Sarana Dinamika")
        self.setObjectName("HistoryDialog")
        self.resize(1280, 720)
        
        self.setWindowFlags(self.windowFlags() | 
                            Qt.WindowMaximizeButtonHint | 
                            Qt.WindowCloseButtonHint)
        
        self.color_in = QColor("#55efc4")  
        self.color_out = QColor("#ff7675") 
        
        self.logic = HistoryLogic(self)  
        self.init_ui()

    def init_ui(self):
        self.setStyleSheet("""
            QDialog#HistoryDialog {
                background-color: qlineargradient(spread:pad, x1:1, y1:0, x2:0, y2:0, 
                                  stop:0 #f97316, stop:1 #b91c1c);
            }
        """)
        
        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(0, 0, 0, 0)

        self.content_frame = QFrame()
        self.content_frame.setObjectName("ContentFrame")
        self.content_frame.setStyleSheet("""
            QFrame#ContentFrame { 
                background-color: qlineargradient(spread:pad, x1:1, y1:0, x2:0, y2:0, 
                                  stop:0 #f97316, stop:1 #b91c1c);
            }
        """)
        
        layout = QVBoxLayout(self.content_frame)
        layout.setContentsMargins(60, 50, 60, 50)
        layout.setSpacing(30)

        # 1. Header
        header = QLabel("HISTORY ATTENDANCE")
        header.setStyleSheet("""
            font-size: 36px; 
            font-weight: bold; 
            color: white; 
            background: transparent;
            margin-bottom: 10px;
        """)
        layout.addWidget(header)

        # 2. Filter Card (Menggunakan background transparan agar gradasi tembus)
        filter_card = QFrame()
        filter_card.setStyleSheet("""
            QFrame {
                background: rgba(255, 255, 255, 15); 
                border-radius: 20px; 
                border: 2px solid rgba(255, 255, 255, 30);
            }
            QLabel { 
                color: white; 
                font-weight: bold; 
                font-size: 18px; 
                border: none; 
                background: transparent; 
            }
        """)
        filter_layout = QHBoxLayout(filter_card)
        filter_layout.setContentsMargins(30, 25, 30, 25)
        filter_layout.setSpacing(25)

        style_input = """
            QDateEdit, QLineEdit {
                padding: 15px; 
                border: 2px solid rgba(255, 255, 255, 50); 
                border-radius: 12px; 
                color: white; 
                background-color: rgba(0, 0, 0, 100);
                font-size: 18px;
                font-weight: bold;
                min-width: 250px;
            }
            QCalendarWidget QWidget { font-size: 18px; background-color: #b91c1c; color: white; }
        """

        self.date_from = QDateEdit(calendarPopup=True)
        self.date_from.setDate(QDate.currentDate().addDays(-7))
        self.date_from.setDisplayFormat("dd/MM/yyyy")
        self.date_from.setStyleSheet(style_input)
        self.date_from.setCursor(Qt.PointingHandCursor)

        self.date_to = QDateEdit(calendarPopup=True)
        self.date_to.setDate(QDate.currentDate())
        self.date_to.setDisplayFormat("dd/MM/yyyy")
        self.date_to.setStyleSheet(style_input)
        self.date_to.setCursor(Qt.PointingHandCursor)

        self.search_input = QLineEdit()
        self.search_input.setPlaceholderText("Search Name")
        self.search_input.setStyleSheet(style_input)

        btn_filter = QPushButton("FILTER")
        btn_filter.setCursor(Qt.PointingHandCursor)
        btn_filter.setMinimumHeight(65)
        btn_filter.setStyleSheet("""
            QPushButton {
                background: #ff9f43; color: white; font-size: 18px;
                font-weight: bold; border-radius: 12px; padding: 0 40px;
            }
            QPushButton:hover { background: #fca34d; border: 1px solid white; }
        """)
        btn_filter.clicked.connect(self.logic.load_history_data)

        filter_layout.addWidget(QLabel("From:"))
        filter_layout.addWidget(self.date_from)
        filter_layout.addWidget(QLabel("To:"))
        filter_layout.addWidget(self.date_to)
        filter_layout.addSpacing(20)
        filter_layout.addWidget(self.search_input)
        filter_layout.addWidget(btn_filter)
        layout.addWidget(filter_card)

        self.table_history = QTableWidget(0, 6)
        self.table_history.setHorizontalHeaderLabels([" ", "Name", "Department", "Date", "Status", "Confidence"])
        self.table_history.verticalHeader().setVisible(False)
        self.table_history.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        self.table_history.horizontalHeader().setSectionResizeMode(0, QHeaderView.Fixed)
        self.table_history.setColumnWidth(0, 100) 
        self.table_history.verticalHeader().setDefaultSectionSize(90)
        
        self.table_history.setStyleSheet("""
            QTableWidget {
                background: rgba(0, 0, 0, 120); color: white; 
                border-radius: 20px; gridline-color: rgba(255, 255, 255, 15);
                font-size: 20px; outline: none;
                border: 1px solid rgba(255, 255, 255, 20);
            }
            QHeaderView::section {
                background-color: #4b0000; color: white; padding: 20px; 
                font-weight: bold; font-size: 22px; border: none;
            }
        """)
        layout.addWidget(self.table_history)

        # 4. Pagination
        pagination_layout = QHBoxLayout()
        nav_style = """
            QPushButton { 
                background: rgba(255, 255, 255, 20); color: white; border-radius: 10px; 
                padding: 15px 30px; font-weight: bold; font-size: 18px;
            }
            QPushButton:hover { background: #f97316; }
            QPushButton:disabled { color: gray; background: rgba(255, 255, 255, 5); }
        """
        self.btn_prev = QPushButton(" < Previous ")
        self.btn_next = QPushButton(" Next > ")
        self.btn_prev.setStyleSheet(nav_style)
        self.btn_next.setStyleSheet(nav_style)
        self.btn_prev.setCursor(Qt.PointingHandCursor)
        self.btn_next.setCursor(Qt.PointingHandCursor)
        self.page_label = QLabel("Halaman 1")
        self.page_label.setStyleSheet("color: white; font-weight: bold; font-size: 18px; margin: 0 20px; background: transparent;")
        
        self.btn_prev.clicked.connect(self.logic.prev_page)
        self.btn_next.clicked.connect(self.logic.next_page)

        pagination_layout.addStretch()
        pagination_layout.addWidget(self.btn_prev)
        pagination_layout.addWidget(self.page_label)
        pagination_layout.addWidget(self.btn_next)
        pagination_layout.addStretch()
        layout.addLayout(pagination_layout)

        main_layout.addWidget(self.content_frame)

    def create_item(self, text):
        item = QTableWidgetItem(str(text))
        item.setFlags(Qt.ItemIsEnabled | Qt.ItemIsSelectable)
        item.setTextAlignment(Qt.AlignCenter)
        return item

    def create_image_label(self, photo_path):
        label = QLabel()
        label.setAlignment(Qt.AlignCenter)
        base_path = self.main_window.server_controller.base_dir
        if photo_path:
            abs_path = os.path.join(base_path, photo_path.replace("/", os.sep))
            if os.path.exists(abs_path):
                pixmap = QPixmap(abs_path)
                label.setPixmap(pixmap.scaled(240, 240, Qt.KeepAspectRatio, Qt.SmoothTransformation))
                return label
        label.setText("No Image")
        label.setStyleSheet("color: gray; font-size: 16px; border: 1px dashed gray; background: transparent;")
        return label