"""
=============================================================
SIMPLE FACE RECOGNITION LOGIC (ML Module)
=============================================================
Yeh file 3 main steps mein kaam karti hai:
1. DETECTION: Haar Cascade se chehra dhoondna.
2. FEATURES: LBP se chehre ka mathematical 'pattern' nikalna.
3. PREDICTION: SVM se pehchanna ke yeh kaun sa student hai.
=============================================================
"""

import os
import cv2
import numpy as np
from sklearn.svm import SVC
import pickle

# Model file ka rasta
MODEL_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "face_model.pkl")

# Face Detector (OpenCV ka default detector) - Loaded once globally
face_cascade = cv2.CascadeClassifier(cv2.data.haarcascades + "haarcascade_frontalface_default.xml")

def get_face_features(face_img):
    """
    STEP 2: FEATURE EXTRACTION (Spatial LBP)
    Chehre ko 7x7 grid mein divide karke features nikalta hai.
    """
    # 1. Grayscale convert karo
    if len(face_img.shape) > 2:
        face_img = cv2.cvtColor(face_img, cv2.COLOR_BGR2GRAY)
    
    # 2. Resize to 140x140 (taake 7 se easily divide ho sakay: 140/7 = 20)
    face_img = cv2.resize(face_img, (140, 140))
    
    h, w = face_img.shape
    lbp = np.zeros((h, w), dtype=np.uint8)
    
    # 3. LBP Calculation
    for i in range(1, h-1):
        for j in range(1, w-1):
            center = face_img[i, j]
            code = 0
            code |= (face_img[i-1, j-1] >= center) << 7
            code |= (face_img[i-1, j] >= center) << 6
            code |= (face_img[i-1, j+1] >= center) << 5
            code |= (face_img[i, j+1] >= center) << 4
            code |= (face_img[i+1, j+1] >= center) << 3
            code |= (face_img[i+1, j] >= center) << 2
            code |= (face_img[i+1, j-1] >= center) << 1
            code |= (face_img[i, j-1] >= center) << 0
            lbp[i, j] = code

    # 4. SPATIAL HISTOGRAM (Divide into 7x7 blocks)
    grid_size = 7
    block_h, block_w = h // grid_size, w // grid_size
    feature_vector = []

    for row in range(grid_size):
        for col in range(grid_size):
            # Extract block
            block = lbp[row*block_h:(row+1)*block_h, col*block_w:(col+1)*block_w]
            # Calculate histogram for this block
            hist, _ = np.histogram(block.ravel(), bins=256, range=(0, 256))
            # Normalize block histogram
            hist = hist.astype("float") / (hist.sum() + 1e-7)
            feature_vector.extend(hist)

    return np.array(feature_vector)

def train_face_model():
    """
    ML TRAINING: Students ki photos se SVM ko sikhana.
    Fixed: Removed redundant face detection because photos are already cropped.
    """
    students_dir = os.path.join(os.path.dirname(__file__), "images", "students")
    if not os.path.exists(students_dir): return 0

    features_list, labels_list, names_map = [], [], {}

    for roll in os.listdir(students_dir):
        path = os.path.join(students_dir, roll)
        if not os.path.isdir(path): continue
        
        name = roll
        if os.path.exists(os.path.join(path, "name.txt")):
            with open(os.path.join(path, "name.txt"), "r") as f: name = f.read().strip()
        names_map[roll] = name

        for img_name in os.listdir(path):
            if img_name.lower().endswith(('.jpg', '.png')):
                img = cv2.imread(os.path.join(path, img_name))
                if img is None: continue
                
                # Fixed: Directly use the image as it's already a cropped face
                feat = get_face_features(img)
                features_list.append(feat)
                labels_list.append(roll)

    if not features_list: return 0

    unique_labels = set(labels_list)
    
    if len(unique_labels) < 2:
        # If only one student, we skip SVM training and save just the names
        # The recognize function will handle this case
        with open(MODEL_FILE, "wb") as f:
            pickle.dump({
                "model": None, # No SVM for 1 student
                "names": names_map,
                "train_features": np.array(features_list),
                "train_labels": np.array(labels_list)
            }, f)
        return len(features_list)

    model = SVC(kernel='rbf', C=10.0, probability=True) # SVM
    model.fit(np.array(features_list), labels_list)

    with open(MODEL_FILE, "wb") as f:
        pickle.dump({
            "model": model, 
            "names": names_map,
            "train_features": np.array(features_list),
            "train_labels": np.array(labels_list)
        }, f)
    
    return len(features_list)

def recognize_face_from_frame(frame, model_data, confidence_threshold=0.5, distance_threshold=1.5):
    """
    LIVE RECOGNITION: Camera frame mein chehra pehchanna.
    Note: Humne distance_threshold ko 1.5 kar diya hai taake recognition 
    lighting aur angles ke liye zyada flexible ho.
    """
    if not model_data or not model_data.get("model"): return []
    
    gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
    faces = face_cascade.detectMultiScale(gray, 1.1, 5)
    results = []

    train_feats = model_data.get("train_features")
    train_labs = model_data.get("train_labels")

    for (x, y, w, h) in faces:
        current_feat = get_face_features(gray[y:y+h, x:x+w])
        features_reshaped = current_feat.reshape(1, -1)
        
        # Default values
        roll, name = "Unknown", "Unknown Person"
        conf = 0.0

        if model_data.get("model") is not None:
            # MULTIPLE STUDENTS: Use SVM
            roll = model_data["model"].predict(features_reshaped)[0]
            probs = model_data["model"].predict_proba(features_reshaped)[0]
            conf = np.max(probs)
        elif train_labs is not None and len(train_labs) > 0:
            # SINGLE STUDENT: SVM is None, so we use the only available roll
            roll = train_labs[0]
            conf = 1.0 # Only one option
        
        # DISTANCE CHECK (Always performed for safety)
        is_truly_known = True
        
        if train_feats is not None and train_labs is not None and roll != "Unknown":
            student_indices = np.where(train_labs == roll)[0]
            student_feats = train_feats[student_indices]
            distances = np.linalg.norm(student_feats - current_feat, axis=1)
            min_dist = np.min(distances)
            
            # Agar distance 1.5 se kam hai toh recognizable hai
            if min_dist > distance_threshold:
                is_truly_known = False

        if conf >= confidence_threshold and is_truly_known:
            name = model_data["names"].get(roll, roll)
        else:
            roll, name = "Unknown", "Unknown Person"
            
        results.append((x, y, w, h, roll, name))
    
    return results

# Compatibility functions
def build_all_encodings(): return train_face_model()
def load_known_faces():
    """Fixed: Returns only the model data dictionary."""
    if not os.path.exists(MODEL_FILE): return None
    with open(MODEL_FILE, "rb") as f:
        data = pickle.load(f)
    return data
