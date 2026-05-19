import os
import json
from PyQt5.QtWidgets import *
from PyQt5.QtGui import *
from PyQt5.QtCore import Qt

class ExpandedRowWidget(QFrame):
    def __init__(self, log_data, base_dir, parent_ui, parent_logic):
        super().__init__()
        self.log_data = log_data
        self.base_dir = base_dir
        self.ui = parent_ui
        self.logic = parent_logic
        self.setup_ui()

    def setup_ui(self):
        self.setStyleSheet("""
            QFrame {
                background: rgba(255, 255, 255, 10); 
                border: 1px solid rgba(255,255,255,20);
                border-radius: 15px; 
                margin: 10px 20px;
            }
        """)
        
        layout = QHBoxLayout(self)
        layout.setContentsMargins(25, 20, 25, 20)
        layout.setSpacing(30)

        raw_path = self.log_data.get('snapshot')
        
        if raw_path:
            clean_path = raw_path.replace("/", os.sep).replace("\\", os.sep)
            abs_path = os.path.normpath(os.path.join(self.base_dir, clean_path))
        else:
            abs_path = None
        
        photo_lbl = self.ui.create_image_label(raw_path)
        photo_lbl.setFixedSize(280, 210) # Pastikan ukuran konsisten
        photo_lbl.setCursor(Qt.PointingHandCursor)
        photo_lbl.setStyleSheet("border: 2px solid #ff9f43; border-radius: 10px; background: #000;")
        
        if abs_path and os.path.exists(abs_path):
            photo_lbl.mousePressEvent = lambda e, p=abs_path, n=self.log_data.get('name'): \
                                        self.logic.show_image_preview(p, n)
        else:
            print(f"[DEBUG] Path tidak ditemukan: {abs_path}")
        
        layout.addWidget(photo_lbl)

        # Panel info
        info_panel = self.create_info_panel()
        layout.addLayout(info_panel, stretch=1)

    def create_info_panel(self):
        work_hist = []
        eff_hms = "00:00:00"
        target_date = self.log_data.get('datetime', '')[:10]
        target_name = self.log_data.get('name')
        
        # Deteksi status untuk menentukan tampilan
        status_raw = self.log_data.get('status', '').upper()
        is_in = "IN" in status_raw

        try:
            json_path = os.path.join(os.getcwd(), "times.json")
            if os.path.exists(json_path):
                with open(json_path, 'r') as f:
                    day_data = json.load(f).get(target_date, {})
                    for uid, info in day_data.items():
                        if info.get('name') == target_name:
                            work_hist = info.get('work_history', [])
                            eff_hms = info.get('effective_work_hms', '00:00:00')
                            break
        except Exception as e:
            print(f"Error loading times.json: {e}")

        info_vbox = QVBoxLayout()
        header = QHBoxLayout()
        
        title_text = "WORK TIME SESSIONS :" if is_in else "DAILY WORK TIME SUMMARY :"
        title = QLabel(title_text)
        title.setStyleSheet("color: #ff9f43; font-weight: bold; font-size: 26px; border:none; background:none;")
        
        badge = QLabel(f"Work Duration: {eff_hms}")
        badge.setStyleSheet("background: #ff9f43; color: white; padding: 5px 15px; border-radius: 12px; font-weight: bold; font-size: 22px;")
        
        header.addWidget(title)
        header.addStretch()
        header.addWidget(badge)
        info_vbox.addLayout(header)

        # Logika Tampilan:
        if is_in:
            # Jika status IN: Tampilkan daftar riwayat sesi kerja
            txt = QTextEdit()
            txt.setReadOnly(True)
            txt.setStyleSheet("background: transparent; border: none; color: white; font-size: 16px;")
            
            if work_hist:
                items = "".join([
                    f"<li style='margin-bottom: 10px;'>"
                    f"<span style='color:#ff9f43; font-weight:bold;'>Work Session {i}:</span> "
                    f"{w['work_start_at']} - {w['work_end_at']} "       
                    f"<b style='color:#55efc4;'>({w['work_hms']})</b>"
                    f"</li>" 
                    for i, w in enumerate(work_hist, 1)
                ])
                items_style = f"<ul style='line-height:150%; font-size:18px;'>{items}</ul>"
            else:
                items_style = "<p style='color: gray; margin-left: 20px; font-size: 18px;'><i>No history found.</i></p>"
            
            txt.setHtml(items_style)
            info_vbox.addWidget(txt)
        else:
            info_vbox.addStretch()

        return info_vbox