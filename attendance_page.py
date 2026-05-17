"""
=============================================================
ATTENDANCE MODULE - Face Recognition Attendance System
=============================================================
Ye page webcam open karta hai aur live camera se:
1. Faces detect karta hai
2. Faces ko recognize karta hai
3. Attendance mark karta hai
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

from constants import (
    PRIMARY_COLOR, SECONDARY_COLOR, BG_COLOR, CARD_BG, 
    TEXT_COLOR, SUCCESS_COLOR, DANGER_COLOR, ACCENT_COLOR
)

class AttendancePage(tk.Frame):
    def __init__(self, parent, controller):
        super().__init__(parent, bg=BG_COLOR)
        self.controller = controller

        # HEADER
        header = tk.Frame(self, bg=PRIMARY_COLOR, height=60)
        header.pack(fill="x")
        header.pack_propagate(False)

        tk.Label(header, text="Automatic Attendance", font=("Segoe UI", 16, "bold"), bg=PRIMARY_COLOR, fg="white").pack(side="left", padx=20, pady=10)

        back_btn = tk.Button(header, text="Back to Menu", font=("Segoe UI", 10, "bold"), bg="white", fg=PRIMARY_COLOR, cursor="hand2", width=12, command=lambda: self.go_back())
        back_btn.pack(side="right", padx=20, pady=12)

        # CONTENT
        content = tk.Frame(self, bg=BG_COLOR)
        content.pack(fill="both", expand=True, padx=20, pady=15)

        # LEFT: CAMERA
        cam_container = tk.Frame(content, bg="black", width=640, height=480, highlightbackground=PRIMARY_COLOR, highlightthickness=2)
        cam_container.pack(side="left", fill="both", expand=True)
        cam_container.pack_propagate(False)

        self.cam_lbl = tk.Label(cam_container, bg="black", text="Press Start to Open Camera", fg="white", font=("Segoe UI", 14))
        self.cam_lbl.pack(expand=True)

        # RIGHT: SIDE PANEL
        side_panel = tk.Frame(content, bg=CARD_BG, padx=20, pady=20, highlightbackground=PRIMARY_COLOR, highlightthickness=1)
        side_panel.pack(side="right", fill="y", padx=(15, 0))

        tk.Label(side_panel, text="Attendance Panel", font=("Segoe UI", 14, "bold"), bg=CARD_BG, fg=PRIMARY_COLOR).pack(anchor="w", pady=(0, 15))

        btn_frame = tk.Frame(side_panel, bg=CARD_BG)
        btn_frame.pack(fill="x", pady=(0, 15))

        self.start_btn = tk.Button(btn_frame, text="Start Camera", font=("Segoe UI", 11, "bold"), bg=SUCCESS_COLOR, fg="white", cursor="hand2", pady=6, command=self.start_camera, relief="flat", width=12)
        self.start_btn.pack(side="left", padx=(0, 10))

        self.stop_btn = tk.Button(btn_frame, text="Stop Camera", font=("Segoe UI", 11, "bold"), bg=DANGER_COLOR, fg="white", cursor="hand2", pady=6, command=self.stop_camera, relief="flat", width=12, state="disabled")
        self.stop_btn.pack(side="right")

        tk.Label(side_panel, text="Confidence Threshold", font=("Segoe UI", 10), bg=CARD_BG, fg=TEXT_COLOR).pack(anchor="w", pady=(10, 5))
        self.tolerance_scale = tk.Scale(side_panel, from_=0.0, to=1.0, resolution=0.1, orient="horizontal", length=200, bg=CARD_BG, highlightthickness=0)
        self.tolerance_scale.set(0.5) # Default 0.5 taake recognition easy ho
        self.tolerance_scale.pack(fill="x", pady=(0, 15))

        tk.Label(side_panel, text="Today Stats:", font=("Segoe UI", 12, "bold"), bg=CARD_BG, fg=PRIMARY_COLOR).pack(anchor="w", pady=(10, 5))
        self.stats_lbl = tk.Label(side_panel, text="Present: 0\nUnknown: 0", font=("Segoe UI", 11), bg=CARD_BG, fg=TEXT_COLOR, justify="left")
        self.stats_lbl.pack(anchor="w")

        tk.Label(side_panel, text="Recent Activity:", font=("Segoe UI", 12, "bold"), bg=CARD_BG, fg=PRIMARY_COLOR).pack(anchor="w", pady=(15, 5))
        self.log_text = tk.Text(side_panel, height=8, width=28, font=("Segoe UI", 9), bg="#fafafa", fg=TEXT_COLOR, relief="solid", bd=1, state="disabled")
        self.log_text.pack(fill="x")

        # INTERNAL STATE
        self.camera = None
        self.is_running = False
        self.model_data = None # Fixed: Store model data in one variable
        self.present_today = set()
        self.unknown_count = 0

    def go_back(self):
        self.stop_camera()
        self.controller.show_page("MainMenu")

    def start_camera(self):
        # Fixed: Handle single return value from load_known_faces
        self.model_data = load_known_faces()

        if self.model_data is None:
            messagebox.showwarning("No Students", "No trained model found. Please register students first.")
            return

        self.camera = cv2.VideoCapture(0)
        if not self.camera.isOpened():
            # Fixed: Properly handle camera failure
            messagebox.showerror("Camera Error", "Could not open webcam.")
            self.is_running = False
            self.start_btn.config(state="normal")
            return

        self.is_running = True
        self.start_btn.config(state="disabled")
        self.stop_btn.config(state="normal")
        
        # Sync with database: Load students who are already marked present today
        self.present_today.clear()
        self.last_seen = {} # Reset log timers
        today_date = datetime.now().strftime("%Y-%m-%d")
        records = db.get_attendance_by_date(today_date)
        
        for rec in records:
            self.present_today.add(rec["roll_number"])
            # Load historical records into the log
            self.add_log(f"HISTORY: {rec['full_name']} ({rec['roll_number']})")
            
        self.unknown_count = 0
        self.update_stats()
        self.recognition_loop()

    def recognition_loop(self):
        if not self.is_running or self.camera is None: return

        ret, frame = self.camera.read()
        if not ret:
            self.after(10, self.recognition_loop)
            return

        frame = cv2.flip(frame, 1)
        conf_threshold = float(self.tolerance_scale.get())

        # Fixed: Pass distance_threshold=1.5 for better matching
        results = recognize_face_from_frame(frame, self.model_data, conf_threshold, distance_threshold=1.5)

        for (x, y, w, h, roll, name) in results:
            if roll == "Unknown":
                color, label = (0, 0, 255), "Unknown Person"
            else:
                color, label = (0, 255, 0), f"{name} ({roll})"

            cv2.rectangle(frame, (x, y), (x + w, y + h), color, 2)
            cv2.rectangle(frame, (x, y + h + 5), (x + w, y + h + 35), color, cv2.FILLED)
            cv2.putText(frame, label, (x + 5, y + h + 28), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 255), 1)

            if roll != "Unknown":
                # If NOT marked in this session or DB yet
                if roll not in self.present_today:
                    student = db.get_student_by_roll(roll)
                    if student:
                        if db.mark_attendance(student["id"], roll, name):
                            self.present_today.add(roll)
                            self.add_log(f"PRESENT: {name} ({roll})")
                            self.play_success_sound()
                            self.update_stats()
                        else:
                            # In DB but not in our session list
                            self.present_today.add(roll)
                            self.add_log(f"ALREADY MARKED: {name}")
                            self.update_stats()
                
                # If they ARE already marked, show a reminder in the log every 5 seconds
                else:
                    curr_time = datetime.now()
                    last_time = self.last_seen.get(roll)
                    if last_time is None or (curr_time - last_time).total_seconds() > 5:
                        self.add_log(f"ALREADY PRESENT: {name}")
                        self.last_seen[roll] = curr_time

            elif roll == "Unknown":
                self.save_unknown_screenshot(frame)

        rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        rgb = cv2.resize(rgb, (640, 480))
        img = Image.fromarray(rgb)
        imgtk = ImageTk.PhotoImage(image=img)
        self.cam_lbl.imgtk = imgtk
        self.cam_lbl.configure(image=imgtk)

        self.after(15, self.recognition_loop)

    def save_unknown_screenshot(self, frame):
        current_time = datetime.now()
        if hasattr(self, "_last_unknown_time"):
            if (current_time - self._last_unknown_time).total_seconds() < 3:
                return

        self._last_unknown_time = current_time
        unknown_folder = os.path.join(os.path.dirname(os.path.abspath(__file__)), "unknown")
        os.makedirs(unknown_folder, exist_ok=True)
        filename = f"unknown_{current_time.strftime('%Y%m%d_%H%M%S')}.jpg"
        cv2.imwrite(os.path.join(unknown_folder, filename), frame)
        self.unknown_count += 1
        self.update_stats()
        self.add_log(f"UNKNOWN saved: {filename}")

    def stop_camera(self):
        self.is_running = False
        if self.camera is not None:
            self.camera.release()
            self.camera = None
        cv2.destroyAllWindows()
        self.start_btn.config(state="normal")
        self.stop_btn.config(state="disabled")
        self.cam_lbl.configure(image="", text="Press Start to Open Camera")

    def add_log(self, message):
        self.log_text.config(state="normal")
        timestamp = datetime.now().strftime("%H:%M:%S")
        self.log_text.insert("1.0", f"[{timestamp}] {message}\n")
        lines = self.log_text.get("1.0", "end").split("\n")
        if len(lines) > 50:
            self.log_text.delete("50.0", "end")
        self.log_text.config(state="disabled")

    def update_stats(self):
        self.stats_lbl.config(text=f"Present Today: {len(self.present_today)}\nUnknown Faces: {self.unknown_count}")

    def play_success_sound(self):
        # Fixed: Cross-platform beep sound
        try:
            import winsound
            winsound.MessageBeep(winsound.MB_ICONEXCLAMATION)
        except ImportError:
            print('\a') # Fallback beep
        except:
            pass