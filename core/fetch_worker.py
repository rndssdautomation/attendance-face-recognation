from PyQt5.QtCore import QThread, pyqtSignal

class LogFetchWorker(QThread):
    finished_signal = pyqtSignal(list)

    def __init__(self, controller):
        super().__init__()
        self.controller = controller

    def run(self):
        try:
            logs = self.controller.get_today_logs()
            self.finished_signal.emit(logs)
        except:
            self.finished_signal.emit([])