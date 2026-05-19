import os
import cv2
import numpy as np  
from PyQt5.QtWidgets import QMessageBox, QFileDialog, QWidget, QHBoxLayout, QPushButton, QTableWidgetItem, QLabel
from PyQt5.QtCore import QTimer, Qt, QThread, pyqtSignal, QObject
from PyQt5.QtGui import QPixmap, QCursor, QImage
from components.images_viewer import ImagePreviewDialog
from core.register_worker import ApiWorker

class EmployeeLogic:
    def __init__(self, ui_component):
        self.ui = ui_component
        self.main_window = ui_component.main_window
        
        # Thread Management
        self.api_thread = None
        self.api_worker = None

        self.search_timer = QTimer()
        self.search_timer.setSingleShot(True)
        self.search_timer.timeout.connect(self.perform_search)

    def on_search_text_changed(self, text):
        if " - " in text or not text.strip():
            self.search_timer.stop()
            return
        self.search_timer.start(400) 

    def perform_search(self):
        search_query = self.ui.user_selector.currentText()
        if " - " in search_query: return
        
        users = self.main_window.server_controller.search_users(search_query)
        current_typing = self.ui.user_selector.currentText()
        
        self.ui.user_selector.blockSignals(True)
        self.ui.user_selector.clear()
        
        if users:
            for user in users:
                u_id = str(user.get('userId'))
                u_name = user.get('userFullName') or user.get('name') or "Unknown"
                self.ui.user_selector.addItem(f"{u_id} - {u_name}", u_id)
            
            self.ui.user_selector.setEditText(current_typing)
            self.ui.user_selector.blockSignals(False)
            self.ui.user_selector.showPopup()
            
            # Reset mode agar tombol Register nyala saat cari user baru
            if hasattr(self.ui, 'set_update_mode'):
                self.ui.set_update_mode(False)
        else:
            self.ui.user_selector.blockSignals(False)

    def set_selector_to_user(self, u_id, u_name):
        self.ui.user_selector.blockSignals(True)
        self.ui.user_selector.clear()
        label = f"{u_id} - {u_name}"
        self.ui.user_selector.addItem(label, u_id)
        self.ui.user_selector.setEditText(label)
        self.ui.user_selector.setCurrentIndex(0)
        self.ui.user_selector.blockSignals(False)

    def handle_table_click(self, row, col):
        try:
            name_item = self.ui.table_user.item(row, 1)
            if not name_item: return
            u_id = name_item.data(Qt.UserRole)
            u_name = name_item.text()

            if col == 0:
                photo_path = os.path.join(self.main_window.server_controller.photo_dir, f"{u_id}.jpg")
                if os.path.exists(photo_path):
                    dialog = ImagePreviewDialog(QPixmap(photo_path), f"Images Master: {u_name}", self.ui)
                    dialog.exec_()
                return
            
            self.set_selector_to_user(u_id, u_name)
        except Exception as e:
            print(f"[DEBUG] Error Click Tabel: {e}")

    def load_all_users_to_table(self):
        try:
            users = self.main_window.server_controller.get_all_model_photos()
            self.ui.table_user.setRowCount(0)
            if not users: return

            for user in users:
                row = self.ui.table_user.rowCount()
                self.ui.table_user.insertRow(row)
                self.ui.table_user.setRowHeight(row, 80)
                
                u_id = str(user.get('userId'))
                full_name = user.get('userFullName') or "-"
                dept_name = (user.get('department') or {}).get('departmentName') or "-"
                pos_name = (user.get('position') or {}).get('positionName') or "-"
                
                pic_label = QLabel()
                pic_label.setAlignment(Qt.AlignCenter)
                pic_label.setCursor(QCursor(Qt.PointingHandCursor))
                
                photo_path = os.path.join(self.main_window.server_controller.photo_dir, f"{u_id}.jpg")
                if os.path.exists(photo_path):
                    pic_label.setPixmap(QPixmap(photo_path).scaled(70, 70, Qt.KeepAspectRatio, Qt.SmoothTransformation))
                else:
                    pic_label.setText("NO IMAGE")
                    pic_label.setStyleSheet("color: gray; font-size: 10px;")
                
                self.ui.table_user.setCellWidget(row, 0, pic_label)

                name_item = QTableWidgetItem(full_name)
                name_item.setData(Qt.UserRole, u_id) 
                name_item.setTextAlignment(Qt.AlignCenter)
                self.ui.table_user.setItem(row, 1, name_item)
                dept_item = QTableWidgetItem(dept_name)
                dept_item.setTextAlignment(Qt.AlignCenter)
                self.ui.table_user.setItem(row, 2, dept_item)
                pos_item = QTableWidgetItem(pos_name)
                pos_item.setTextAlignment(Qt.AlignCenter)
                self.ui.table_user.setItem(row, 3, pos_item)

                act_widget = QWidget()
                act_lay = QHBoxLayout(act_widget); act_lay.setContentsMargins(5, 5, 5, 5); act_lay.setSpacing(5);act_lay.setAlignment(Qt.AlignCenter)

                btn_e = QPushButton("Edit")
                btn_e.setStyleSheet("background: #f39c12; color: white; border-radius: 4px; padding: 4px; font-weight: bold;")
                btn_e.setCursor(Qt.PointingHandCursor)
                btn_e.clicked.connect(lambda _, id=u_id, nm=full_name: self.handle_edit_preview(id, nm))
                act_lay.addWidget(btn_e)

                btn_d = QPushButton("Del")
                btn_d.setStyleSheet("background: #e74c3c; color: white; border-radius: 4px; padding: 4px; font-weight: bold;")
                btn_d.setCursor(Qt.PointingHandCursor)
                btn_d.clicked.connect(lambda _, id=u_id: self.handle_delete(id))
                act_lay.addWidget(btn_d)

                self.ui.table_user.setCellWidget(row, 4, act_widget)
        except Exception as e:
            print(f"[ERROR-TABLE-LOAD] {e}")

    def handle_edit_preview(self, u_id, name):
        self.set_selector_to_user(u_id, name)
        if hasattr(self.ui, 'set_update_mode'):
            self.ui.set_update_mode(True)
        QMessageBox.information(self.ui, "Edit Mode", 
                                f"User: {name}\n\nTake image first or upload file image,\nthen press button 'Update Existing Photo'.")

    def handle_update_employee(self):
        self._execute_api_call("PUT")

    def handle_register(self):
        self._execute_api_call("POST")

    def _execute_api_call(self, method):
        try:
            u_id = self.ui.user_selector.currentData()
            if not u_id:
                QMessageBox.warning(self.ui, "Warning", "Select user first!")
                return

            frame = None
            if self.ui.captured_frame is not None:
                frame = self.ui.captured_frame
            elif self.ui.selected_file_path:
                frame = cv2.imread(self.ui.selected_file_path)

            if frame is None:
                QMessageBox.warning(self.ui, "No Image", "Take photo first or upload file image!")
                return

            self.ui.setEnabled(False) # Disable UI biar user gak klik berkali-kali
            
            self.api_thread = QThread()
            self.api_worker = ApiWorker(method, self.main_window.server_controller, u_id, frame, self.main_window.engine)
            self.api_worker.moveToThread(self.api_thread)

            self.api_thread.started.connect(self.api_worker.run)
            self.api_worker.finished.connect(self.on_api_finished)
            self.api_worker.finished.connect(self.api_thread.quit)
            self.api_worker.finished.connect(self.api_worker.deleteLater)
            self.api_thread.finished.connect(self.api_thread.deleteLater)

            self.api_thread.start()

        except Exception as e:
            QMessageBox.critical(self.ui, "Error", f"Fatal Error: {str(e)}")
            self.ui.setEnabled(True)

    def on_api_finished(self, res):
        self.ui.setEnabled(True) # Re-enable UI
        
        if res.get('success'):
            QMessageBox.information(self.ui, "Success", res.get('message', "Process completed."))
            if hasattr(self.ui, 'set_update_mode'):
                self.ui.set_update_mode(False)
            
            self.handle_retake()
            self.load_all_users_to_table()
            self.main_window.engine.load_known_faces()
        else:
            error_msg = res.get('message', "Failed to process.")
            QMessageBox.warning(self.ui, "Gagal", error_msg)

    def handle_delete(self, u_id):
        if QMessageBox.question(self.ui, "Delete", f"Delete User {u_id}?") == QMessageBox.Yes:
            res = self.main_window.server_controller.delete_employee(u_id)
            if res.get('success'):
                self.load_all_users_to_table()
                self.main_window.engine.load_known_faces()

    def refresh_camera_list(self):
        try: self.ui.combo_camera.currentIndexChanged.disconnect()
        except: pass
        self.ui.combo_camera.clear()
        from PyQt5.QtMultimedia import QCameraInfo
        cams = QCameraInfo.availableCameras()
        if not cams:
            self.ui.combo_camera.addItem("No Camera Found", -1)
            self.ui.btn_open_cam.setEnabled(False)
        else:
            for i, cam in enumerate(cams):
                self.ui.combo_camera.addItem(cam.description(), i)
            self.ui.btn_open_cam.setEnabled(True)
        self.ui.combo_camera.currentIndexChanged.connect(self.on_camera_change)

    def on_camera_change(self):
        if self.main_window.thread_in.isRunning():
            self.stop_local_camera()
            QTimer.singleShot(500, self.toggle_local_camera)

    def toggle_local_camera(self):
        self.ui.selected_file_path = None
        self.ui.captured_frame = None
        if not self.main_window.thread_in.isRunning():
            cam_idx = self.ui.combo_camera.currentData()
            if cam_idx == -1: return
            self.main_window.thread_in.camera_index = cam_idx
            self.main_window.thread_in.frame_signal.connect(self.ui.update_preview)
            self.main_window.thread_in.start()
            self.ui.btn_open_cam.setText("STOP CAMERA")
            self.ui.btn_open_cam.setStyleSheet("background: #e74c3c; color: white; padding: 10px; font-weight: bold; border-radius: 8px;")
            self.ui.btn_capture.setVisible(True)
        else:
            self.stop_local_camera()

    def stop_local_camera(self):
        self.handle_retake()
        try: self.main_window.thread_in.frame_signal.disconnect(self.ui.update_preview)
        except: pass
        self.main_window.thread_in.stop()
        self.ui.cam_monitor.clear()
        self.ui.cam_monitor.setText("CAMERA OFF...")
        self.ui.btn_open_cam.setText("OPEN CAMERA")
        self.ui.btn_open_cam.setStyleSheet("background: #f39c12; color: white; padding: 10px; font-weight: bold; border-radius: 8px;")
        self.ui.btn_capture.setVisible(False); self.ui.btn_retake.setVisible(False)

    def handle_capture(self):
        if hasattr(self.main_window, 'current_frame') and self.main_window.current_frame is not None:
            raw_frame = self.main_window.current_frame.copy()
            h_img, w_img = raw_frame.shape[:2]
            
            faces = self.main_window.engine.recognize(raw_frame)
            if not faces:
                QMessageBox.warning(self.ui, "Capture Failed", "Wajah tidak terdeteksi!")
                return

            face = faces[0]
            x1, y1, x2, y2 = face['bbox']
            
            face_w, face_h = x2 - x1, y2 - y1
            side = max(face_w, face_h)
            padding = int(side * 0.25) 
            cx, cy = (x1 + x2) // 2, (y1 + y2) // 2
            
            nx1, ny1 = max(0, cx - (side // 2) - padding), max(0, cy - (side // 2) - padding)
            nx2, ny2 = min(w_img, cx + (side // 2) + padding), min(h_img, cy + (side // 2) + padding)
            
            cropped_face_bgr = raw_frame[ny1:ny2, nx1:nx2]
            final_face_bgr = cv2.resize(cropped_face_bgr, (500, 500), interpolation=cv2.INTER_LANCZOS4)
            
            self.ui.captured_frame = final_face_bgr
            self.ui.selected_file_path = None
            
            self.main_window.thread_in.blockSignals(True)
            rgb_display = cv2.cvtColor(final_face_bgr, cv2.COLOR_BGR2RGB)
            h_c, w_c, ch = rgb_display.shape
            q_img = QImage(rgb_display.data, w_c, h_c, ch * w_c, QImage.Format_RGB888)
            
            self.ui.cam_monitor.setPixmap(QPixmap.fromImage(q_img).scaled(
                self.ui.cam_monitor.size(), Qt.KeepAspectRatio, Qt.SmoothTransformation))
            
            self.ui.btn_capture.setVisible(False)
            self.ui.btn_retake.setVisible(True)

    def handle_retake(self):
        self.ui.captured_frame = None
        if hasattr(self.main_window, 'thread_in'):
            self.main_window.thread_in.blockSignals(False)
        self.ui.btn_capture.setVisible(True)
        self.ui.btn_retake.setVisible(False)

    def handle_upload_file(self):
        path, _ = QFileDialog.getOpenFileName(self.ui, "Select Image", "", "Images (*.jpg *.png)")
        if path: 
            self.handle_retake()
            self.ui.selected_file_path = path
            self.ui.cam_monitor.setPixmap(QPixmap(path).scaled(self.ui.cam_monitor.size(), Qt.KeepAspectRatio, Qt.SmoothTransformation))