import cv2
import numpy as np
import os
import time
from PyQt5.QtCore import QThread, pyqtSignal
from rembg import remove

class AIWorker(QThread):
    processing_finished = pyqtSignal(str, bool) 

    def __init__(self, frame, folder_path, session, filename=""): # Tambah parameter filename
        super().__init__()
        self.frame = frame.copy() 
        self.folder_path = folder_path
        self.session = session
        self.filename = filename # Simpan nama file

    def run(self):
        try:
            is_success, buffer = cv2.imencode(".png", self.frame)
            if not is_success:
                self.processing_finished.emit("Gagal encode gambar", False)
                return

            output_bytes = remove(buffer.tobytes(), session=self.session)
            nparr = np.frombuffer(output_bytes, np.uint8)
            output_frame = cv2.imdecode(nparr, cv2.IMREAD_UNCHANGED)

            # Pastikan nama file tidak mengandung karakter aneh dan tambahkan .png
            clean_name = self.filename.replace(" ", "_")
            full_path = os.path.join(self.folder_path, f"{clean_name}.png")
            
            if cv2.imwrite(full_path, output_frame):
                self.processing_finished.emit(full_path, True)
            else:
                self.processing_finished.emit("Gagal menyimpan file", False)

        except Exception as e:
            self.processing_finished.emit(str(e), False)