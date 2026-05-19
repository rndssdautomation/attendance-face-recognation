from PyQt5.QtCore import QThread, pyqtSignal, QObject

class ApiWorker(QObject):
    finished = pyqtSignal(dict)

    def __init__(self, method, server_controller, u_id, frame, engine):
        super().__init__()
        self.method = method
        self.server_controller = server_controller
        self.u_id = u_id
        self.frame = frame
        self.engine = engine

    def run(self):
        try:
            if self.method == "POST":
                res = self.server_controller.post_employee({"userId": self.u_id}, self.frame, self.engine)
            else:
                res = self.server_controller.update_employee_photo(self.u_id, self.frame, self.engine)
            self.finished.emit(res)
        except Exception as e:
            self.finished.emit({"success": False, "message": str(e)})