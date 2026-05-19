import cv2
import numpy as np
from PyQt5.QtCore import QThread, pyqtSignal, QMutex, QMutexLocker

class CameraThread(QThread):
    frame_signal = pyqtSignal(np.ndarray, list)

    def __init__(self, engine=None):
        super().__init__()
        self._is_running = False
        self.camera_index = 0
        self.cap = None
        self.mutex = QMutex()
        self.engine = engine
        
        self.fov_degree = None  
        self.flip_h = False     
        self.flip_v = False     
        
    def run(self):
        self._is_running = True
        self.open_camera()
        
        while self._is_running:
            if self.cap and self.cap.isOpened():
                ret, frame = self.cap.read()
                if ret:
                    if self.fov_degree is not None and self.fov_degree < 125:
                        frame = self.apply_fov_crop(frame, self.fov_degree)
                    if self.flip_h:
                        frame = cv2.flip(frame, 1)
                    if self.flip_v:
                        frame = cv2.flip(frame, 0)
                    
                    clean_frame = frame.copy()

                    results = []
                    if self.engine:
                        results = self.engine.recognize(clean_frame)
                    self.frame_signal.emit(clean_frame, results)
                else:
                    self.msleep(10)
            else:
                self.msleep(100)
        
        self.release_camera()

    def apply_fov_crop(self, frame, degree):
        try:
            h, w = frame.shape[:2]
            
            ratio = degree / 90.0
            
            new_w = int(w * ratio)
            new_h = int(h * ratio)
            
            start_x = (w - new_w) // 2
            start_y = (h - new_h) // 2
            
            cropped = frame[start_y:start_y + new_h, start_x:start_x + new_w]
            
            return cv2.resize(cropped, (w, h), interpolation=cv2.INTER_LINEAR)
        except Exception as e:
            print(f"FOV Crop Error: {e}")
            return frame

    def open_camera(self):
        with QMutexLocker(self.mutex):
            self.release_camera()
            self.cap = cv2.VideoCapture(self.camera_index, cv2.CAP_DSHOW)
            
            if not self.cap or not self.cap.isOpened():
                self.cap = cv2.VideoCapture(self.camera_index)

            self.cap.set(cv2.CAP_PROP_FRAME_WIDTH, 1280)
            self.cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 720)
            self.cap.set(cv2.CAP_PROP_BUFFERSIZE, 1)

    def release_camera(self):
        if self.cap is not None:
            self.cap.release()
            self.cap = None

    def stop(self):
        self._is_running = False
        self.wait()