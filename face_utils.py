"""
=============================================================
FACE UTILITIES MODULE - Face Recognition Attendance System
=============================================================
This file handles all Machine Learning work using TRADITIONAL ML:
1. Loading student face images
2. Extracting LBP (Local Binary Pattern) features from faces
3. Training an SVM classifier to recognize students
4. Predicting student identity from live camera frames

We use:
- OpenCV Haar Cascade for face detection (Viola-Jones algorithm - Traditional ML)
- Local Binary Patterns (LBP) for feature extraction (Traditional ML)
- SVM (Support Vector Machine) for classification (Traditional ML)

This approach uses ONLY traditional Machine Learning, no Deep Learning.
=============================================================
"""

import os
import cv2              # OpenCV - for image and camera operations
import numpy as np      # For numerical operations
from sklearn.svm import SVC  # Support Vector Machine classifier
import pickle           # For saving/loading trained model

# Folder where we store the trained model
MODEL_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "face_model.pkl")

# Haar Cascade for face detection (pre-trained model included with OpenCV)
face_cascade = cv2.CascadeClassifier(cv2.data.haarcascades + "haarcascade_frontalface_default.xml")


def compute_lbp_features(face_image, radius=1, n_points=8):
    """
    Extracts Local Binary Pattern (LBP) features from a face image.
    LBP is a traditional feature extraction method that describes
    the texture of the image by comparing each pixel with its neighbors.

    Parameters:
      - face_image: grayscale face image
      - radius: radius of the circular neighborhood
      - n_points: number of points in the circular neighborhood

    Returns:
      - A histogram of LBP values (the feature vector)
    """
    # Ensure image is grayscale
    if len(face_image.shape) > 2:
        face_image = cv2.cvtColor(face_image, cv2.COLOR_BGR2GRAY)

    # Resize to standard size for consistency
    face_image = cv2.resize(face_image, (100, 100))

    # Compute LBP manually
    height, width = face_image.shape
    lbp_image = np.zeros((height, width), dtype=np.uint8)

    for y in range(radius, height - radius):
        for x in range(radius, width - radius):
            center = face_image[y, x]
            binary = 0

            # Compare center pixel with neighbors in circular pattern
            for i in range(n_points):
                # Calculate neighbor coordinates
                angle = 2 * np.pi * i / n_points
                ny = int(y + radius * np.sin(angle))
                nx = int(x + radius * np.cos(angle))

                # If neighbor is brighter, set bit to 1
                if face_image[ny, nx] >= center:
                    binary |= (1 << i)

            lbp_image[y, x] = binary

    # Compute histogram of LBP values (this is our feature vector)
    # We use 256 bins because LBP can have values 0-255
    hist, _ = np.histogram(lbp_image.ravel(), bins=256, range=(0, 256))

    # Normalize histogram (so sum = 1) - important for ML
    hist = hist.astype(float)
    hist /= (hist.sum() + 1e-7)  # Add small value to avoid division by zero

    return hist


def train_face_model():
    """
    Loads all student images, extracts LBP features, and trains
    an SVM classifier. Saves the trained model to disk.

    Returns:
      - Number of training samples used
    """
    base_dir = os.path.dirname(os.path.abspath(__file__))
    students_dir = os.path.join(base_dir, "images", "students")

    if not os.path.exists(students_dir):
        # No students yet, save empty model
        model_data = {
            "classifier": None,
            "roll_numbers": [],
            "names": []
        }
        with open(MODEL_FILE, "wb") as f:
            pickle.dump(model_data, f)
        return 0

    X = []  # Feature vectors
    y_roll = []  # Roll numbers
    y_name = []  # Names

    # Scan all student folders
    for roll_number in os.listdir(students_dir):
        student_folder = os.path.join(students_dir, roll_number)
        if not os.path.isdir(student_folder):
            continue

        # Read student name from file
        name_file = os.path.join(student_folder, "name.txt")
        student_name = roll_number
        if os.path.exists(name_file):
            with open(name_file, "r", encoding="utf-8") as f:
                student_name = f.read().strip()

        # Process each image in student's folder
        for filename in os.listdir(student_folder):
            if filename.lower().endswith((".jpg", ".jpeg", ".png")):
                img_path = os.path.join(student_folder, filename)
                img = cv2.imread(img_path)

                if img is not None:
                    # Detect face in the image
                    gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
                    faces = face_cascade.detectMultiScale(gray, scaleFactor=1.1, minNeighbors=5)

                    # Use the largest face found
                    if len(faces) > 0:
                        faces = sorted(faces, key=lambda x: x[2] * x[3], reverse=True)
                        (x, y, w, h) = faces[0]
                        face = gray[y:y+h, x:x+w]

                        # Extract LBP features
                        features = compute_lbp_features(face)
                        X.append(features)
                        y_roll.append(roll_number)
                        y_name.append(student_name)

    if len(X) == 0:
        model_data = {
            "classifier": None,
            "roll_numbers": [],
            "names": []
        }
        with open(MODEL_FILE, "wb") as f:
            pickle.dump(model_data, f)
        return 0

    # Convert to numpy arrays
    X = np.array(X)

    # Train SVM classifier with RBF kernel for better accuracy
    # SVM (Support Vector Machine) is a traditional ML algorithm
    # that finds the best boundary to separate classes
    # Using RBF kernel which works better for face recognition
    classifier = SVC(kernel='rbf', C=10.0, gamma='scale', probability=True)
    classifier.fit(X, y_roll)

    # Save the trained model
    model_data = {
        "classifier": classifier,
        "roll_numbers": y_roll,
        "names": y_name
    }
    with open(MODEL_FILE, "wb") as f:
        pickle.dump(model_data, f)

    return len(X)


def load_face_model():
    """
    Loads the trained SVM model from disk.

    Returns:
      - classifier: trained SVM
      - roll_numbers: list of roll numbers
      - names: list of names
    """
    if not os.path.exists(MODEL_FILE):
        return None, [], []

    with open(MODEL_FILE, "rb") as f:
        model_data = pickle.load(f)

    return model_data["classifier"], model_data["roll_numbers"], model_data["names"]


def recognize_face_from_frame(frame, classifier, roll_numbers, names, confidence_threshold=0.5):
    """
    Takes a live camera frame and recognizes faces using the trained SVM.

    Parameters:
      - frame: OpenCV image (numpy array)
      - classifier: trained SVM
      - roll_numbers, names: from loaded model
      - confidence_threshold: minimum probability to accept a match

    Returns:
      - List of (x, y, w, h, roll_number, name) for each face found
      - If unknown, roll_number = "Unknown", name = "Unknown Person"
    """
    if classifier is None:
        return []

    # Convert to grayscale for face detection
    gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)

    # Detect faces using Haar Cascade
    faces = face_cascade.detectMultiScale(gray, scaleFactor=1.1, minNeighbors=5)

    results = []

    for (x, y, w, h) in faces:
        # Extract face region
        face = gray[y:y+h, x:x+w]

        # If face is too small, skip it
        if w < 50 or h < 50:
            continue

        # Extract LBP features
        features = compute_lbp_features(face)
        features = features.reshape(1, -1)  # Reshape for prediction

        # Predict using SVM
        prediction = classifier.predict(features)[0]
        probabilities = classifier.predict_proba(features)[0]

        # Get the maximum probability (confidence)
        max_prob = np.max(probabilities)

        # Only accept if confidence is above threshold
        if max_prob >= confidence_threshold:
            roll = prediction
            # Get name for this roll number
            if prediction in roll_numbers:
                idx = roll_numbers.index(prediction)
                name = names[idx]
            else:
                roll = "Unknown"
                name = "Unknown Person"
        else:
            roll = "Unknown"
            name = "Unknown Person"

        results.append((x, y, w, h, roll, name))

    return results


# Keep the old function name for compatibility with main.py
def build_all_encodings():
    """
    Wrapper function for compatibility. Trains the ML model.
    Returns number of training samples.
    """
    return train_face_model()


def load_known_faces():
    """
    Wrapper function for compatibility. Loads the trained model.
    Returns (classifier, roll_numbers, names)
    """
    classifier, rolls, names = load_face_model()
    # Return empty lists for compatibility with old code
    return classifier, rolls, names
