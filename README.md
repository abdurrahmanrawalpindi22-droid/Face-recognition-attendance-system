# Face Recognition Attendance System

A complete university attendance system using AI/ML for automatic face recognition. Built for BSCS semester project presentation.

## 📋 Project Overview

This system allows administrators to:
- Register students with face samples using webcam
- Automatically mark attendance using real-time face recognition
- View and manage student records
- Generate attendance reports and export data
- Search students by roll number

## 🛠️ Technology Stack

- **Language:** Python 3.8+
- **GUI Framework:** Tkinter (built-in)
- **Face Detection:** OpenCV Haar Cascade (Viola-Jones algorithm - Traditional ML)
- **Feature Extraction:** Local Binary Patterns (LBP) - Traditional ML
- **Classification:** SVM (Support Vector Machine) - Traditional ML
- **Database:** SQLite (lightweight, no server needed)
- **Additional Libraries:** scikit-learn, numpy, openpyxl

## 📁 Project Structure

```
FaceRecognitionAttendanceSystem/
├── main.py                      # Entry point, login, main menu
├── database.py                  # SQLite database operations
├── face_utils.py                # Face encoding & recognition logic
├── registration_page.py         # Student registration with webcam
├── attendance_page.py           # Live attendance marking
├── dashboard_page.py            # Admin dashboard & reports
├── requirements.txt             # Python dependencies
├── README.md                    # This file
├── attendance_system.db         # SQLite database (auto-created)
├── face_encodings.pkl           # Cached face encodings (auto-created)
├── images/
│   └── students/                # Student face samples
│       └── [roll_number]/
│           ├── sample_1.jpg
│           ├── sample_2.jpg
│           └── name.txt
├── unknown/                     # Screenshots of unknown faces
└── attendance_exports/          # CSV/Excel exports
```

## 🚀 Installation Steps

### Step 1: Install Python

Download and install Python 3.8 or higher from: https://www.python.org/downloads/

**Important:** During installation, check the box that says "Add Python to PATH"

### Step 2: Install Required Python Packages

Open Command Prompt (cmd) or PowerShell in the project folder and run:

```bash
cd C:\Users\nn\CascadeProjects\FaceRecognitionAttendanceSystem
pip install opencv-python scikit-learn numpy openpyxl
```

This will install:
- `opencv-python` - Webcam and image processing
- `scikit-learn` - Machine Learning algorithms (SVM)
- `numpy` - Numerical operations for ML
- `openpyxl` - Excel file creation

### Step 3: Verify Installation

Run the database initialization to ensure everything works:

```bash
python database.py
```

You should see: `[INFO] Database initialized successfully.`

## 🎯 How to Use the System

### 1. Start the Application

```bash
python main.py
```

### 2. Login

- **Default Username:** `admin`
- **Default Password:** `admin123`

### 3. Register Students

1. Click "Register Student" from the main menu
2. Fill in Roll Number, Full Name, Department, and Class
3. Click "Open Webcam & Capture Faces"
4. Position your face in the camera frame
5. Press **SPACE** to capture each sample (capture 10-15 samples)
6. Press **ESC** when done
7. Click "Save Student to Database"
8. Click "Rebuild Face Data" in main menu to update AI model

### 4. Mark Attendance

1. Click "Mark Attendance" from the main menu
2. Click "Start Camera"
3. The system will automatically:
   - Detect faces in real-time
   - Recognize registered students
   - Mark attendance (prevents duplicates on same day)
   - Show "Unknown Person" for unregistered faces
   - Save screenshots of unknown faces
4. Click "Stop Camera" when done

### 5. View Dashboard

- **Students Tab:** View all registered students, delete students
- **Attendance Tab:** View attendance by date, export to CSV/Excel
- **Search Tab:** Search student by roll number, view attendance percentage
- **Reports Tab:** View overall attendance percentage for all students

## 🔧 Database Schema

### Table: admins
| Column | Type | Description |
|--------|------|-------------|
| id | INTEGER | Primary key |
| username | TEXT | Admin username |
| password | TEXT | Admin password |

### Table: students
| Column | Type | Description |
|--------|------|-------------|
| id | INTEGER | Primary key |
| roll_number | TEXT | Student roll number (unique) |
| full_name | TEXT | Student full name |
| department | TEXT | Department name |
| class_name | TEXT | Class/section |
| image_folder | TEXT | Path to face images |
| created_at | TEXT | Registration timestamp |

### Table: attendance
| Column | Type | Description |
|--------|------|-------------|
| id | INTEGER | Primary key |
| student_id | INTEGER | Foreign key to students |
| roll_number | TEXT | Student roll number |
| full_name | TEXT | Student name |
| date | TEXT | Date of attendance (YYYY-MM-DD) |
| time | TEXT | Time of attendance (HH:MM:SS) |
| status | TEXT | Status (default: "Present") |

## 📝 Code Explanation for Students

### How Face Recognition Works (Traditional ML Approach)

This system uses **traditional Machine Learning algorithms** - no Deep Learning involved:

1. **Face Detection (Viola-Jones Algorithm):**
   - Uses OpenCV's Haar Cascade classifier to detect faces
   - This is a classic ML algorithm that uses Haar-like features
   - Fast and efficient, works well for frontal faces

2. **Feature Extraction (Local Binary Patterns - LBP):**
   - Extracts texture features from each face image
   - LBP compares each pixel with its neighbors and creates a pattern
   - Converts these patterns into a histogram (numerical feature vector)
   - This is a traditional feature extraction method used in ML

3. **Classification (Support Vector Machine - SVM):**
   - SVM is a supervised learning algorithm
   - It learns the best boundary (hyperplane) to separate different students
   - When a new face appears, SVM predicts which student it belongs to
   - Returns a confidence score for the prediction

4. **Confidence Threshold:**
   - The slider in attendance page controls how confident we must be
   - Higher threshold (0.7-0.9) = More strict (fewer false positives)
   - Lower threshold (0.3-0.5) = More lenient (may have false matches)
   - 0.5 is a good default (50% confidence required)

### File Descriptions

- **main.py:** Contains the main application window, login page, and menu navigation. Uses tkinter frames to switch between pages.

- **database.py:** All SQLite database operations. Functions like `add_student()`, `mark_attendance()`, `get_all_students()` make database queries easy.

- **face_utils.py:** Traditional ML logic. `train_face_model()` extracts LBP features from student images and trains SVM classifier. `recognize_face_from_frame()` uses Haar Cascade for detection and SVM for prediction.

- **registration_page.py:** Handles student registration. Opens webcam, captures face samples on SPACE key, saves to database.

- **attendance_page.py:** Live recognition loop. Reads camera frames, recognizes faces, marks attendance, shows activity log.

- **dashboard_page.py:** Admin interface with tables (using ttk.Treeview), search functionality, and CSV/Excel export.

## ⚠️ Troubleshooting

### "Module not found" errors

Make sure you installed all requirements:
```bash
pip install opencv-python scikit-learn numpy openpyxl
```

### "Could not open webcam" error

- Check if your webcam is connected
- Close other applications using the camera
- Try a different USB port
- On Windows, ensure camera permissions are enabled in Settings

### Face recognition not working well

- Capture more face samples (10-15 per student)
- Ensure good lighting when capturing
- Capture faces from different angles
- Adjust confidence threshold slider in attendance page
- Click "Rebuild Face Data" after registering students to retrain SVM

### "No registered students found" error

- Register at least one student first
- Click "Rebuild Face Data" in main menu to refresh the AI model

### Database errors

- Delete `attendance_system.db` and run `python database.py` to recreate it
- Ensure you have write permissions in the project folder

## 🎨 Features

✅ **Registration Module**
- Form to enter student details
- Webcam capture for face samples
- Multiple samples per student (10-15 recommended)
- Automatic database storage

✅ **Attendance Module**
- Real-time face detection and recognition
- Automatic attendance marking
- Duplicate prevention (once per day)
- Unknown face detection and screenshot saving
- Sound notification on successful mark

✅ **Admin Dashboard**
- View all registered students
- Delete student records
- View attendance by date
- Export to CSV and Excel
- Search student by roll number
- Attendance percentage reports

✅ **Extra Features**
- Sound/beep on attendance mark
- Unknown person screenshot saving
- Modern university-style UI
- Login page for security
- Tolerance adjustment for recognition

## 📊 Database Reset

To reset the entire system (delete all data):

1. Close the application
2. Delete `attendance_system.db` file
3. Delete `face_model.pkl` file
4. Delete the `images/students/` folder contents
5. Run `python database.py` to recreate database

## 🎓 For Presentation

**Demo Flow:**
1. Show the login page (admin/admin123)
2. Show the main menu
3. Register a new student (capture face samples)
4. Click "Rebuild Face Data" to train SVM model
5. Open attendance page and show live recognition
6. Show attendance being marked automatically
7. Navigate to dashboard and show reports
8. Export attendance to Excel

**Key Points to Mention:**
- Uses **traditional Machine Learning** only (no Deep Learning)
- Face Detection: Haar Cascade (Viola-Jones algorithm)
- Feature Extraction: Local Binary Patterns (LBP)
- Classification: Support Vector Machine (SVM)
- SQLite for database (no server needed)
- Prevents duplicate attendance on same day
- Handles unknown faces
- Export functionality for reports
- Easy to use GUI with tkinter

## 👨‍💻 Author

Created for BSCS Semester Project
Face Recognition Attendance System

## 📄 License

This project is for educational purposes.
