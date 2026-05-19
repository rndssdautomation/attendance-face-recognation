import json, os, sys, datetime, cv2, requests, time, numpy as np
from dotenv import load_dotenv

load_dotenv()

class ServerController:
    def __init__(self):
        self.api_url = os.getenv("API_COMPUTER_VISION")
        self.base_dir = os.path.dirname(sys.executable) if getattr(sys, 'frozen', False) else os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        
        self.photo_dir = os.path.join(self.base_dir, "data", "photos")
        self.snapshot_dir = os.path.join(self.base_dir, "data", "snapshots")
        # self.auto_reg_dir = os.path.join(self.base_dir, "data", "auto_register")
        self.today_log_path = os.path.join(self.base_dir, "utils", "today_logs.json")
        self.replace_db = os.path.join(self.base_dir, "data_replace.json")
        self.times_path = os.path.join(self.base_dir, "times.json")
        self.config_path = os.path.join(self.base_dir, "settings_config.json")
    
        # for d in [self.photo_dir, self.snapshot_dir, self.auto_reg_dir]: 
        #     os.makedirs(d, exist_ok=True)
            
        self.attendance_cache = self._sync_local_logs()
        self.last_attempt_time = {}

        self.current_data_cache = {}
        self.refresh_time_cache()

    def _get_location_config(self):
        loc, lat, lon = "Office", 0.0, 0.0
        try:
            with open(os.path.join(self.config_path), 'r') as f:
                c = json.load(f)
                loc, lat, lon = c.get("location_name", loc), float(c.get("latitude", 0)), float(c.get("longitude", 0))
        except: pass
        return loc, lat, lon

    def _save_snapshot(self, frame, u_id, suffix):
        if frame is None:
            print("[ERROR] Frame is None")
            return None
        
        filename = f"{datetime.datetime.now().strftime('%Y-%m-%d_%H-%M-%S')}_{u_id}_{suffix}.jpg"
        path = os.path.abspath(os.path.join(self.snapshot_dir, filename))

        success = cv2.imwrite(path, frame)

        if not success:
            print(f"[ERROR] Gagal save snapshot ke: {path}")
            return None
        else:
            print(f"[SUCCESS] Snapshot saved: {path}")

        return path.replace("\\", "/")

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
            
            loc, lat, lon = self._get_location_config()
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
                
                photo_path = self._save_snapshot(frame, u_id, st)
                if not photo_path: return {"success": False, "message": "Gagal simpan foto"}
                
                self._write_to_local_json(u_id, user_name, today_str, st, photo_path, confidence)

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
                    self.attendance_cache = self._sync_local_logs()
                    if in_key_check not in self.attendance_cache:
                        return {"success": False, "message": "Gagal: Anda belum Clock-In hari ini."}

                photo_path = self._save_snapshot(frame, u_id, st)
                self._update_work_times(u_id, user_name, "clockout", now_time)

                if local_key in self.attendance_cache:
                    old_data = self.attendance_cache[local_key]
                    old_snap = old_data.get("photo") if isinstance(old_data, dict) else old_data
                    self._archive_to_replace(u_id, user_name, u_dept, confidence, today_str, old_snap)

                self._write_to_local_json(u_id, user_name, today_str, st, photo_path, confidence)
                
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

    def sync_all_b_to_server(self):
        now_dt = datetime.datetime.now()
        today = now_dt.strftime('%Y-%m-%d')
        sync_count = 0
        loc, lat, lon = self._get_location_config()

        today_logs = {}
        if os.path.exists(self.today_log_path):
            try:
                with open(self.today_log_path, 'r') as f:
                    log_data = json.load(f)
                    if log_data.get("date") == today:
                        today_logs = log_data.get("logs", {})
            except: pass

        times_data = {}
        if os.path.exists(self.times_path):
            try:
                with open(self.times_path, 'r') as f:
                    times_data = json.load(f).get(today, {})
            except: pass

        for u_id, user_times in times_data.items():
            actual_last_out = user_times.get("last_clockout")
            if not actual_last_out:
                continue

            log_key = f"{today}_{u_id}_clockout"
            log_entry = today_logs.get(log_key, {})
            photo_name = log_entry.get("photo")

            if not photo_name:
                print(f"[SYNC SKIP] User {u_id} tidak ada foto clockout di logs.")
                continue

            full_photo_path = os.path.join(self.snapshot_dir, photo_name).replace("\\", "/")

            work_min = user_times.get("effective_work_minutes", 0)
            
            try:
                local_dt = datetime.datetime.strptime(f"{today} {actual_last_out}", "%Y-%m-%d %H:%M:%S")
                iso_clockout = (local_dt - datetime.timedelta(hours=7)).strftime('%Y-%m-%dT%H:%M:%S.000Z')
            except:
                iso_clockout = f"{today}T{actual_last_out}.000Z"

            payload = {
                "userId": u_id,
                "clockOutLocation": loc,
                "clockOutAt": iso_clockout,
                "clockOutLatitude": float(lat),
                "clockOutLongitude": float(lon),
                "snapshotPath": full_photo_path,
                "confidence": float(log_entry.get("confidence", 0.0)),
                "workDuration": round(work_min / 60, 2)
            }

            try:
                url = f"{self.api_url.rstrip('/')}/camera-attendance/clock-out"
                r = requests.post(url, json=payload, timeout=15)
                if r.status_code in [200, 201]:
                    sync_count += 1
                    print(f"[SYNC SUCCESS] {user_times.get('name')} | Out: {actual_last_out}")
            except Exception as e:
                print(f"[SYNC ERROR] {u_id}: {e}")

        return sync_count > 0
    
    def submit_attendance(self, res, frame, mode_manual=None, confidence=0.0):
        try:
            is_realtime = mode_manual and "REALTIME" in mode_manual
            if not is_realtime and not self.is_attendance_allowed():
                return {"success": False, "message": "DILUAR JADWAL", "silent": False}

            u_id = str(res.get('userId'))
            today_str = datetime.datetime.now().strftime('%Y-%m-%d')
            mode = mode_manual.replace("REALTIME-", "").upper() if mode_manual else self.determine_mode()
            st = "clockin" if mode in ["IN", "CLOCK-IN", "MASUK"] else "clockout"
            
            local_key = f"{today_str}_{u_id}_{st}"
            if local_key in self.attendance_cache:
                return {"success": False, "message": "ALREADY_LOGGED", "silent": True}

            loc, lat, lon = self._get_location_config()
            photo = self._save_snapshot(frame, u_id, st)
            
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
                self._write_to_local_json(u_id, today_str, st, photo)
                return {"success": True, "message": "Berhasil simpan ke VPS."}
            else:
                return {"success": False, "message": f"Server Error: {api_res.status_code}"}
        except Exception as e:
            return {"success": False, "message": str(e)}
    
    def _archive_to_replace(self, u_id, name, dept, conf, date_str, old_snapshot):
        replace_data = []
        if os.path.exists(self.replace_db):
            try:
                with open(self.replace_db, 'r') as f: 
                    replace_data = json.load(f)
            except: 
                pass
        
        conf_val = float(conf/100.0 if conf > 1.0 else conf)
        replace_data.append({
            "userId": u_id,
            "name": name,
            "department": dept,
            "confidence": conf_val,
            "date": date_str,
            "replaced_snapshot": old_snapshot,
            "replaced_at": datetime.datetime.now().strftime("%H:%M:%S")
        })
        
        with open(self.replace_db, 'w') as f:
            json.dump(replace_data, f, indent=4)

    def _sync_local_logs(self):
        today = datetime.datetime.now().strftime('%Y-%m-%d')
        if os.path.exists(self.today_log_path):
            try:
                with open(self.today_log_path, 'r') as f:
                    data = json.load(f)
                if data.get("date") == today: return data.get("logs", {})
            except: pass
        self._reset_today_logs(today)
        return {}

    def _reset_today_logs(self, date_str):
        try:
            with open(self.today_log_path, 'w') as f:
                json.dump({"date": date_str, "logs": {}}, f, indent=4)
            self.attendance_cache = {}
        except: pass
    
    def _reset_times_logs(self, date_str):
        try:
            with open(self.times_path, 'w') as f:
                json.dump({date_str: {}}, f, indent=4)
            print(f"[SYSTEM] times.json telah di-reset untuk tanggal baru: {date_str}")
        except Exception as e:
            print(f"[ERROR] Gagal reset times.json: {e}")

    def _reset_replace_logs(self, date_str):
        try:
            with open(self.replace_db, 'w') as f:
                json.dump({date_str: []}, f, indent=4)
            print(f"[SYSTEM] data_replace.json di-reset ke tanggal: {date_str}")
        except:
            pass

    def _write_to_local_json(self, u_id, name, date_str, suffix, photo_path, confidence=0.0):
        key = f"{date_str}_{u_id}_{suffix}"
        conf_val = float(confidence/100.0 if confidence > 1.0 else confidence)
        
        self.attendance_cache[key] = {
            "name": name,
            "photo": os.path.basename(photo_path) if photo_path else None,
            "confidence": conf_val,
            "time": datetime.datetime.now().strftime("%H:%M:%S")
        }
        
        try:
            with open(self.today_log_path, 'w') as f:
                json.dump({
                    "date": date_str, 
                    "logs": self.attendance_cache
                }, f, indent=4)
            
            print(f"Success locking data for: {name} ({suffix})")
            return True
        except Exception as e:
            print(f" ERROR writing to file: {e}")
            return False

    def is_attendance_allowed(self):
        try:
            with open(os.path.join(self.config_path), 'r') as f:
                config = json.load(f)
            now = datetime.datetime.now().time()
            t_in_start = datetime.datetime.strptime(config.get("time_in_start"), "%H:%M:%S").time()
            t_in_end   = datetime.datetime.strptime(config.get("time_in_end"), "%H:%M:%S").time()
            t_out_start= datetime.datetime.strptime(config.get("time_out_start"), "%H:%M:%S").time()
            t_out_end  = datetime.datetime.strptime(config.get("time_out_end"), "%H:%M:%S").time()
            return (t_in_start <= now <= t_in_end) or (t_out_start <= now <= t_out_end)
        except: return True

    def get_confidence_threshold(self):
        try:
            with open(os.path.join(self.config_path), 'r') as f:
                return json.load(f).get("confidence_threshold", 0.35)
        except: return 0.35
    
    def get_all_model_photos(self):
        try:
            r = requests.get(f"{self.api_url.strip('/')}/model-photo", timeout=10)
            return r.json().get('data', []) if r.status_code == 200 else []
        except: return[]
    
    def search_users(self, q):
        try:
            r = requests.get(f"{self.api_url.strip('/')}/user/selector", params={"search": q}, timeout=5)
            return [{"userId": str(u.get('userId')), "name": u.get('userFullName', 'Unknown')} for u in r.json().get('data', [])] if r.status_code == 200 else []
        except: return []
    
    def update_employee_photo(self, u_id, frame, engine):
        try:
            f = engine.app.get(frame)
            if not f: return {"success": False}
            p = os.path.abspath(os.path.join(self.photo_dir, f"{u_id}.jpg")).replace("\\", "/")
            cv2.imwrite(p, frame)
            r = requests.put(f"{self.api_url.strip('/')}/model-photo/{u_id}", json={"modelPhotoVectorEmbbed": f[0].normed_embedding.tolist(), "modelPhotoPath": p}, timeout=10)
            return {"success": r.status_code in [200, 201]}
        except Exception as e: return {"success": False, "message": str(e)}
    
    def get_attendance_history(self, d_f, d_t, q=""):
        try:
            params = {"start": d_f, "end": d_t, "search": q, "limit": 1000} 
            r = requests.get(f"{self.api_url.strip('/')}/camera-attendance", params=params, timeout=5)
            
            if r.status_code == 200:
                full_res = r.json()
                data_list = full_res.get('data', [])
                if isinstance(data_list, dict):
                    data_list = data_list.get('data', [])
                    
                return self._flatten_attendance_data(data_list)
            return []
        except: 
            return []
    
    def get_today_logs(self):
        try:
            t = datetime.datetime.now().strftime("%Y-%m-%d")
            r = requests.get(f"{self.api_url.strip('/')}/camera-attendance", params={"start": t, "end": t}, timeout=5)
            return self._flatten_attendance_data(r.json().get('data', {}).get('data', [])) if r.status_code == 200 else []
        except: return []
        
    def post_employee(self, data, frame, engine):
        try:
            u_id, faces = str(data.get('userId')), engine.app.get(frame)
            if not faces: return {"success": False, "message": "No Face"}
            path = os.path.abspath(os.path.join(self.photo_dir, f"{u_id}.jpg"))
            cv2.imwrite(path, frame)
            res = requests.post(f"{self.api_url.strip('/')}/model-photo", json={"userId": u_id, "modelPhotoVectorEmbbed": faces[0].normed_embedding.tolist(), "modelPhotoPath": path}, timeout=10)
            return {"success": res.status_code in [200, 201]}
        except Exception as e: return {"success": False, "message": str(e)}

    def _flatten_attendance_data(self, raw):
        flat = []
        for i in raw:
            u, cam = i.get('user', {}), i.get('attendanceCamera', {})
            for st, t, loc, conf, snap, xkey in [('CLOCK-IN', 'attendanceClockInAt', 'attendanceClockInLocation', 'attendanceCameraConfidenceClockIn', 'attendanceCameraSnapshotPathClockIn', 'attendanceIsLate'), ('CLOCK-OUT', 'attendanceClockOutAt', 'attendanceClockOutLocation', 'attendanceCameraConfidencePathClockOut', 'attendanceCameraSnapshotPathClockOut', 'attendanceIsEarlyClockOut')]:
                if i.get(t): flat.append({"attendanceId": i.get('attendanceId'), "userId": u.get('userId'), "name": u.get('userFullName', 'Unknown'), "department": u.get('department', {}).get('departmentName', '-'), "position": u.get('position', {}).get('positionName', '-'), "datetime": i.get(t), "status": st, "location": i.get(loc), "confidence": cam.get(conf, 0), "snapshot": cam.get(snap), "isLate" if st == 'CLOCK-IN' else "isEarly": i.get(xkey, False)})
        return sorted(flat, key=lambda x: x['datetime'], reverse=True)

    def should_start_sync(self):
        try:
            path = os.path.join(self.config_path)
            if not os.path.exists(path):
                return False
                
            with open(path, 'r') as f:
                config = json.load(f)
                sync_time_str = config.get("time_auto_sync", "22:00:00")
                
            now = datetime.datetime.now()
            sync_time = datetime.datetime.strptime(sync_time_str, "%H:%M:%S").time()
            
            return now.time().hour == sync_time.hour and now.time().minute == sync_time.minute
        except Exception as e:
            print(f"[SYNC-CHECK] Error: {e}")
            return False
    
    def _update_work_times(self, u_id, name, status, timestamp):
        today = datetime.datetime.now().strftime('%Y-%m-%d')
        fmt = "%H:%M:%S"
        
        data = {}
        if os.path.exists(self.times_path):
            try:
                with open(self.times_path, 'r') as f: 
                    data = json.load(f)
            except: pass

        if today not in data: 
            data[today] = {}
        
        if u_id not in data[today]:
            data[today][u_id] = {
                "name": name, "first_clockin": None, "last_clockout": None,
                "total_work_duration": 0, "total_gap_duration": 0, "total_gap_hms": "0:00:00", 
                "session_start_time": None, "work_history": [], "gap_history": [], "last_status": None
            }

        user_data = data[today][u_id]
        now_ts = datetime.datetime.strptime(timestamp, fmt)
        old_status = user_data["last_status"]

        if status == "clockin":
            if user_data["first_clockin"] is None:
                user_data["first_clockin"] = timestamp
                user_data["session_start_time"] = timestamp
            elif old_status == "clockout":
                if user_data["session_start_time"]:
                    prev_ts = datetime.datetime.strptime(user_data["session_start_time"], fmt)
                    gap_min = round((now_ts - prev_ts).total_seconds() / 60, 2)
                    if gap_min > 0:
                        user_data["gap_history"].append({
                            "gap_start_at": user_data["session_start_time"], 
                            "gap_end_at": timestamp, "gap_duration": gap_min,
                            "gap_hms": str(datetime.timedelta(minutes=gap_min)).split(".")[0] 
                        })
                        user_data["total_gap_duration"] += gap_min
                user_data["session_start_time"] = timestamp
            user_data["last_status"] = "clockin"

        elif status == "clockout":
            user_data["last_clockout"] = timestamp
            user_data["last_status"] = "clockout"

            if old_status == "clockin":
                if user_data["session_start_time"]:
                    prev_ts = datetime.datetime.strptime(user_data["session_start_time"], fmt)
                    work_min = round((now_ts - prev_ts).total_seconds() / 60, 2)
                    if work_min > 0:
                        user_data["work_history"].append({
                            "work_start_at": user_data["session_start_time"],
                            "work_end_at": timestamp,
                            "work_duration": work_min,
                            "work_hms": str(datetime.timedelta(minutes=work_min)).split(".")[0]
                        })
                        user_data["total_work_duration"] += work_min
                
                user_data["session_start_time"] = timestamp

            elif old_status == "clockout":
                if user_data["work_history"]:
                    last_entry = user_data["work_history"][-1]
                    start_ts = datetime.datetime.strptime(last_entry["work_start_at"], fmt)
                    new_work_min = round((now_ts - start_ts).total_seconds() / 60, 2)
                    
                    if new_work_min > 0:
                        user_data["total_work_duration"] -= last_entry["work_duration"]
                        user_data["total_work_duration"] += new_work_min
                        last_entry["work_end_at"] = timestamp
                        last_entry["work_duration"] = new_work_min
                        last_entry["work_hms"] = str(datetime.timedelta(minutes=new_work_min)).split(".")[0]
                
                user_data["session_start_time"] = timestamp
                # print(f"[SYSTEM] {name} B->B: Work extended & session_start updated to {timestamp}")
            
            else: 
                user_data["session_start_time"] = timestamp

        eff_min = user_data["total_work_duration"]
        user_data["effective_work_minutes"] = round(eff_min, 2)
        user_data["effective_work_hms"] = str(datetime.timedelta(minutes=eff_min)).split(".")[0]
        user_data["total_gap_hms"] = str(datetime.timedelta(minutes=user_data["total_gap_duration"])).split(".")[0]

        self.current_data_cache = data[today]

        try:
            sorted_keys = sorted(data.keys(), reverse=True)
            sorted_data = {k: data[k] for k in sorted_keys}

            with open(self.times_path, 'w') as f:
                json.dump(sorted_data, f, indent=4)
        except Exception as e:
            print(f"Error saving sorted times.json: {e}")
    
    def refresh_time_cache(self):
        today = datetime.datetime.now().strftime('%Y-%m-%d')
        if os.path.exists(self.times_path):
            try:
                with open(self.times_path, 'r') as f:
                    all_data = json.load(f)
                    self.current_data_cache = all_data.get(today, {})
                    print(f"[SYSTEM] Cache loaded for {today}")
            except:
                self.current_data_cache = {}