import json
import os
from PyQt5.QtMultimedia import QCameraInfo
from PyQt5.QtWidgets import QMessageBox
from PyQt5.QtCore import QTime, QTimer, QDate

class SettingLogic:
    def __init__(self, ui_component):
        self.ui = ui_component
        self.main_window = ui_component.main_window
        self.config_path = self.main_window.server_controller.config_path
        
        self.is_loading = True 
        
        self.load_available_cameras()
        
        self.auto_power_timer = QTimer()
        self.auto_power_timer.timeout.connect(self.check_auto_power_schedule)
        self.auto_power_timer.start(30000) 

        QTimer.singleShot(150, self.load_settings)

    def handle_realtime_ui_state(self, is_active):
        time_widgets = [
            self.ui.time_in_start, self.ui.time_in_end,
            self.ui.time_out_start, self.ui.time_out_end
        ]
        
        for widget in time_widgets:
            widget.setEnabled(not is_active)
            if is_active:
                widget.setStyleSheet("background: rgba(50, 50, 50, 150); color: #888; border: 1px solid #444; border-radius: 8px;")
            else:
                widget.setStyleSheet("background: rgba(0, 0, 0, 100); color: white; border: 1px solid #ff9f43; padding: 8px; border-radius: 8px; font-weight: bold;")

    def load_available_cameras(self):
        self.ui.combo_in.blockSignals(True)
        self.ui.combo_out.blockSignals(True)
        self.ui.combo_in.clear()
        self.ui.combo_out.clear()
        
        cameras = QCameraInfo.availableCameras()
        for i, cam in enumerate(cameras):
            self.ui.combo_in.addItem(cam.description(), i)
            self.ui.combo_out.addItem(cam.description(), i)
            
        self.ui.combo_in.blockSignals(False)
        self.ui.combo_out.blockSignals(False)

    def save_settings_to_file(self):
        try:
            config_data = {}
            if os.path.exists(self.config_path):
                with open(self.config_path, 'r', encoding='utf-8') as f:
                    config_data = json.load(f)

            idx_in = self.ui.combo_in.currentData()
            idx_out = self.ui.combo_out.currentData()
            if idx_in is None: idx_in = 0
            if idx_out is None: idx_out = 0

            config_data.update({
                "realtime_mode": self.ui.toggle_realtime.isChecked(),
                "auto_camera_power": self.ui.check_auto_power.isChecked(),
                "time_in_start": self.ui.time_in_start.time().toString(),
                "time_in_end": self.ui.time_in_end.time().toString(),
                "time_out_start": self.ui.time_out_start.time().toString(),
                "time_out_end": self.ui.time_out_end.time().toString(),
                "time_auto_sync": self.ui.time_auto_sync.time().toString(),
                "clear_logic_date": self.ui.date_clear_var.date().toString("yyyy-MM-dd"),
                "attendance_interval": self.ui.spin_interval.value(),
                "cam_in_index": idx_in,
                "cam_out_index": idx_out,
                "flip_h_in": self.ui.check_flip_h_in.isChecked(),
                "flip_v_in": self.ui.check_flip_v_in.isChecked(),
                "flip_h_out": self.ui.check_flip_h_out.isChecked(),
                "flip_v_out": self.ui.check_flip_v_out.isChecked(),
                "enable_fov_in": self.ui.check_fov_in.isChecked(),
                "fov_in": self.ui.slider_fov_in.value(),
                "enable_fov_out": self.ui.check_fov_out.isChecked(),
                "fov_out": self.ui.slider_fov_out.value(),
                "confidence_threshold": round(self.ui.spin_confidence.value(), 2),
                "location_name": self.ui.edit_location_name.text(),
                "latitude": self.ui.edit_latitude.text(),
                "longitude": self.ui.edit_longitude.text()
            })

            with open(self.config_path, 'w', encoding='utf-8') as f:
                json.dump(config_data, f, indent=4)
            
            self.check_auto_power_schedule()
            return True
        except Exception as e:
            print(f"Failed to save config data: {e}")
            return False

    def load_settings(self):
        if not os.path.exists(self.config_path):
            self.is_loading = False
            return
        try:
            self.is_loading = True 
            with open(self.config_path, 'r', encoding='utf-8') as f:
                data = json.load(f)

            self.ui.combo_in.blockSignals(True)
            self.ui.combo_out.blockSignals(True)

            # 1. Load Kamera
            saved_in_idx = data.get("cam_in_index")
            saved_out_idx = data.get("cam_out_index")
            if saved_in_idx is not None:
                found_in = self.ui.combo_in.findData(saved_in_idx)
                if found_in != -1: self.ui.combo_in.setCurrentIndex(found_in)
            if saved_out_idx is not None:
                found_out = self.ui.combo_out.findData(saved_out_idx)
                if found_out != -1: self.ui.combo_out.setCurrentIndex(found_out)

            is_realtime = data.get("realtime_mode", False)
            self.ui.toggle_realtime.setChecked(is_realtime)
            self.ui.check_auto_power.setChecked(data.get("auto_camera_power", False))
            self.handle_realtime_ui_state(is_realtime)

            self.ui.time_in_start.setTime(QTime.fromString(data.get("time_in_start", "08:00:00")))
            self.ui.time_in_end.setTime(QTime.fromString(data.get("time_in_end", "10:00:00")))
            self.ui.time_out_start.setTime(QTime.fromString(data.get("time_out_start", "15:00:00")))
            self.ui.time_out_end.setTime(QTime.fromString(data.get("time_out_end", "18:00:00")))

            self.ui.time_auto_sync.setTime(QTime.fromString(data.get("time_auto_sync", "23:59:00")))
            saved_date = data.get("clear_logic_date")
            if saved_date:
                self.ui.date_clear_var.setDate(QDate.fromString(saved_date, "yyyy-MM-dd"))

            self.ui.spin_interval.setValue(data.get("attendance_interval", 30))
            self.ui.spin_confidence.setValue(data.get("confidence_threshold", 0.50))
            
            self.ui.check_fov_in.setChecked(data.get("enable_fov_in", False))
            self.ui.slider_fov_in.setValue(data.get("fov_in", 90))
            self.ui.check_fov_out.setChecked(data.get("enable_fov_out", False))
            self.ui.slider_fov_out.setValue(data.get("fov_out", 90))
            
            self.ui.check_flip_h_in.setChecked(data.get("flip_h_in", False))
            self.ui.check_flip_v_in.setChecked(data.get("flip_v_in", False))
            self.ui.check_flip_h_out.setChecked(data.get("flip_h_out", False))
            self.ui.check_flip_v_out.setChecked(data.get("flip_v_out", False))

            self.ui.edit_location_name.setText(data.get("location_name", ""))
            self.ui.edit_latitude.setText(data.get("latitude", ""))
            self.ui.edit_longitude.setText(data.get("longitude", ""))

            self.ui.combo_in.blockSignals(False)
            self.ui.combo_out.blockSignals(False)
            self.ui.handle_fov_ui_state() 
            
            self.is_loading = False 
            print("[SYSTEM] Settings loaded and UI synced successfully.")
            
        except Exception as e:
            print(f"Error loading config: {e}")
            self.is_loading = False

    def apply_to_system(self):
        if self.is_loading: return

        idx_in = self.ui.combo_in.currentData()
        idx_out = self.ui.combo_out.currentData()

        # Update Thread Kamera Masuk
        if hasattr(self.main_window, 'thread_in') and idx_in is not None:
            self.main_window.thread_in.camera_index = idx_in
            self.main_window.thread_in.fov_degree = self.ui.slider_fov_in.value() if self.ui.check_fov_in.isChecked() else None
            self.main_window.thread_in.flip_h = self.ui.check_flip_v_in.isChecked() 
            self.main_window.thread_in.flip_v = self.ui.check_flip_h_in.isChecked()

        # Update Thread Kamera Keluar
        if hasattr(self.main_window, 'thread_out') and idx_out is not None:
            self.main_window.thread_out.camera_index = idx_out
            self.main_window.thread_out.fov_degree = self.ui.slider_fov_out.value() if self.ui.check_fov_out.isChecked() else None
            self.main_window.thread_out.flip_h = self.ui.check_flip_v_out.isChecked()
            self.main_window.thread_out.flip_v = self.ui.check_flip_h_out.isChecked()

        # Update Logic Absensi
        if hasattr(self.main_window, 'attendance_logic'):
            self.main_window.attendance_logic.confidence_threshold = self.ui.spin_confidence.value()
            self.main_window.attendance_logic.interval_seconds = self.ui.spin_interval.value()

    def check_auto_power_schedule(self):
        if not self.ui.check_auto_power.isChecked(): 
            return
        
        now = QTime.currentTime()
        sync_time = self.ui.time_auto_sync.time()
        # Tambah 5 menit (300 detik)
        shutdown_cam_time = sync_time.addSecs(300) 
        
        is_in_range = (self.ui.time_in_start.time() <= now <= self.ui.time_in_end.time())
        is_out_range = (self.ui.time_out_start.time() <= now <= self.ui.time_out_end.time())
        is_after_shutdown = (now >= shutdown_cam_time and now > self.ui.time_out_end.time())

        if is_after_shutdown or not (is_in_range or is_out_range):
            if hasattr(self.main_window, 'stop_all_cameras'):
                self.main_window.stop_all_cameras()
        else:
            if hasattr(self.main_window, 'start_all_cameras'):
                self.main_window.start_all_cameras()

    def validate_time_ranges(self):
        in_s, in_e = self.ui.time_in_start.time(), self.ui.time_in_end.time()
        out_s, out_e = self.ui.time_out_start.time(), self.ui.time_out_end.time()
        
        if in_s >= in_e or out_s >= out_e:
            msg = QMessageBox(self.ui)
            msg.setIcon(QMessageBox.Warning)
            msg.setWindowTitle("Invalid Range")
            msg.setText("Waktu Mulai harus lebih awal dari Waktu Selesai.")
            msg.setStyleSheet("")  # ← reset style biar tidak hitam
            msg.exec_()
            return False

        if (in_s < out_e) and (in_e > out_s):
            msg = QMessageBox(self.ui)
            msg.setIcon(QMessageBox.Critical)
            msg.setWindowTitle("Conflict")
            msg.setText("Rentang waktu Clock-In dan Clock-Out tidak boleh bertabrakan!")
            msg.setStyleSheet("")
            msg.exec_()
            return False

        return True

    def save_time_settings(self):
        if not self.validate_time_ranges(): return 
        self.apply_to_system() 
        if self.save_settings_to_file():
            QMessageBox.information(self.ui, "Saved", "Pengaturan waktu absensi berhasil diperbarui!")

    def save_camera_settings(self):
        self.is_loading = False 
        self.apply_to_system() 
        if self.save_settings_to_file():
            if hasattr(self.main_window, 'update_camera_status_labels'):
                self.main_window.update_camera_status_labels()
            QMessageBox.information(self.ui, "Applied", "Pengaturan kamera berhasil disimpan!")

    def save_location_settings(self):
        if self.save_settings_to_file():
            QMessageBox.information(self.ui, "Saved", "Pengaturan lokasi berhasil disimpan!")

    def save_data_settings(self):
        self.is_loading = False
        if self.save_settings_to_file():
            QMessageBox.information(self.ui, "Success", "Konfigurasi data (Sync & Clear Date) berhasil disimpan!")
        else:
            QMessageBox.critical(self.ui, "Error", "Gagal menyimpan konfigurasi data.")