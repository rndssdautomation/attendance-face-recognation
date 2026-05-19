import os, time, glob
from PyQt5.QtWidgets import *
from PyQt5.QtGui import *
from PyQt5.QtCore import *
from PyQt5.QtMultimedia import QCameraInfo
from .photo_logic import CameraWorker  
from components.photo_preview import PhotoPreviewDialog
from rembg import new_session
from core.rembg_worker import AIWorker

os.environ["ONNXRUNTIME_EXECUTION_PROVIDERS"] = "['CUDAExecutionProvider', 'CPUExecutionProvider']"

class CameraApp(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.save_dir = os.path.join("data", "take-photo")
        self.last_photo_paths, self.preview_labels = [], []
        self.is_frozen = False
        self.camera_started = False
        
        providers = ['CUDAExecutionProvider', 'CPUExecutionProvider']
        try:
            self.rembg_session = new_session(model_name="u2net", providers=providers)
        except:
            self.rembg_session = new_session(model_name="u2net")

        self.init_ui()
        self.load_existing_photos()

    def init_ui(self):
        self.setWindowTitle("Photo Camera")
        self.setStyleSheet("CameraApp { background-color: qlineargradient(spread:pad, x1:1, y1:0, x2:0, y2:0, stop:0 #f97316, stop:1 #b91c1c); }")
        
        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(40, 30, 40, 30)

        lbl_title = QLabel("PHOTO CAMERA")
        lbl_title.setStyleSheet("color: white; font-size: 36px; font-weight: bold; letter-spacing: 1px;")
        main_layout.addWidget(lbl_title, alignment=Qt.AlignLeft)

        content_wrapper = QHBoxLayout()
        self.center_widget = QWidget()
        self.center_widget.setMinimumWidth(950) 
        center_layout = QVBoxLayout(self.center_widget)
        
        content_wrapper.addStretch(1)
        content_wrapper.addWidget(self.center_widget)
        content_wrapper.addStretch(1)
        main_layout.addLayout(content_wrapper)

        top_controls = QHBoxLayout()
        top_controls.setSpacing(15)
        
        self.combo_camera = QComboBox()
        self.combo_camera.setFixedWidth(320)
        self.combo_camera.setCursor(Qt.PointingHandCursor)
        self.combo_camera.setStyleSheet("""
            QComboBox { 
                background-color: rgba(0,0,0,120); color: white; border-radius: 10px; 
                padding: 12px; font-size: 20px; border: 1px solid rgba(255,255,255,40);
            }
            QComboBox QAbstractItemView { background: #222; color: white; selection-background-color: #f39c12; }
        """)
        
        cams = QCameraInfo.availableCameras()
        if not cams: 
            self.combo_camera.addItem(" No Camera Found")
        else:
            for i, cam in enumerate(cams): 
                self.combo_camera.addItem(cam.description(), i)
        self.combo_camera.currentIndexChanged.connect(self.change_camera)

        btn_open = QPushButton("📂 Open Folder")
        btn_open.setCursor(Qt.PointingHandCursor)
        btn_open.setFixedHeight(55)
        btn_open.setStyleSheet("""
            QPushButton { background-color: #34495e; color: white; padding: 0 25px; 
                          border-radius: 10px; font-weight: bold; font-size: 18px; }
            QPushButton:hover { background-color: #2c3e50; }
        """)
        btn_open.clicked.connect(lambda: os.startfile(os.path.abspath(self.save_dir)))

        lbl_cam_text = QLabel("Camera:")
        lbl_cam_text.setStyleSheet("color: white; font-weight: bold; font-size: 20px;")
        top_controls.addWidget(lbl_cam_text)
        top_controls.addWidget(self.combo_camera)
        top_controls.addStretch()
        top_controls.addWidget(btn_open)
        center_layout.addLayout(top_controls)

        v_width, v_height = 1100, 620
        self.video_display = QLabel("Connecting...")
        self.video_display.setMinimumSize(v_width, v_height)
        self.video_display.setStyleSheet("""
            background-color: black; 
            border: 4px solid #f39c12; 
            border-radius: 18px;
            font-size: 20px;
            color: #777;
        """)
        self.video_display.setAlignment(Qt.AlignCenter)
        
        # Countdown Overlay
        self.lbl_countdown = QLabel("", self.video_display)
        self.lbl_countdown.setGeometry(0, 0, v_width, v_height)
        self.lbl_countdown.setAlignment(Qt.AlignCenter)
        self.lbl_countdown.setStyleSheet("color: #f39c12; font-size: 200px; font-weight: bold; background: transparent;")
        self.lbl_countdown.setAttribute(Qt.WA_TransparentForMouseEvents)
        self.lbl_countdown.hide()
        
        center_layout.addSpacing(20)
        center_layout.addWidget(self.video_display, alignment=Qt.AlignCenter)
        center_layout.addSpacing(20)

        # 4. Gallery Preview (Thumbnail 160x90)
        gallery_layout = QHBoxLayout()
        gallery_layout.setSpacing(15)
        for i in range(5):
            lbl = QLabel("No Photo")
            lbl.setFixedSize(160, 90)
            lbl.setCursor(Qt.PointingHandCursor)
            lbl.setAlignment(Qt.AlignCenter)
            lbl.setStyleSheet("""
                border: 2px solid rgba(255,255,255,30); 
                background: rgba(0,0,0,60); 
                border-radius: 12px; 
                font-size: 14px; color: #888;
            """)
            lbl.mousePressEvent = lambda e, idx=i: self.open_gallery_preview(idx)
            gallery_layout.addWidget(lbl)
            self.preview_labels.append(lbl)
        center_layout.addLayout(gallery_layout)

        # 5. Capture Button (Large)
        self.btn_capture = QPushButton("TAKE PHOTO")
        self.btn_capture.setFixedSize(500, 90)
        self.btn_capture.setCursor(Qt.PointingHandCursor)
        self.btn_capture.setStyleSheet("""
            QPushButton { 
                background: qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 #f39c12, stop:1 #e67e22); 
                color: white; font-size: 30px; font-weight: bold; border-radius: 20px; 
            }
            QPushButton:hover { background: #e67e22; }
            QPushButton:disabled { background: #555; color: #888; }
        """)
        self.btn_capture.clicked.connect(self.start_countdown)
        center_layout.addSpacing(15)
        center_layout.addWidget(self.btn_capture, alignment=Qt.AlignCenter)
        
        main_layout.addStretch()

    def load_existing_photos(self):
        os.makedirs(self.save_dir, exist_ok=True)
        files = sorted(glob.glob(os.path.join(self.save_dir, "*.*")), key=os.path.getmtime, reverse=True)
        self.last_photo_paths = [f for f in files if f.lower().endswith(('.png', '.jpg', '.jpeg'))][:5]
        self.refresh_preview_ui()

    def refresh_preview_ui(self):
        for i, lbl in enumerate(self.preview_labels):
            if i < len(self.last_photo_paths):
                path = self.last_photo_paths[i]
                lbl.setPixmap(QPixmap(path).scaled(160, 90, Qt.KeepAspectRatio, Qt.SmoothTransformation))
                lbl.setText("")
                lbl.setStyleSheet("border: 2px solid #f39c12; background: #111; border-radius: 12px;")
            else:
                lbl.setPixmap(QPixmap())
                lbl.setText("No Photo")
                lbl.setStyleSheet("border: 2px solid rgba(255,255,255,30); background: rgba(0,0,0,60); border-radius: 12px; color: #555;")

    def start_camera(self, index):
        self.stop_camera() 
        self.is_frozen = False
        try:
            self.worker = CameraWorker(index)
            self.worker.frame_received.connect(self.update_screen)
            self.worker.start()
            self.camera_started = True
        except Exception as e:
            print(f"Error starting camera: {e}")

    def stop_camera(self):
        if hasattr(self, 'worker') and self.worker.isRunning():
            self.worker.stop()
            self.worker.wait()
        self.camera_started = False

    def change_camera(self):
        self.start_camera(self.combo_camera.currentIndex())

    def update_screen(self, q_img):
        if not self.is_frozen:
            self.video_display.setPixmap(QPixmap.fromImage(q_img).scaled(
                self.video_display.width(), self.video_display.height(), 
                Qt.KeepAspectRatio, Qt.SmoothTransformation
            ))

    def start_countdown(self):
        if not self.camera_started: 
            return QMessageBox.warning(self, "Error", "Kamera belum aktif!")
        
        self.btn_capture.setEnabled(False)
        self.countdown_value = 3
        self.lbl_countdown.setText(str(self.countdown_value))
        self.lbl_countdown.show()
        
        self.timer = QTimer(self)
        self.timer.timeout.connect(self.update_countdown)
        self.timer.start(1000)

    def update_countdown(self):
        self.countdown_value -= 1
        if self.countdown_value > 0:
            self.lbl_countdown.setText(str(self.countdown_value))
        else:
            self.timer.stop()
            self.lbl_countdown.hide()
            self.take_photo()

    def take_photo(self):
        if hasattr(self, 'worker') and self.worker.last_raw_frame is not None:
            self.captured_frame = self.worker.last_raw_frame.copy()
            self.is_frozen = True
            
            name, ok = QInputDialog.getText(self, 'Save Photo', 'Input file name:', QLineEdit.Normal, "")
            if ok:
                file_name = name.strip() or f"Photo_{time.strftime('%Y%m%d_%H%M%S')}"
                self.btn_capture.setText("PROCESSING...")
                
                self.ai_thread = AIWorker(self.captured_frame, self.save_dir, self.rembg_session, file_name)
                self.ai_thread.processing_finished.connect(self.on_ai_finished)
                self.ai_thread.start()
            else:
                self.is_frozen = False
                self.btn_capture.setEnabled(True)
                self.btn_capture.setText("TAKE PHOTO")
        else:
            QMessageBox.warning(self, "Error", "Gagal mengambil gambar!")

    def on_ai_finished(self, result, success):
        self.is_frozen = False
        if success:
            self.last_photo_paths = ([result] + self.last_photo_paths)[:5]
            self.refresh_preview_ui()
        else:
            QMessageBox.critical(self, "Error", f"AI Gagal: {result}")
            
        self.btn_capture.setEnabled(True)
        self.btn_capture.setText("TAKE PHOTO")

    def open_gallery_preview(self, index):
        if index < len(self.last_photo_paths):
            path = self.last_photo_paths[index]
            if os.path.exists(path):
                PhotoPreviewDialog(path, self).exec_()

    def closeEvent(self, event):
        self.stop_camera()
        event.accept()