import cv2
import numpy as np
from PyQt5.QtCore import QThread, pyqtSignal
from PyQt5.QtGui import QImage

class CameraWorker(QThread):
    frame_received = pyqtSignal(QImage)

    def __init__(self, camera_index=0):
        super().__init__()
        self.camera_index = camera_index
        self.running = True
        self.last_raw_frame = None
    
    def run(self):
        print(f"[DEBUG] Mencoba membuka Kamera Indeks: {self.camera_index}")
        self.cap = cv2.VideoCapture(self.camera_index, cv2.CAP_DSHOW)
        
        if not self.cap.isOpened():
            print(f"[ERROR] Kamera {self.camera_index} GAGAL dibuka.")
            return

        print(f"[DEBUG] Kamera {self.camera_index} BERHASIL dibuka.")
        self.cap.set(cv2.CAP_PROP_FRAME_WIDTH, 1280)
        self.cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 720)

        while self.running:
            ret, frame = self.cap.read()
            if ret:
                frame = cv2.flip(frame, 1)
                self.last_raw_frame = frame.copy()
                
                h, w, _ = frame.shape
                cx = w // 2
                color = (18, 156, 243)
                thickness = 6
                
                head_center = (cx, int(h * 0.41))
                head_axes = (int(w * 0.18), int(h * 0.34)) 
                cv2.ellipse(frame, head_center, head_axes, 0, 0, 360, color, thickness, cv2.LINE_AA)
                # print(f"{head_axes}")

                shoulder_center = (cx, int(h * 1))
                shoulder_axes = (int(w * 0.35), int(h * 0.25))
                cv2.ellipse(frame, shoulder_center, shoulder_axes, 0, 185, 355, color, thickness, cv2.LINE_AA)

                rgb_image = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
                qt_image = QImage(rgb_image.data, w, h, w * 3, QImage.Format_RGB888).copy()
                self.frame_received.emit(qt_image)
            else:
                print("[WARN] Gagal grab frame. Mencoba lagi...")
        
        print(f"[DEBUG] Melepas Kamera {self.camera_index}...")
        self.cap.release()
        print(f"[DEBUG] Thread Kamera {self.camera_index} berhenti secara bersih.")

    def stop(self):
        self.running = False
        self.quit()
        self.wait()