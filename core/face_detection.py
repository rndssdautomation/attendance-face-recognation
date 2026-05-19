import numpy as np
import insightface
import os, sys, traceback, cv2

class FaceTemplate:
    def __init__(self, kps):
        self.kps = kps

class FaceEngine:
    def __init__(self, controller):
        self.controller = controller
        
        if getattr(sys, 'frozen', False):
            self.base_dir = os.path.dirname(sys.executable)
        else:
            self.base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

        self.model_path = os.path.join(self.base_dir, "models")
        
        try:
            raw_setting = self.controller.get_confidence_threshold() 
            self.recognition_threshold = float(raw_setting)
            print(f"[FaceEngine] Threshold initialized from settings: {self.recognition_threshold}")
        except Exception:
            self.recognition_threshold = 0.35
            print(f"[FaceEngine] Failed to get settings, using default: {self.recognition_threshold}")

        try:
            self.app = insightface.app.FaceAnalysis(
                name="buffalo_s", 
                root=self.model_path, 
                providers=['CUDAExecutionProvider', 'CPUExecutionProvider']
            )
            self.app.prepare(ctx_id=0, det_size=(640, 640))
            
            modules_to_remove = ['landmark_3d_68', 'landmark_2d_106', 'genderage']
            for module in modules_to_remove:
                if module in self.app.models:
                    self.app.models.pop(module)
            
            print(f"SUCCESS: FaceEngine Running on GPU")
        except Exception as e:
            print(f"Fallback to CPU due to: {e}")
            self.app = insightface.app.FaceAnalysis(name="buffalo_s", root=self.model_path, providers=['CPUExecutionProvider'])
            self.app.prepare(ctx_id=-1, det_size=(640, 640))

        self.known_embeddings = None
        self.known_names = []
        self.known_ids = []
        self.load_known_faces()

    def set_threshold(self, value):
        self.recognition_threshold = float(value)
        print(f"[FaceEngine] Threshold updated to: {self.recognition_threshold}")

    def load_known_faces(self):
        try:
            users_data = self.controller.get_all_model_photos()
            temp_embeddings = []
            self.known_names = []
            self.known_ids = []

            if not users_data:
                print("No user data received from controller.")
                return

            for item in users_data:
                u_id = item.get('userId')
                u_name = item.get('userFullName') or "Unknown"
                m_photo_obj = item.get('modelPhoto')
                
                if isinstance(m_photo_obj, dict):
                    emb = m_photo_obj.get('modelPhotoVectorEmbbed')
                    if isinstance(emb, list) and len(emb) == 512:
                        temp_embeddings.append(emb)
                        self.known_names.append(u_name)
                        self.known_ids.append(u_id)

            if temp_embeddings:
                self.known_embeddings = np.array(temp_embeddings).astype('float32')
                norms = np.linalg.norm(self.known_embeddings, axis=1, keepdims=True)
                self.known_embeddings /= (norms + 1e-6)
                print(f"Loaded {len(self.known_embeddings)} users.")
            else:
                self.known_embeddings = None
        except Exception as e:
            print(f"Load failed: {e}")

    def recognize(self, image_bgr):
        if self.app is None or image_bgr is None: return []

        try:
            self.recognition_threshold = float(self.controller.get_confidence_threshold())
        except:
            pass

        try:
            det_model = self.app.models['detection']
            rec_model = self.app.models['recognition']
            
            bboxes, kpss = det_model.detect(image_bgr, max_num=0, metric='default')
            if bboxes is None or bboxes.shape[0] == 0: return []
            results = []
            has_db = (self.known_embeddings is not None and len(self.known_embeddings) > 0)
            for i in range(bboxes.shape[0]):
                bbox = bboxes[i, 0:4].astype(int).tolist()
                face_data = FaceTemplate(kpss[i] if kpss is not None else None)
                raw_emb = rec_model.get(image_bgr, face_data)
                
                name, u_id, confidence = "Unknown", None, 0.0

                if has_db and raw_emb is not None:
                    current_emb = np.array(raw_emb).flatten()
                    norm = np.linalg.norm(current_emb)
                    if norm > 0: current_emb /= norm
                    
                    dists = np.dot(self.known_embeddings, current_emb)
                    best_idx = np.argmax(dists)
                    score = float(dists[best_idx])
                    
                    if score >= self.recognition_threshold:
                        name = self.known_names[best_idx]
                        u_id = self.known_ids[best_idx]
                    
                    confidence = round(score * 100, 2)

                results.append({
                    "userId": u_id, 
                    "name": name,
                    "confidence": confidence, 
                    "bbox": bbox
                }) 
            return results
        except:
            print(traceback.format_exc())
            return []
    
    def generate_snapshot(self, frame, face_result):
        try:
            bbox = face_result.get('bbox')
            if not bbox: return None
            
            x1, y1, x2, y2 = bbox
            h_img, w_img = frame.shape[:2]

            face_w = x2 - x1
            face_h = y2 - y1            
            side_pad = int(face_w * 0.10)
            bottom_pad = int(face_h * 0.10)
            top_pad = 55  

            nx1 = max(0, x1 - side_pad)
            nx2 = min(w_img, x2 + side_pad) 
            ny1 = max(0, y1 - top_pad)
            ny2 = min(h_img, y2 + bottom_pad)
            
            face_crop = frame[ny1:ny2, nx1:nx2].copy()
            lx1, ly1 = x1 - nx1, y1 - ny1
            lx2, ly2 = x2 - nx1, y2 - ny1

            cv2.rectangle(face_crop, (lx1, ly1), (lx2, ly2), (0, 255, 0), 2)

            label = f"{face_result['name']} ({face_result['confidence']}%)"
            cv2.rectangle(face_crop, (lx1, ly1 - 25), (lx2, ly1), (0, 255, 0), -1)
            
            cv2.putText(face_crop, label, (lx1 + 5, ly1 - 7), 
                        cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255, 255, 255), 1)
            
            return face_crop

        except Exception as e:
            print(f"[SNAPSHOT-ERR] {e}")
            return None