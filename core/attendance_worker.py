import cv2
import traceback
import numpy as np
from PyQt5.QtCore import QThread, pyqtSignal

class AttendanceWorker(QThread):
    finished_signal = pyqtSignal(dict)

    def __init__(self, controller, res, full_frame, confidence, mode="IN"):
        super().__init__()
        self.controller = controller
        self.res = res
        self.full_frame = full_frame.copy() if full_frame is not None else None
        self.confidence = confidence
        self.mode = mode 
        
        self.finished.connect(self.deleteLater)

    def run(self):
        try:
            if self.full_frame is None:
                self.finished_signal.emit({"success": False, "message": "Frame Kosong"})
                return

            u_id = str(self.res.get('userId'))
            if not u_id or u_id == "None":
                self.finished_signal.emit({"success": False, "message": "ID Tidak Valid"})
                return

            bbox = self.res.get('bbox')
            final_frame = self.full_frame
            
            if bbox:
                try:
                    h, w, _ = self.full_frame.shape
                    x1, y1, x2, y2 = map(int, bbox)
                    face_w, face_h = x2 - x1, y2 - y1
                    
                    pad_top = int(face_h * 0.7)  
                    pad_bot = int(face_h * 0.4)
                    pad_side = int(face_w * 0.5)
                    
                    nx1 = max(0, x1 - pad_side)
                    ny1 = max(0, y1 - pad_top)
                    nx2 = min(w, x2 + pad_side)
                    ny2 = min(h, y2 + pad_bot)
                    
                    crop = self.full_frame[ny1:ny2, nx1:nx2]
                    if crop is not None and crop.size > 0:
                        target_h = 480
                        if crop.shape[0] < target_h:
                            aspect_ratio = crop.shape[1] / crop.shape[0]
                            target_w = int(target_h * aspect_ratio)
                            final_frame = cv2.resize(crop, (target_w, target_h), interpolation=cv2.INTER_LANCZOS4)
                        else:
                            final_frame = crop
                except Exception as e:
                    print(f"[WORKER] Crop error, fallback: {e}")
                    final_frame = self.full_frame

            if "REALTIME" in self.mode:
                print(f"[WORKER] Executing REALTIME logic for {u_id}")
                response = self.controller.submit_realtime_attendance(
                    res=self.res,
                    frame=final_frame,
                    mode_manual=self.mode,
                    confidence=self.confidence
                )
            else:
                print(f"[WORKER] Executing STANDARD logic for {u_id}")
                response = self.controller.submit_attendance(
                    res=self.res,
                    frame=final_frame,
                    mode_manual=self.mode,
                    confidence=self.confidence

                )

            self.finished_signal.emit(response if response else {"success": False})

        except Exception as e:
            print(f"[WORKER ERROR] {e}")
            traceback.print_exc()
            self.finished_signal.emit({"success": False, "message": str(e)})