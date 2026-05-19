import os
import cv2
import numpy as np  
from PyQt5.QtWidgets import *
from PyQt5.QtCore import *
from PyQt5.QtGui import *
from .employee_logic import EmployeeLogic 

class EmployeePage(QWidget):
    def __init__(self, main_window):
        super().__init__()
        self.main_window = main_window
        
        self.selected_file_path = None 
        self.captured_frame = None
        
        self.logic = EmployeeLogic(self)
        
        self.init_ui()
        
        QTimer.singleShot(100, self.load_employee_data)

    def init_ui(self):
        self.main_v_layout = QVBoxLayout(self)
        self.main_v_layout.setContentsMargins(30, 30, 30, 30)
        self.main_v_layout.setSpacing(20)

        header = QLabel("MASTER DATA")
        header.setStyleSheet("font-size: 36px; font-weight: bold; color: white; margin-bottom: 5px;")
        self.main_v_layout.addWidget(header)

        self.body_layout = QHBoxLayout()
        self.body_layout.setSpacing(30)

        left_side = QVBoxLayout()
        
        selector_card = QFrame()
        selector_card.setStyleSheet("""
            background: rgba(255, 255, 255, 15); 
            border-radius: 12px; 
            border: 1px solid rgba(255, 255, 255, 25);
        """)
        selector_layout = QVBoxLayout(selector_card)
        selector_layout.setContentsMargins(20, 15, 20, 15)
        
        sel_label = QLabel("SEARCH USER:")
        sel_label.setStyleSheet("color: #f39c12; font-weight: bold; font-size: 18px; margin-bottom: 5px;")
        selector_layout.addWidget(sel_label)

        self.user_selector = QComboBox()
        self.user_selector.setEditable(True)
        self.user_selector.setInsertPolicy(QComboBox.NoInsert)
        self.user_selector.setMinimumHeight(75)
        self.user_selector.setMaxVisibleItems(12)
        self.user_selector.setStyleSheet(f"""
            QComboBox {{ 
                background: rgba(255, 255, 255, 20); 
                color: white; 
                padding: 8px; 
                border: 1px solid rgba(255, 255, 255, 50); 
                border-radius: 6px;
                font-size: 16px;
            }}
            QComboBox::drop-down {{
                border: none;
            }}
            QComboBox::down-arrow {{
                image: none; /* Bisa diganti icon panah jika ada */
                border-left: 5px solid transparent;
                border-right: 5px solid transparent;
                border-top: 5px solid #f97316; /* Panah warna orange */
                margin-right: 10px;
            }}
            QComboBox QAbstractItemView {{ 
                background-color: #3d3d3d; /* Warna abu-abu solid agar teks terbaca */
                color: white; 
                selection-background-color: #f97316; 
                selection-color: white;
                border: 1px solid #f97316;
                outline: none;
            }}
        """)
        
        line_edit = self.user_selector.lineEdit()
        line_edit.setPlaceholderText("Select User / Search Name...")
        line_edit.textEdited.connect(self.logic.on_search_text_changed)
        self.user_selector.activated.connect(self.on_dropdown_selected)

        line_edit.returnPressed.connect(lambda: self.on_dropdown_selected(self.user_selector.currentIndex()))
        
        selector_layout.addWidget(self.user_selector)
        left_side.addWidget(selector_card)
        
        left_side.addSpacing(10)

        self.table_user = QTableWidget(0, 5)
        self.table_user.setHorizontalHeaderLabels(["Images", "Name", "Department", "Position", "Action"])
        self.table_user.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        self.table_user.horizontalHeader().setSectionResizeMode(0, QHeaderView.Fixed)
        self.table_user.horizontalHeader().setSectionResizeMode(4, QHeaderView.ResizeToContents)
        self.table_user.setColumnWidth(0, 80)
        self.table_user.verticalHeader().setVisible(False)
        self.table_user.setSelectionMode(QAbstractItemView.NoSelection)
        
        self.table_user.setStyleSheet("""
            QTableWidget { 
                background: rgba(0, 0, 0, 120); 
                color: white; 
                gridline-color: rgba(255,255,255,15); 
                border-radius: 12px; 
                border: 1px solid rgba(255,255,255,20);
                font-size: 18px;
            }
            QHeaderView::section { 
                background-color: #4b0000; 
                color: white; 
                padding: 8px; 
                font-weight: bold; 
                border: none;
            }
        """)
        
        self.table_user.cellClicked.connect(self.logic.handle_table_click)
        
        left_side.addWidget(self.table_user)

        right_side = QVBoxLayout()

        cam_group = QFrame()
        cam_group.setStyleSheet("background: rgba(0,0,0,50); border-radius: 15px;")
        cam_lay = QVBoxLayout(cam_group)

        cam_lay.addWidget(QLabel("SETTING KAMERA:", styleSheet="color: white; font-weight: bold;"))
        self.combo_camera = QComboBox()
        self.combo_camera.setMinimumHeight(65)
        self.combo_camera.setCursor(Qt.PointingHandCursor)
        self.combo_camera.setStyleSheet("background: #333; color: white; border-radius: 5px; padding: 5px;")
        cam_lay.addWidget(self.combo_camera)

        self.cam_monitor = QLabel("CAMERA OFF")
        self.cam_monitor.setMinimumSize(480, 320)
        self.cam_monitor.setStyleSheet(f"background: #000; border-radius: 10px; border: 2px solid #f97316;")
        self.cam_monitor.setAlignment(Qt.AlignCenter)
        cam_lay.addWidget(self.cam_monitor)
        
        right_side.addWidget(cam_group)

        self.btn_open_cam = self.create_btn("OPEN KAMERA", "#f39c12", self.logic.toggle_local_camera)
        self.btn_capture = self.create_btn("TAKE PHOTO", "#f39c12", self.logic.handle_capture)
        self.btn_capture.setVisible(False)
        self.btn_retake = self.create_btn("RE-TAKE PHOTO", "#b91c1c", self.logic.handle_retake)
        self.btn_retake.setVisible(False)
        self.btn_upload = self.create_btn("UPLOAD FILE", "#f39c12", self.logic.handle_upload_file)
        self.btn_save = QPushButton("REGISTER NEW IMAGE")
        self.btn_save.setMinimumHeight(50)
        self.btn_save.setCursor(Qt.PointingHandCursor)
        self.btn_save.setStyleSheet(f"""
            QPushButton {{
                background: qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 #f39c12, stop:1 #d35400);
                color: white; font-weight: bold; border-radius: 10px; font-size: 18px;
            }}
            QPushButton:hover {{ background: #f39c12; }}
            QPushButton:disabled {{ background: #555; color: #aaa; }}
        """)
        self.btn_save.clicked.connect(self.logic.handle_register)

        self.btn_update = QPushButton("UPDATE EXISTING IMAGE")
        self.btn_update.setMinimumHeight(50)
        self.btn_update.setCursor(Qt.PointingHandCursor)
        self.btn_update.setEnabled(False) 
        self.btn_update.setStyleSheet(f"""
            QPushButton {{
                background: #555; 
                color: #aaa; 
                font-weight: bold; 
                border-radius: 10px; 
                font-size: 18px;
                border: 1px solid rgba(255,255,255,10);
            }}
        """)
        self.btn_update.clicked.connect(self.logic.handle_update_employee)

        self.btn_cancel_edit = QPushButton("CANCEL EDIT MODE")
        self.btn_cancel_edit.setMinimumHeight(35)
        self.btn_cancel_edit.setCursor(Qt.PointingHandCursor)
        self.btn_cancel_edit.setVisible(False) 
        self.btn_cancel_edit.setStyleSheet(f"""
            QPushButton {{
                background: #e74c3c; color: white; border-radius: 8px; font-weight: bold; font-size: 18px; border: 1px solid white;
            }}
        """)
        self.btn_cancel_edit.clicked.connect(lambda: self.set_update_mode(False))

        right_side.addWidget(self.btn_open_cam)
        right_side.addWidget(self.btn_capture)
        right_side.addWidget(self.btn_retake)
        right_side.addWidget(self.btn_upload)
        
        right_side.addSpacing(20)
        right_side.addWidget(QLabel("ACTIONS:", styleSheet="color:white; font-weight:bold;"))
        right_side.addWidget(self.btn_save)
        right_side.addWidget(self.btn_update)
        right_side.addWidget(self.btn_cancel_edit) # Tambahkan ke layout
        right_side.addStretch()

        self.body_layout.addLayout(left_side, 2)
        self.body_layout.addLayout(right_side, 1)
        self.main_v_layout.addLayout(self.body_layout)
        
        self.refresh_camera_list()

    def set_update_mode(self, enabled=True):
        self.btn_update.setEnabled(enabled)
        self.btn_save.setEnabled(not enabled)
        self.btn_cancel_edit.setVisible(enabled) # Munculkan tombol cancel jika edit aktif
        
        if enabled:
            self.btn_update.setStyleSheet(f"""
                QPushButton {{
                    background: qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 #f39c12, stop:1 #d35400);
                    color: white; font-weight: bold; border-radius: 10px; font-size: 18px;
                }}
                QPushButton:hover {{ background: #f39c12; }}
            """)
            self.btn_save.setStyleSheet("background: #555; color: #aaa; border-radius: 10px; font-weight: bold; font-size: 18px;")
        else:
            self.btn_update.setStyleSheet("background: #555; color: #aaa; border-radius: 10px; font-weight: bold;")
            self.btn_save.setStyleSheet("""
                QPushButton {
                    background: qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 #f39c12, stop:1 #d35400);
                    color: white; font-weight: bold; border-radius: 10px; font-size: 18px;
                }
                QPushButton:hover { background: #f39c12; }
            """)
            self.user_selector.clearEditText()
            self.logic.handle_retake()

    def create_btn(self, text, color, func):
        btn = QPushButton(text)
        btn.setMinimumHeight(40)
        btn.setCursor(Qt.PointingHandCursor)
        btn.setStyleSheet(f"background: {color}; color: white; font-weight: bold; font-size: 18px; border-radius: 8px; border: none;")
        btn.clicked.connect(func)
        return btn

    def update_preview(self, frame):
        if frame is not None and self.main_window.thread_in.isRunning():
            h, w, ch = frame.shape
            cx, cy = w // 2, h // 2
            rx, ry = int(w * 0.22), int(h * 0.38)
            
            mask = np.zeros((h, w), dtype=np.uint8)
            cv2.ellipse(mask, (cx, cy-20), (rx, ry), 0, 0, 360, 255, -1)
            dark_frame = cv2.addWeighted(frame, 0.4, np.zeros(frame.shape, frame.dtype), 0, 0)
            res = np.where(cv2.merge([mask]*3) == 255, frame, dark_frame)
            
            cv2.ellipse(res, (cx, cy-20), (rx, ry), 0, 0, 360, (255, 255, 255), 2)
            
            self.main_window.current_frame = frame.copy()
            rgb = cv2.cvtColor(res, cv2.COLOR_BGR2RGB)
            q_img = QImage(rgb.data, w, h, ch * w, QImage.Format_RGB888)
            self.cam_monitor.setPixmap(QPixmap.fromImage(q_img).scaled(self.cam_monitor.size(), Qt.KeepAspectRatio, Qt.SmoothTransformation))

    def load_employee_data(self):
        self.logic.load_all_users_to_table()

    def refresh_camera_list(self):
        self.logic.refresh_camera_list()
    
    def on_dropdown_selected(self, index):
        if index < 0: return
        u_id = self.user_selector.itemData(index)
        u_text = self.user_selector.itemText(index)
        if u_id:
            name_only = u_text.split(" - ")[-1] if " - " in u_text else u_text
            self.user_selector.blockSignals(True)
            self.user_selector.setEditText(u_text)
            self.user_selector.blockSignals(False)

    def hideEvent(self, event):
        if self.main_window.thread_in.isRunning():
            self.logic.stop_local_camera()
        super().hideEvent(event)    