import json, os, sys, datetime, cv2, requests, time, numpy as np
from .server_controller import ServerController
from dotenv import load_dotenv

load_dotenv()

class AttendanceController:
    def __init__(self):   
        self.server_controller = ServerController()     
        self.api_url = self.server_controller.api_url
        self.photo_dir = self.server_controller.photo_dir
        self.snapshot_dir = self.server_controller.snapshot_dir
        # self.auto_reg_dir = self.server_controller.auto_reg_dir
        self.today_log_path = self.server_controller.today_log_path
        self.replace_db = self.server_controller.replace_db
        self.times_path = self.server_controller.times_path

        self.attendance_cache = {} 
        self.base_dir = os.getcwd()
        self.current_data_cache = self.server_controller.current_data_cache

    def submit_realtime_attendance(self, res, frame, mode_manual=None, confidence=0.0):
        try:
            u_id = str(res.get('userId'))
            user_name = res.get('name', 'Unknown') 
            u_dept = res.get('department', '-')
            
            now_utc = datetime.datetime.now(datetime.timezone.utc) 
            iso_timestamp = now_utc.strftime('%Y-%m-%dT%H:%M:%S.000Z')
            now_local = now_utc.astimezone()
            now_time = now_local.strftime("%H:%M:%S")
            today_str = now_local.strftime('%Y-%m-%d')
            if not u_id or u_id == "None": 
                return {"success": False, "message": "ID Tidak Valid"}

            mode = mode_manual.replace("REALTIME-", "").upper() if mode_manual else "IN"
            st = "clockin" if mode in ["IN", "CLOCK-IN", "MASUK"] else "clockout"
            local_key = f"{today_str}_{u_id}_{st}"
            
            loc, lat, lon = self.server_controller._get_location_config()
            prefix = "clockIn" if st == "clockin" else "clockOut"

            if st == "clockin":
                self._update_work_times(u_id, user_name, "clockin", now_time)

                if local_key in self.attendance_cache:
                    print(f"[SYSTEM] Multi-In detected for {user_name}. Times updated.")
                    return {
                        "success": True, 
                        "message": "Clock-In Terdeteksi Kembali", 
                        "name": user_name, 
                        "status": "ALREADY",
                        "silent": True 
                    }
                
                photo_path = self.server_controller._save_snapshot(frame, u_id, st)
                if not photo_path: return {"success": False, "message": "Gagal simpan foto"}
                
                self.server_controller._write_to_local_json(u_id, user_name, today_str, st, photo_path, confidence)

                payload = {
                    "userId": u_id,
                    f"{prefix}Location": loc,
                    f"{prefix}At": iso_timestamp, 
                    f"{prefix}Latitude": lat,
                    f"{prefix}Longitude": lon,
                    "snapshotPath": photo_path,
                    "confidence": float(confidence/100.0 if confidence > 1.0 else confidence)
                }
                
                try:
                    url = f"{self.api_url.rstrip('/')}/camera-attendance/clock-in"
                    requests.post(url, json=payload, timeout=10)
                    return {"success": True, "message": "First Clock-In Berhasil", "name": user_name, "status": "CLOCK-IN"}
                except:
                    return {"success": True, "message": "Lokal OK, VPS Offline", "name": user_name, "status": "CLOCK-IN"}

            else: 
                in_key_check = f"{today_str}_{u_id}_clockin"
                if in_key_check not in self.attendance_cache:
                    self.attendance_cache = self.server_controller._sync_local_logs()
                    if in_key_check not in self.attendance_cache:
                        return {"success": False, "message": "Gagal: Anda belum Clock-In hari ini."}

                photo_path = self.server_controller._save_snapshot(frame, u_id, st)
                self.server_controller._update_work_times(u_id, user_name, "clockout", now_time)

                if local_key in self.attendance_cache:
                    old_data = self.attendance_cache[local_key]
                    old_snap = old_data.get("photo") if isinstance(old_data, dict) else old_data
                    self.server_controller._archive_to_replace(u_id, user_name, u_dept, confidence, today_str, old_snap)

                self.server_controller._write_to_local_json(u_id, user_name, today_str, st, photo_path, confidence)
                
                return {
                    "success": True, 
                    "message": "B-Last Updated", 
                    "name": user_name, 
                    "mode": "B_REPLACE", 
                    "status": "CLOCK-OUT"
                }

        except Exception as e:
            print(f"[ERROR] {str(e)}")
            return {"success": False, "message": str(e)}

    def submit_attendance(self, res, frame, mode_manual=None, confidence=0.0):
        try:
            is_realtime = mode_manual and "REALTIME" in mode_manual
            if not is_realtime and not self.server_controller.is_attendance_allowed():
                return {"success": False, "message": "DILUAR JADWAL", "silent": False}

            u_id = str(res.get('userId'))
            today_str = datetime.datetime.now().strftime('%Y-%m-%d')
            mode = mode_manual.replace("REALTIME-", "").upper() if mode_manual else "IN"
            st = "clockin" if mode in ["IN", "CLOCK-IN", "MASUK"] else "clockout"
            
            local_key = f"{today_str}_{u_id}_{st}"
            if local_key in self.attendance_cache:
                return {"success": False, "message": "ALREADY_LOGGED", "silent": True}

            loc, lat, lon = self.server_controller._get_location_config()
            photo = self.server_controller._save_snapshot(frame, u_id, st)
            
            pref = "clockIn" if st == "clockin" else "clockOut"
            payload = {
                "userId": u_id, 
                f"{pref}Location": loc, 
                f"{pref}Latitude": lat, 
                f"{pref}Longitude": lon, 
                "snapshotPath": photo, 
                "confidence": float(confidence/100.0 if confidence > 1.0 else confidence)
            }
            
            endpoint = 'camera-attendance/clock-in' if st=='clockin' else 'camera-attendance/clock-out'
            api_res = requests.post(f"{self.api_url.rstrip('/')}/{endpoint}", json=payload, timeout=10)

            if api_res.status_code in [200, 201]: 
                self.server_controller._write_to_local_json(u_id, today_str, st, photo)
                return {"success": True, "message": "Berhasil simpan ke VPS."}
            else:
                return {"success": False, "message": f"Server Error: {api_res.status_code}"}
        except Exception as e:
            return {"success": False, "message": str(e)}
    
    def is_attendance_allowed(self):
        try:
            with open(os.path.join(self.base_dir, "settings_config.json"), 'r') as f:
                config = json.load(f)
            now = datetime.datetime.now().time()
            t_in_start = datetime.datetime.strptime(config.get("time_in_start"), "%H:%M:%S").time()
            t_in_end   = datetime.datetime.strptime(config.get("time_in_end"), "%H:%M:%S").time()
            t_out_start= datetime.datetime.strptime(config.get("time_out_start"), "%H:%M:%S").time()
            t_out_end  = datetime.datetime.strptime(config.get("time_out_end"), "%H:%M:%S").time()
            return (t_in_start <= now <= t_in_end) or (t_out_start <= now <= t_out_end)
        except: return True
    
    def _update_work_times(self, u_id, name, status, timestamp):
        times_path = os.path.join(self.base_dir, "Times.json")
        today = datetime.datetime.now().strftime('%Y-%m-%d')
        
        data = {}
        if os.path.exists(times_path):
            try:
                with open(times_path, 'r') as f: data = json.load(f)
            except: pass

        if today not in data: data[today] = {}
        if u_id not in data[today]:
            data[today][u_id] = {
                "name": name,
                "first_a": None,
                "last_b": None,
                "total_gap_minutes": 0,
                "gap_history": [],
                "last_status": None,
                "last_timestamp": None
            }

        user_data = data[today][u_id]
        fmt = "%H:%M:%S"
        now_ts = datetime.datetime.strptime(timestamp, fmt)

        if status == "clockin":
            if user_data["first_a"] is None:
                user_data["first_a"] = timestamp
            
            elif user_data["last_status"] == "clockout":
                prev_b_time = user_data["last_timestamp"]
                prev_b_ts = datetime.datetime.strptime(prev_b_time, fmt)
                
                gap_min = round((now_ts - prev_b_ts).total_seconds() / 60, 2)
                
                user_data["gap_history"].append({
                    "gap_start_at": prev_b_time, # Waktu pas B (Out)
                    "gap_end_at": timestamp,     # Waktu pas A (In) sekarang
                    "duration_minutes": gap_min
                })
                
                user_data["total_gap_minutes"] += gap_min

            user_data["last_status"] = "clockin"

        elif status == "clockout":
            user_data["last_b"] = timestamp
            user_data["last_status"] = "clockout"

        user_data["last_timestamp"] = timestamp

        if user_data["first_a"] and user_data["last_b"]:
            a = datetime.datetime.strptime(user_data["first_a"], fmt)
            b = datetime.datetime.strptime(user_data["last_b"], fmt)
            total_raw_min = (b - a).total_seconds() / 60
            effective_min = max(0, total_raw_min - user_data["total_gap_minutes"])
            
            user_data["effective_work_minutes"] = round(effective_min, 2)
            user_data["effective_work_hms"] = str(datetime.timedelta(minutes=effective_min)).split(".")[0]

        with open(times_path, 'w') as f:
            json.dump(data, f, indent=4)
    
    def get_today_logs(self):
        try:
            t = datetime.datetime.now().strftime("%Y-%m-%d")
            r = requests.get(f"{self.api_url.strip('/')}/camera-attendance", params={"start": t, "end": t}, timeout=5)
            return self._flatten_attendance_data(r.json().get('data', {}).get('data', [])) if r.status_code == 200 else []
        except: return []
    
    