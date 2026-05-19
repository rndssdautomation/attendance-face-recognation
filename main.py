import sys
import os
import traceback
from PyQt5.QtWidgets import QApplication, QMessageBox
from pages.attendance import AttendancePages
from PyQt5.QtCore import QTimer

def resource_path(relative_path):
    try:
        base_path = sys._MEIPASS
    except Exception:
        base_path = os.path.abspath(".")
    return os.path.join(base_path, relative_path)

def main(): 
    if getattr(sys, 'frozen', False):
        base_dir = os.path.dirname(sys.executable)
    else:
        base_dir = os.path.dirname(os.path.abspath(__file__))

    required_folders = [
        os.path.join(base_dir, "data", "photos"),
        os.path.join(base_dir, "data", "snapshots"),
        os.path.join(base_dir, "data", "auto_register") 
    ]

    for folder in required_folders:
        try:
            os.makedirs(folder, exist_ok=True)
        except Exception as e:
            print(f"[ERROR] Failed to create directory {folder}: {e}")

    app = QApplication(sys.argv)
    
    app.setStyle("Fusion") 
    
    
    try:
        window = AttendancePages()
        window.showFullScreen()

        sys.exit(app.exec_())
        
    except Exception as e:
        error_msg = traceback.format_exc()
        print(f"CRITICAL STARTUP ERROR:\n{error_msg}")
        
        error_dialog = QMessageBox()
        error_dialog.setIcon(QMessageBox.Critical)
        error_dialog.setWindowTitle("Fatal Error")
        error_dialog.setText("Aplikasi gagal dijalankan!")
        error_dialog.setInformativeText(f"Pesan Error: {str(e)}")
        error_dialog.setDetailedText(error_msg)
        error_dialog.exec_()
        sys.exit(1)

if __name__ == "__main__":
    main()