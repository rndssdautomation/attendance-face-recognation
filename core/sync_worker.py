from PyQt5.QtCore import QThread, pyqtSignal
import time

class SyncWorker(QThread):
    finished_signal = pyqtSignal(bool, int)

    def __init__(self, controller):
        super().__init__()
        self.controller = controller

    def run(self):
        try:
            success = self.controller.sync_all_b_to_server()
            self.finished_signal.emit(True, 1 if success else 0)
        except Exception as e:
            print(f"[SYNC WORKER] Critical Error: {e}")
            self.finished_signal.emit(False, 0)