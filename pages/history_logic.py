import os
import traceback
from datetime import datetime, timedelta
from PyQt5.QtWidgets import *
from PyQt5.QtGui import *
from PyQt5.QtCore import Qt, QSize
from components.images_viewer import ImagePreviewDialog
from components.expandedrow import ExpandedRowWidget 

class HistoryLogic:
    def __init__(self, ui):
        self.ui = ui
        self.main = ui.main_window
        self.all_logs = []      
        self.current_page = 1
        self.per_page = 10 
        
        self.icon_plus = self.get_colored_icon("assets/more.png", Qt.white)
        self.icon_minus = self.get_colored_icon("assets/minus.png", Qt.white)

    def get_colored_icon(self, path, color):
        pixmap = QPixmap(path)
        if pixmap.isNull(): return QIcon(path)
        painter = QPainter(pixmap)
        painter.setCompositionMode(QPainter.CompositionMode_SourceIn)
        painter.fillRect(pixmap.rect(), color)
        painter.end()
        return QIcon(pixmap)

    def load_history_data(self):
        try:
            date_from = self.ui.date_from.date().toString("yyyy-MM-dd")
            date_to = self.ui.date_to.date().toString("yyyy-MM-dd")
            search_query = self.ui.search_input.text().strip()
            self.all_logs = self.main.server_controller.get_attendance_history(date_from, date_to, search_query)
            if self.all_logs is None: self.all_logs = []
            self.current_page = 1
            self.display_page()
        except Exception as e:
            QMessageBox.critical(self.ui, "Error", f"Gagal mengambil data: {e}")

    def display_page(self):
        try:
            self.ui.table_history.setRowCount(0)
            if not self.all_logs: 
                self.ui.page_label.setText("Hal 1 - 1 (Total: 0)")
                return

            total_data = len(self.all_logs)
            total_pages = max(1, (total_data + self.per_page - 1) // self.per_page)
            start_idx = (self.current_page - 1) * self.per_page
            end_idx = min(start_idx + self.per_page, total_data)
            page_data = self.all_logs[start_idx:end_idx]

            for log in page_data:
                row = self.ui.table_history.rowCount()
                self.ui.table_history.insertRow(row)
                
                status_raw = log.get('status', 'IN').upper()
                
                container = QWidget()
                container_layout = QHBoxLayout(container)
                container_layout.setContentsMargins(0, 0, 0, 0)
                container_layout.setAlignment(Qt.AlignCenter)

                btn_toggle = QPushButton()
                btn_toggle.setCheckable(True)
                btn_toggle.setFixedSize(45, 45) 
                btn_toggle.setCursor(Qt.PointingHandCursor)
                btn_toggle.setIcon(self.icon_plus)
                btn_toggle.setIconSize(QSize(32, 32)) 
                btn_toggle.setStyleSheet("background-color: transparent; border: none;")
                
                # PERBAIKAN: Tempelkan data log langsung ke objek tombol
                btn_toggle.attached_log_data = log 
                
                btn_toggle.clicked.connect(lambda checked, b=btn_toggle: self.toggle_row_detail(b))
                container_layout.addWidget(btn_toggle)
                
                self.ui.table_history.setCellWidget(row, 0, container)
                self.ui.table_history.setItem(row, 1, self.ui.create_item(log.get('name') or 'Unknown'))
                self.ui.table_history.setItem(row, 2, self.ui.create_item(log.get('department') or "-"))
                self.ui.table_history.setItem(row, 3, self.ui.create_item(self.format_iso_to_wib(log.get('datetime', '-'))))
                
                status_item = self.ui.create_item(status_raw)
                status_item.setForeground(self.ui.color_out if "OUT" in status_raw else self.ui.color_in)
                self.ui.table_history.setItem(row, 4, status_item)
                
                conf = log.get('confidence', 0)
                conf_val = conf * 100 if conf <= 1.0 else conf
                self.ui.table_history.setItem(row, 5, self.ui.create_item(f"{conf_val:.1f}%"))

            self.ui.page_label.setText(f"Hal {self.current_page} - {total_pages} (Total: {total_data})")
            self.ui.btn_prev.setEnabled(self.current_page > 1)
            self.ui.btn_next.setEnabled(self.current_page < total_pages)
        except: 
            print(traceback.format_exc())

    def toggle_row_detail(self, button):
        # Cari baris di mana tombol itu berada saat ini
        actual_row = -1
        for i in range(self.ui.table_history.rowCount()):
            cell_widget = self.ui.table_history.cellWidget(i, 0)
            if cell_widget:
                btn = cell_widget.findChild(QPushButton)
                if btn == button:
                    actual_row = i
                    break

        if actual_row == -1: return

        if button.isChecked():
            button.setIcon(self.icon_minus)
            
            # PERBAIKAN: Ambil data dari atribut yang sudah ditempelkan (Akurat & Anti-Tertukar)
            log_data = getattr(button, 'attached_log_data', None)
            
            if log_data is None:
                return

            base_dir = self.main.server_controller.base_dir
            
            # Tambahkan baris baru tepat di bawah baris yang diklik
            self.ui.table_history.insertRow(actual_row + 1)
            self.ui.table_history.setRowHeight(actual_row + 1, 320)
            
            detail_widget = ExpandedRowWidget(log_data, base_dir, self.ui, self)
            self.ui.table_history.setCellWidget(actual_row + 1, 0, detail_widget)
            
            # Gabungkan 6 kolom untuk widget detail
            self.ui.table_history.setSpan(actual_row + 1, 0, 1, 6)
        else:   
            button.setIcon(self.icon_plus)
            # Hapus baris detail (baris tepat di bawah tombol)
            self.ui.table_history.removeRow(actual_row + 1)

    def show_image_preview(self, path, name):
        pix = QPixmap(path)
        if not pix.isNull():
            dialog = ImagePreviewDialog(pix, f"Snapshot: {name}", self.ui)
            dialog.exec_()

    def format_iso_to_wib(self, raw_date):
        try:
            # Mengatasi format ISO standar
            dt_str = raw_date.replace("Z", "").split(".")[0]
            dt = datetime.strptime(dt_str, "%Y-%m-%dT%H:%M:%S")
            return (dt + timedelta(hours=7)).strftime("%d/%m/%Y %H:%M:%S")
        except: 
            return raw_date

    def next_page(self):
        total_data = len(self.all_logs)
        total_pages = (total_data + self.per_page - 1) // self.per_page
        if self.current_page < total_pages:
            self.current_page += 1
            self.display_page()

    def prev_page(self):
        if self.current_page > 1:
            self.current_page -= 1
            self.display_page()