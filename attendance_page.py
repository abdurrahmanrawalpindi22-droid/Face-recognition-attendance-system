"""
=============================================================
ATTENDANCE MODULE - Face Recognition Attendance System
=============================================================
This page opens the live webcam and:
1. Detects faces in real-time using face_recognition library
2. Compares detected faces with known student encodings
3. If a match is found, marks attendance (if not already marked today)
4. If unknown face, shows "Unknown Person" and saves a screenshot
5. Shows a popup / beep when attendance is successfully marked

How it works:
- We load all known face encodings from the pickle file
- Each camera frame is converted to RGB
- face_recognition finds face locations and encodings
- We compare each face encoding with known encodings
- If the best match distance is below tolerance (0.5), it's a match
- If matched, we call database.mark_attendance() which prevents duplicates
=============================================================
"""

import tkinter as tk
from tkinter import messagebox
import cv2
import os
from PIL import Image, ImageTk
from datetime import datetime

import database as db
from face_utils import load_known_faces, recognize_face_from_frame

# Import colors from constants module
from constants import PRIMARY_COLOR, SECONDARY_COLOR, BG_COLOR, CARD_BG, TEXT_COLOR, SUCCESS_COLOR, DANGER_COLOR, ACCENT_COLOR


class AttendancePage(tk.Frame):
    """
    Page for automatic attendance marking using live camera.
    """

    def __init__(self, parent, controller):
        super().__init__(parent, bg=BG_COLOR)
        self.controller = controller

        # ----- Header -----
        header = tk.Frame(self, bg=PRIMARY_COLOR, height=60)
        header.pack(fill="x")
        header.pack_propagate(False)

        tk.Label(header, text="Automatic Attendance",
                 font=("Segoe UI", 16, "bold"),
                 bg=PRIMARY_COLOR, fg="white").pack(side="left", padx=20, pady=10)

        back_btn = tk.Button(header, text="Back to Menu",
                             font=("Segoe UI", 10, "bold"),
                             bg="white", fg=PRIMARY_COLOR,
                             cursor="hand2", width=12,
                             command=lambda: self.go_back())
        back_btn.pack(side="right", padx=20, pady=12)

        # ----- Main Content -----
        content = tk.Frame(self, bg=BG_COLOR)
        content.pack(fill="both", expand=True, padx=20, pady=15)

        # Left: Camera Feed
        cam_container = tk.Frame(content, bg="black", width=640, height=480,
                                  highlightbackground=PRIMARY_COLOR, highlightthickness=2)
        cam_container.pack(side="left", fill="both", expand=True)
        cam_container.pack_propagate(False)

        self.cam_lbl = tk.Label(cam_container, bg="black", text="Press Start to Open Camera",
                                fg="white", font=("Segoe UI", 14))
        self.cam_lbl.pack(expand=True)

        # Right: Controls & Info Panel
        side_panel = tk.Frame(content, bg=CARD_BG, padx=20, pady=20,
                             highlightbackground=PRIMARY_COLOR, highlightthickness=1)
        side_panel.pack(side="right", fill="y", padx=(15, 0))

        tk.Label(side_panel, text="Attendance Panel",
                 font=("Segoe UI", 14, "bold"),
                 bg=CARD_BG, fg=PRIMARY_COLOR).pack(anchor="w", pady=(0, 15))

        # Start / Stop buttons
        btn_frame = tk.Frame(side_panel, bg=CARD_BG)
        btn_frame.pack(fill="x", pady=(0, 15))

        self.start_btn = tk.Button(btn_frame, text="Start Camera",
                                   font=("Segoe UI", 11, "bold"),
                                   bg=SUCCESS_COLOR, fg="white",
                                   cursor="hand2", pady=6,
                                   command=self.start_camera,
                                   relief="flat", width=12)
        self.start_btn.pack(side="left", padx=(0, 10))

        self.stop_btn = tk.Button(btn_frame, text="Stop Camera",
                                  font=("Segoe UI", 11, "bold"),
                                  bg=DANGER_COLOR, fg="white",
                                  cursor="hand2", pady=6,
                                  command=self.stop_camera,
                                  relief="flat", width=12, state="disabled")
        self.stop_btn.pack(side="right")

        # Confidence threshold slider (controls how confident the prediction must be)
        tk.Label(side_panel, text="Confidence Threshold (Higher = Stricter)",
                 font=("Segoe UI", 10), bg=CARD_BG, fg=TEXT_COLOR).pack(anchor="w", pady=(10, 5))
        self.tolerance_scale = tk.Scale(side_panel, from_=0.0, to=1.0,
                                         resolution=0.1, orient="horizontal",
                                         length=200, bg=CARD_BG, highlightthickness=0)
        self.tolerance_scale.set(0.7)  # Default threshold (70% confidence - stricter matching)
        self.tolerance_scale.pack(fill="x", pady=(0, 15))

        # Stats / Info
        tk.Label(side_panel, text="Today Stats:",
                 font=("Segoe UI", 12, "bold"),
                 bg=CARD_BG, fg=PRIMARY_COLOR).pack(anchor="w", pady=(10, 5))

        self.stats_lbl = tk.Label(side_panel,
                                    text="Present: 0\nUnknown: 0",
                                    font=("Segoe UI", 11),
                                    bg=CARD_BG, fg=TEXT_COLOR,
                                    justify="left")
        self.stats_lbl.pack(anchor="w")

        # Recent Activity Log
        tk.Label(side_panel, text="Recent Activity:",
                 font=("Segoe UI", 12, "bold"),
                 bg=CARD_BG, fg=PRIMARY_COLOR).pack(anchor="w", pady=(15, 5))

        # A small text area to show last few attendance events
        self.log_text = tk.Text(side_panel, height=8, width=28,
                                font=("Segoe UI", 9),
                                bg="#fafafa", fg=TEXT_COLOR,
                                relief="solid", bd=1, state="disabled")
        self.log_text.pack(fill="x")

        # ----- Internal State -----
        self.camera = None
        self.is_running = False
        self.known_encodings = []
        self.known_rolls = []
        self.known_names = []
        self.present_today = set()  # Set of roll numbers already marked today
        self.unknown_count = 0

    def go_back(self):
        """
        Stop camera before going back to menu.
        """
        self.stop_camera()
        self.controller.show_page("MainMenu")

    def start_camera(self):
        """
        Loads known faces and starts the live recognition loop.
        """
        # Load trained SVM model from pickle file
        self.known_encodings, self.known_rolls, self.known_names = load_known_faces()

        # Check if classifier is None (no model trained yet)
        if self.known_encodings is None:
            messagebox.showwarning("No Students",
                "No trained model found.\nPlease register students first and click 'Rebuild Face Data'.")
            return

        # Open webcam
        self.camera = cv2.VideoCapture(0)
        if not self.camera.isOpened():
            messagebox.showerror("Camera Error", "Could not open webcam.")
            return

        self.is_running = True
        self.start_btn.config(state="disabled")
        self.stop_btn.config(state="normal")
        self.present_today.clear()
        self.unknown_count = 0
        self.update_stats()

        # Start the recognition loop
        self.recognition_loop()

    def recognition_loop(self):
        """
        Main loop that reads camera frames, detects faces,
        recognizes them, and marks attendance.
        """
        if not self.is_running or self.camera is None:
            return

        ret, frame = self.camera.read()
        if not ret:
            self.after(10, self.recognition_loop)
            return

        # Flip for mirror effect
        frame = cv2.flip(frame, 1)

        # Get confidence threshold from slider (higher = more confident match required)
        confidence_threshold = float(self.tolerance_scale.get())

        # Recognize faces in this frame using traditional ML (SVM)
        results = recognize_face_from_frame(
            frame, self.known_encodings, self.known_rolls, self.known_names, confidence_threshold
        )

        # Draw rectangles and labels on the frame
        # New ML function returns (x, y, w, h) format
        for (x, y, w, h, roll, name) in results:
            if roll == "Unknown":
                color = (0, 0, 255)  # Red for unknown
                label = "Unknown Person"
            else:
                color = (0, 255, 0)  # Green for known
                label = f"{name} ({roll})"

            # Draw rectangle around face (x, y is top-left corner)
            cv2.rectangle(frame, (x, y), (x + w, y + h), color, 2)
            # Draw filled rectangle for text background
            cv2.rectangle(frame, (x, y + h + 5),
                          (x + w, y + h + 35), color, cv2.FILLED)
            # Put name text
            cv2.putText(frame, label, (x + 5, y + h + 28),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 255), 1)

            # ----- MARK ATTENDANCE LOGIC -----
            if roll != "Unknown" and roll not in self.present_today:
                # Try to mark attendance in database
                student = db.get_student_by_roll(roll)
                if student:
                    was_marked = db.mark_attendance(student["id"], roll, name)
                    if was_marked:
                        self.present_today.add(roll)
                        self.add_log(f"PRESENT: {name} ({roll})")
                        self.play_success_sound()
                        self.update_stats()
                    else:
                        # Already marked earlier today
                        self.present_today.add(roll)  # Remember so we don't keep trying
                        self.add_log(f"Already marked: {name}")
            elif roll == "Unknown":
                # Save screenshot of unknown person (once every 5 seconds max)
                self.save_unknown_screenshot(frame)

        # Convert frame to display in tkinter
        rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        rgb = cv2.resize(rgb, (640, 480))
        img = Image.fromarray(rgb)
        imgtk = ImageTk.PhotoImage(image=img)

        self.cam_lbl.imgtk = imgtk
        self.cam_lbl.configure(image=imgtk)

        # Repeat loop
        self.after(15, self.recognition_loop)

    def save_unknown_screenshot(self, frame):
        """
        Saves a screenshot of unknown faces to the 'unknown' folder.
        We limit to one screenshot per 3 seconds to avoid filling disk.
        """
        current_time = datetime.now()
        if hasattr(self, "_last_unknown_time"):
            diff = (current_time - self._last_unknown_time).total_seconds()
            if diff < 3:
                return
        self._last_unknown_time = current_time

        unknown_folder = os.path.join(os.path.dirname(os.path.abspath(__file__)), "unknown")
        os.makedirs(unknown_folder, exist_ok=True)

        filename = f"unknown_{current_time.strftime('%Y%m%d_%H%M%S')}.jpg"
        filepath = os.path.join(unknown_folder, filename)
        cv2.imwrite(filepath, frame)

        self.unknown_count += 1
        self.update_stats()
        self.add_log(f"UNKNOWN saved: {filename}")

    def stop_camera(self):
        """
        Stops the camera and releases resources.
        """
        self.is_running = False
        if self.camera is not None:
            self.camera.release()
            self.camera = None
        cv2.destroyAllWindows()

        self.start_btn.config(state="normal")
        self.stop_btn.config(state="disabled")
        self.cam_lbl.configure(image="", text="Press Start to Open Camera")

    def add_log(self, message):
        """
        Adds a line to the activity log text area.
        """
        self.log_text.config(state="normal")
        timestamp = datetime.now().strftime("%H:%M:%S")
        self.log_text.insert("1.0", f"[{timestamp}] {message}\n")
        # Keep only last 50 lines
        lines = self.log_text.get("1.0", "end").split("\n")
        if len(lines) > 50:
            self.log_text.delete("50.0", "end")
        self.log_text.config(state="disabled")

    def update_stats(self):
        """
        Updates the statistics label on the right panel.
        """
        self.stats_lbl.config(
            text=f"Present Today: {len(self.present_today)}\nUnknown Faces: {self.unknown_count}"
        )

    def play_success_sound(self):
        """
        Plays a beep sound when attendance is successfully marked.
        """
        try:
            import winsound
            winsound.MessageBeep(winsound.MB_ICONEXCLAMATION)
        except Exception:
            pass
