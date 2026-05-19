import cv2, datetime, traceback, os, time, numpy as np, json
from pygame import mixer  
from PyQt5.QtCore import Qt, QTimer, QTime
from PyQt5.QtGui import *
from PyQt5.QtWidgets import QMessageBox, QSizePolicy
from core.attendance_worker import AttendanceWorker
from core.fetch_worker import LogFetchWorker
from core.sync_worker import SyncWorker 

class AttendanceLogic:
    def __init__(self, ui):
        self.ui = ui
        self.main = ui
        self.config_path = self.ui.server_controller.config_path
        
        self.active_workers = [] 
        self.persistence_trackers = {"IN": {}, "OUT": {}} 
        self.is_syncing = False 
        
        mixer.init()
        self.sound_path = os.path.join(os.getcwd(), "assets", "sounds", "attendance-sound.mp3")
        self.attendance_sound = None
        if os.path.exists(self.sound_path):
            try:
                self.attendance_sound = mixer.Sound(self.sound_path)
            except Exception as e:
                print(f"[AUDIO] Error loading sound: {e}")

        self.sync_timer = QTimer()
        self.sync_timer.timeout.connect(self.run_auto_sync_check)
        self.sync_timer.start(60000)

        # QTimer.singleShot(100, self.check_overall_status)

    def run_auto_sync_check(self):
        if self.is_syncing: return
        if hasattr(self.main, 'server_controller'):
            if self.main.server_controller.should_start_sync():
                self.start_mass_sync()

    def start_mass_sync(self):
        print("[SYSTEM] Memulai Sinkronisasi Massal B-Last via Worker...")
        self.is_syncing = True
        self.sync_worker = SyncWorker(self.main.server_controller)
        self.sync_worker.finished_signal.connect(self.on_sync_finished)
        self.sync_worker.start()

    def on_sync_finished(self, success, count):
        self.is_syncing = False
        if success and count > 0:
            print(f"[SYSTEM] Sync Selesai! {count} data B-Last terkirim.")
            self.load_logs()
        elif not success:
            print("[SYSTEM] Sync Gagal: Kendala koneksi ke VPS.")

    def handle_camera_process(self, frame, results, mode="IN"):
        if frame is None or not hasattr(frame, 'shape'): return
        if self.main.stacked_widget.currentIndex() != 0: return 
        
        now_dt = datetime.datetime.now()
        today_str = now_dt.strftime('%Y-%m-%d')
        p_set = self.main.page_setting
        
        is_realtime_mode = p_set.toggle_realtime.isChecked()
        conf_threshold_val = p_set.spin_confidence.value() * 100 
        interval_seconds = getattr(p_set.spin_interval, 'value', lambda: 30)()

        if not hasattr(self, 'current_cache_date') or self.current_cache_date != today_str:
            self.main.server_controller.refresh_time_cache()
            self.current_cache_date = today_str

        work_cache = self.main.server_controller.current_data_cache

        for res in results:
            bbox = res.get('bbox')
            if not bbox: continue
            
            current_conf = res.get('confidence', 0)
            u_id = str(res.get('userId'))
            
            if u_id == "None" or current_conf < conf_threshold_val:
                self._draw_face(frame, bbox, "Unknown", current_conf, (127, 127, 127))
                continue

            name = res.get('name', 'Unknown')
            work_duration = work_cache.get(u_id, {}).get("effective_work_hms", "00:00:00")  

            if is_realtime_mode:
                is_in_range = True
            else:
                now_qtime = QTime.currentTime()
                if mode == "IN": start, end = p_set.time_in_start.time(), p_set.time_in_end.time()
                else: start, end = p_set.time_out_start.time(), p_set.time_out_end.time()
                is_in_range = (start <= now_qtime <= end)

            color = (0, 0, 255)
            status_tag = ""
            should_trigger = False

            if is_in_range:
                color = (0, 255, 0) # Hijau
                last_time = self.persistence_trackers[mode].get(u_id)
                
                if last_time is not None:
                    time_diff = (now_dt - last_time).total_seconds()
                    if time_diff < 10.0:
                        status_tag = ""
                    elif time_diff < interval_seconds: 
                        color = (255, 165, 0) # Oranye
                        status_tag = " (LOCKED)"
                    else:
                        should_trigger = True
                else:
                    should_trigger = True

            self._draw_face(frame, bbox, name, current_conf, color, status_tag, extra_info=work_duration)

            if should_trigger:
                self.persistence_trackers[mode][u_id] = now_dt
                self.trigger_attendance_worker(res, frame.copy(), current_conf, mode, is_realtime_mode)

        target_label = self.ui.view_in if mode == "IN" else self.ui.view_out
        pixmap = self.ui.convert_cv_to_pixmap(frame, target_label)
        target_label.setPixmap(pixmap)

    def trigger_attendance_worker(self, res, snap_frame, conf, mode, is_realtime):
        status_text = "CLOCK-IN" if mode == "IN" else "CLOCK-OUT"
        worker_mode = f"REALTIME-{status_text}" if is_realtime else status_text

        worker = AttendanceWorker(
            controller=self.main.server_controller,
            res=res,
            full_frame=snap_frame,
            confidence=conf,
            mode=worker_mode
        )
        
        self.active_workers.append(worker)
        worker.finished_signal.connect(lambda resp, n=res.get('name'): self.on_attendance_finished(resp, n, status_text))
        worker.finished.connect(lambda w=worker: self.active_workers.remove(w) if w in self.active_workers else None)
        worker.start()

    def on_attendance_finished(self, api_res, name, status_display):
        is_success = api_res.get('success', False)
        is_b_path = api_res.get('mode') == "B_REPLACE"
        confirmed_name = api_res.get('name', name)

        if is_success or is_b_path:
            if not api_res.get('silent'):
                self.play_attendance_sound()
                self.show_success_banner(confirmed_name)
            
            if not is_b_path:
                QTimer.singleShot(1000, self.fetch_and_update_table)

    def show_success_banner(self, name):
        if hasattr(self.ui, 'status_bar'):
            self.is_showing_banner = True
            self.ui.status_bar.setText(f"SUCCESS: {name}")
            self.ui.status_bar.setStyleSheet("""
                QLabel {
                    background-color: #27ae60; color: white; font-size: 38px; 
                    font-weight: bold; border-radius: 15px;
                }
            """)
            self.ui.status_bar.show()
            QTimer.singleShot(5000, self.reset_last_log_style)

    def _draw_face(self, frame, bbox, name, conf, color, tag="", extra_info=""):
        x1, y1, x2, y2 = map(int, bbox)
        
        cv2.rectangle(frame, (x1, y1), (x2, y2), color, 3)
                
        label_main = f"{name} {int(conf)}%{tag}"
        cv2.putText(frame, label_main, (x1, y1 - 45), 
                    cv2.FONT_HERSHEY_SIMPLEX, 0.7, color, 2)
        
        if extra_info:
            work_text = f"Work Duration: {extra_info}"
            cv2.putText(frame, work_text, (x1 + 1, y1 - 14), 
                        cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 0, 0), 2) 
            
            cv2.putText(frame, work_text, (x1, y1 - 15), 
                        cv2.FONT_HERSHEY_SIMPLEX, 0.6, color, 2)
            
    def fetch_and_update_table(self):
        try:
            self.log_worker = LogFetchWorker(self.main.server_controller)
            self.log_worker.finished_signal.connect(self._handle_table_results)
            self.log_worker.start()
        except: pass

    def _handle_table_results(self, logs):
        if hasattr(self.ui, 'update_recent_table'):
            self.ui.update_recent_table(logs)

    def load_logs(self):
        self.fetch_and_update_table()

    def reset_last_log_style(self):
        if hasattr(self.ui, 'status_bar'):
            self.is_showing_banner = False
            self.ui.status_bar.setText("STATUS IDLE")
            self.ui.status_bar.setStyleSheet("""
                QLabel {
                    background-color: rgba(0, 0, 0, 100); 
                    color: white; 
                    font-size: 28px; 
                    font-weight: bold; 
                    border-radius: 15px; 
                    border: 2px solid white;
                }
            """)

    def play_attendance_sound(self):
        if self.attendance_sound:
            self.attendance_sound.play()

    def toggle_camera_in(self):
        if not self.main.thread_in.isRunning():
            self.sync_thread_settings(self.main.thread_in, "IN")
            self.main.thread_in.start()
            self.ui.btn_toggle_in.setText("STOP CLOCK-IN")
            self.ui.btn_toggle_in.setStyleSheet("background: #b91c1c; color: white; font-weight: bold; font-size: 18px; border-radius: 12px;")
        else:
            self.main.thread_in.stop()
            self.ui.view_in.setText("STANDBY")
            self.ui.btn_toggle_in.setText("START CLOCK-IN")
            self.ui.btn_toggle_in.setStyleSheet("background: #f39c12; color: white; font-weight: bold; font-size: 18px; border-radius: 12px;")
        # self.check_overall_status()

    def toggle_camera_out(self):
        if not self.main.thread_out.isRunning():
            self.sync_thread_settings(self.main.thread_out, "OUT")
            self.main.thread_out.start()
            self.ui.btn_toggle_out.setText("STOP CLOCK-OUT")
            self.ui.btn_toggle_out.setStyleSheet("background: #b91c1c; color: white; font-weight: bold; font-size: 18px; border-radius: 12px;")
        else:
            self.main.thread_out.stop()
            self.ui.view_out.setText("STANDBY")
            self.ui.btn_toggle_out.setText("START CLOCK-OUT")
            self.ui.btn_toggle_out.setStyleSheet("background: #f39c12; color: white; font-weight: bold; font-size: 18px; border-radius: 12px;")
        # self.check_overall_status()

    def sync_thread_settings(self, thread, mode="IN"):
        if os.path.exists(self.config_path):
            try:
                with open(self.config_path, 'r', encoding='utf-8') as f:
                    data = json.load(f)
                    pref = "_in" if mode == "IN" else "_out"
                    thread.camera_index = data.get(f"cam{pref}_index", 0)
                    thread.flip_h = data.get(f"flip_v{pref}", False)
                    thread.flip_v = data.get(f"flip_h{pref}", False)
                    thread.fov_degree = data.get(f"fov{pref}") if data.get(f"enable_fov{pref}") else None
            except: pass
    
    def sync_button_states(self):
        for mode, thread, btn in [("IN", self.main.thread_in, self.ui.btn_toggle_in), 
                                  ("OUT", self.main.thread_out, self.ui.btn_toggle_out)]:
            if thread.isRunning():
                btn.setText(f"STOP CLOCK-{mode}")
                btn.setStyleSheet("background: #b91c1c; color: white; font-weight: bold; font-size: 18px; border-radius: 12px;")
            else:
                btn.setText(f"START CLOCK-{mode}")
                btn.setStyleSheet("background: #f39c12; color: white; font-weight: bold; font-size: 18px; border-radius: 12px;")

    # def check_overall_status(self):
    #     if not hasattr(self.ui, 'status_bar'): return
    #     is_in = self.main.thread_in.isRunning()
    #     is_out = self.main.thread_out.isRunning()
    #     base = "color: white; font-size: 28px; font-weight: bold; border-radius: 15px; border: 2px solid white;"
        
    #     if is_in or is_out:
    #         text = f"STATUS: {'CLOCK-IN & OUT' if is_in and is_out else 'CLOCK-IN' if is_in else 'CLOCK-OUT'} ACTIVE"
    #         self.ui.status_bar.setText(text)
    #         self.ui.status_bar.setStyleSheet(f"background-color: #f39c12; {base}")
    #     else:
    #         self.ui.status_bar.setText("SYSTEM IDLE")
    #         self.ui.status_bar.setStyleSheet(f"background-color: rgba(0, 0, 0, 100); {base}")
        
