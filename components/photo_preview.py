import sys
from PyQt5.QtWidgets import QDialog, QVBoxLayout, QLabel, QPushButton
from PyQt5.QtGui import QPixmap
from PyQt5.QtCore import Qt

class PhotoPreviewDialog(QDialog):
    def __init__(self, image_path, parent=None):
        super().__init__(parent)
        self.setWindowTitle(f"Preview: {image_path.split('/')[-1]}")
        self.setMinimumSize(600, 450)
        
        layout = QVBoxLayout()

        self.image_label = QLabel()
        self.image_label.setAlignment(Qt.AlignCenter)
        self.image_label.setStyleSheet("background-color: #222; border: 2px solid #555;")
        
        pixmap = QPixmap(image_path)
        if not pixmap.isNull():
            self.image_label.setPixmap(pixmap.scaled(
                800, 600, Qt.KeepAspectRatio, Qt.SmoothTransformation
            ))
        else:
            self.image_label.setText("Failed to load image.")

        btn_close = QPushButton("CLOSE")
        btn_close.setFixedHeight(40)
        btn_close.setCursor(Qt.PointingHandCursor)
        btn_close.setStyleSheet("background-color: #f39c12; color: white; font-weight: bold; border-radius: 5px;")
        btn_close.clicked.connect(self.close)

        layout.addWidget(self.image_label)
        layout.addWidget(btn_close)
        self.setLayout(layout)