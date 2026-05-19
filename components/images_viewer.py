from PyQt5.QtWidgets import QDialog, QVBoxLayout, QLabel, QPushButton
from PyQt5.QtCore import Qt
from PyQt5.QtGui import QPixmap

class ImagePreviewDialog(QDialog):
    def __init__(self, pixmap, title="Preview Image", parent=None):
        super().__init__(parent)
        self.setWindowTitle(title)
        self.setModal(True)
        
        self.setStyleSheet("""
            QDialog {
                background-color: #1a1a1a; 
                border: 2px solid #f97316; 
                border-radius: 10px;
            }
            QLabel { color: white; font-weight: bold; }
        """)
        
        layout = QVBoxLayout(self)
        
        self.img_label = QLabel()
        self.img_label.setPixmap(pixmap.scaled(600, 600, Qt.KeepAspectRatio, Qt.SmoothTransformation))
        self.img_label.setAlignment(Qt.AlignCenter)
        layout.addWidget(self.img_label)
        
        self.btn_close = QPushButton("CLOSE")
        self.btn_close.setCursor(Qt.PointingHandCursor)
        self.btn_close.setMinimumHeight(40)
        self.btn_close.setStyleSheet("""
            QPushButton {
                background: #f97316; 
                color: white; 
                font-weight: bold; 
                border-radius: 5px;
            }
            QPushButton:hover { background: #ea580c; }
        """)
        self.btn_close.clicked.connect(self.accept)
        layout.addWidget(self.btn_close)