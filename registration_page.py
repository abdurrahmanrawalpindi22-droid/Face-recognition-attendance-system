"""
=============================================================================
REGISTRATION MODULE - Face Recognition Attendance System
=============================================================================
PURPOSE:
Is module ka kaam naye students ko register karna hai. 
Admin student ki details (Roll #, Name, etc.) fill karta hai aur 
camera se face samples capture karta hai.
=============================================================================
"""

import tkinter as tk
from tkinter import ttk, messagebox
import cv2
import os
from PIL import Image, ImageTk
import database as db
from face_utils import build_all_encodings

from constants import (PRIMARY_COLOR, SECONDARY_COLOR, BG_COLOR, CARD_BG, 
                       TEXT_COLOR, SUCCESS_COLOR, DANGER_COLOR, ACCENT_COLOR)


class RegistrationPage(tk.Frame):
    def __init__(self, parent, controller):
        super().__init__(parent, bg=BG_COLOR)
        self.controller = controller

        # HEADER SECTION
        header = tk.Frame(self, bg=PRIMARY_COLOR, height=60)
        header.pack(fill="x")
        header.pack_propagate(False)

        tk.Label(header, text="Student Registration",
                 font=("Segoe UI", 16, "bold"),
                 bg=PRIMARY_COLOR, fg="white").pack(side="left", padx=20, pady=10)

        back_btn = tk.Button(header, text="Back to Menu",
                             font=("Segoe UI", 10, "bold"),
                             bg="white", fg=PRIMARY_COLOR,
                             cursor="hand2", width=12,
                             command=lambda: controller.show_page("MainMenu"))
        back_btn.pack(side="right", padx=20, pady=12)

        # MAIN CONTENT AREA
        content = tk.Frame(self, bg=BG_COLOR)
        content.pack(fill="both", expand=True, padx=30, pady=20)

        # LEFT SIDE: FORM
        form_frame = tk.Frame(content, bg=CARD_BG, padx=25, pady=25,
                              highlightbackground=PRIMARY_COLOR, highlightthickness=1)
        form_frame.pack(side="left", fill="y", padx=(0, 20))

        tk.Label(form_frame, text="New Student Details",
                 font=("Segoe UI", 14, "bold"),
                 bg=CARD_BG, fg=PRIMARY_COLOR).pack(anchor="w", pady=(0, 20))

        tk.Label(form_frame, text="Roll Number *", font=("Segoe UI", 11), bg=CARD_BG, fg=TEXT_COLOR).pack(anchor="w")
        self.roll_entry = tk.Entry(form_frame, font=("Segoe UI", 12), width=28, relief="solid", bd=1)
        self.roll_entry.pack(fill="x", pady=(5, 15), ipady=4)

        tk.Label(form_frame, text="Full Name *", font=("Segoe UI", 11), bg=CARD_BG, fg=TEXT_COLOR).pack(anchor="w")
        self.name_entry = tk.Entry(form_frame, font=("Segoe UI", 12), width=28, relief="solid", bd=1)
        self.name_entry.pack(fill="x", pady=(5, 15), ipady=4)

        tk.Label(form_frame, text="Department *", font=("Segoe UI", 11), bg=CARD_BG, fg=TEXT_COLOR).pack(anchor="w")
        self.dept_var = tk.StringVar(value="Computer Science")
        self.dept_combo = ttk.Combobox(form_frame, textvariable=self.dept_var, values=["Computer Science", "Software Engineering", "IT"], font=("Segoe UI", 12), state="readonly")
        self.dept_combo.pack(fill="x", pady=(5, 15), ipady=4)

        tk.Label(form_frame, text="Class / Section *", font=("Segoe UI", 11), bg=CARD_BG, fg=TEXT_COLOR).pack(anchor="w")
        self.class_var = tk.StringVar(value="BSCS-5A")
        self.class_combo = ttk.Combobox(form_frame, textvariable=self.class_var, values=["BSCS-4A", "BSCS-4B"], font=("Segoe UI", 12), state="readonly")
        self.class_combo.pack(fill="x", pady=(5, 25), ipady=4)

        self.capture_btn = tk.Button(form_frame, text="Open Webcam & Capture Faces", font=("Segoe UI", 11, "bold"), bg=SECONDARY_COLOR, fg="white", cursor="hand2", pady=8, command=self.open_webcam, relief="flat")
        self.capture_btn.pack(fill="x", pady=(0, 10))

        self.stop_cam_btn = tk.Button(form_frame, text="Stop Camera", font=("Segoe UI", 11, "bold"), bg=DANGER_COLOR, fg="white", cursor="hand2", pady=8, command=self.stop_camera, relief="flat", state="disabled")
        self.stop_cam_btn.pack(fill="x", pady=(0, 10))

        self.save_btn = tk.Button(form_frame, text="Save Student to Database", font=("Segoe UI", 11, "bold"), bg=SUCCESS_COLOR, fg="white", cursor="hand2", pady=8, command=self.save_student, relief="flat", state="disabled")
        self.save_btn.pack(fill="x")

        self.status_lbl = tk.Label(form_frame, text="", font=("Segoe UI", 10), bg=CARD_BG, fg=TEXT_COLOR)
        self.status_lbl.pack(pady=(15, 0))

        self.progress_bar = ttk.Progressbar(form_frame, orient="horizontal", length=280, mode="determinate", maximum=20)
        self.progress_bar.pack(fill="x", pady=(0, 5))
        self.progress_lbl = tk.Label(form_frame, text="0 / 20 samples", font=("Segoe UI", 9), bg=CARD_BG, fg="gray")
        self.progress_lbl.pack()

        # RIGHT SIDE: PREVIEW
        self.cam_frame = tk.Frame(content, bg="black", width=500, height=420)
        self.cam_frame.pack(side="right", fill="both", expand=True)
        self.cam_frame.pack_propagate(False)

        self.cam_lbl = tk.Label(self.cam_frame, bg="black", text="Camera Preview", fg="white", font=("Segoe UI", 14))
        self.cam_lbl.pack(expand=True)

        # INTERNAL STATE
        self.captured_images = []
        self.current_camera = None
        self.is_capturing = False
        self.sample_count = 0
        self.current_frame = None
        self.auto_capture_timer = None

    def open_webcam(self):
        if self.is_capturing and self.current_camera is not None:
            return

        roll = self.roll_entry.get().strip()
        name = self.name_entry.get().strip()
        if not roll or not name:
            messagebox.showwarning("Missing Data", "Please enter Roll Number and Name first.")
            return

        self.captured_images = []
        self.sample_count = 0
        self.is_capturing = True
        self.capture_btn.config(state="disabled", text="Auto-Capturing...")
        self.stop_cam_btn.config(state="normal")
        self.save_btn.config(state="disabled")
        self.progress_bar['value'] = 0
        self.progress_lbl.config(text="0 / 20 samples")
        self.status_lbl.config(text="Look at the camera...", fg=ACCENT_COLOR)

        self.current_camera = cv2.VideoCapture(0)
        if not self.current_camera.isOpened():
            messagebox.showerror("Camera Error", "Webcam not found!")
            self.reset_ui_buttons()
            return

        # Start loops
        self.update_camera_frame()
        # Fixed: Start the auto-capture timer chain once
        self.auto_capture_and_continue()

    def update_camera_frame(self):
        """Fixed: Removed the recursive auto_capture timer from here to prevent timer spamming."""
        if not self.is_capturing or self.current_camera is None:
            return

        ret, frame = self.current_camera.read()
        if not ret: 
            self.after(10, self.update_camera_frame)
            return

        frame = cv2.flip(frame, 1)
        self.current_frame = frame.copy()

        face_cascade = cv2.CascadeClassifier(cv2.data.haarcascades + "haarcascade_frontalface_default.xml")
        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
        faces = face_cascade.detectMultiScale(gray, scaleFactor=1.3, minNeighbors=5)

        for (x, y, w, h) in faces:
            cv2.rectangle(frame, (x, y), (x + w, y + h), (0, 255, 0), 2)

        cv2.putText(frame, f"Captured: {self.sample_count}/20", (10, 30), cv2.FONT_HERSHEY_SIMPLEX, 0.8, (0, 255, 255), 2)

        rgb_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        rgb_frame = cv2.resize(rgb_frame, (500, 420))
        img = Image.fromarray(rgb_frame)
        imgtk = ImageTk.PhotoImage(image=img)

        self.cam_lbl.imgtk = imgtk
        self.cam_lbl.configure(image=imgtk)

        self.after(15, self.update_camera_frame)

    def auto_capture_and_continue(self):
        """Fixed: Only one timer chain is maintained here."""
        if not self.is_capturing or self.sample_count >= 20:
            return

        if self.current_frame is not None:
            self.capture_sample(self.current_frame)

        if self.sample_count >= 20:
            self.status_lbl.config(text="20 samples captured! Done.", fg=SUCCESS_COLOR)
            self.after(1000, self.stop_camera)
        else:
            # Fixed: Schedule next capture only after current one is done
            self.auto_capture_timer = self.after(500, self.auto_capture_and_continue)

    def capture_sample(self, frame):
        if self.sample_count >= 20: return

        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
        face_cascade = cv2.CascadeClassifier(cv2.data.haarcascades + "haarcascade_frontalface_default.xml")
        faces = face_cascade.detectMultiScale(gray, 1.3, 5)

        if len(faces) == 0: return

        (x, y, w, h) = sorted(faces, key=lambda f: f[2] * f[3])[-1]
        face_img = frame[y:y+h, x:x+w]
        face_img = cv2.resize(face_img, (200, 200))

        roll = self.roll_entry.get().strip()
        name = self.name_entry.get().strip()
        student_folder = os.path.join(os.path.dirname(os.path.abspath(__file__)), "images", "students", roll)
        os.makedirs(student_folder, exist_ok=True)

        with open(os.path.join(student_folder, "name.txt"), "w", encoding="utf-8") as f:
            f.write(name)

        from datetime import datetime
        filename = f"sample_{self.sample_count + 1}_{datetime.now().strftime('%H%M%S')}.jpg"
        cv2.imwrite(os.path.join(student_folder, filename), face_img)

        self.sample_count += 1
        self.status_lbl.config(text=f"Face Captured: {self.sample_count}/20", fg=SUCCESS_COLOR)
        self.progress_bar['value'] = self.sample_count
        self.progress_lbl.config(text=f"{self.sample_count} / 20 samples")

        # Fixed: Cross-platform beep
        try:
            import winsound
            winsound.MessageBeep()
        except ImportError:
            print('\a') # Simple system beep fallback
        except:
            pass

    def stop_camera(self):
        self.is_capturing = False
        if self.auto_capture_timer:
            self.after_cancel(self.auto_capture_timer)
            self.auto_capture_timer = None

        if self.current_camera:
            self.current_camera.release()
            self.current_camera = None

        self.cam_lbl.configure(image="", text="Camera Preview")
        self.capture_btn.config(state="normal", text="Open Webcam & Capture Faces")
        self.stop_cam_btn.config(state="disabled")

        if self.sample_count >= 20:
            self.save_btn.config(state="normal")
            self.status_lbl.config(text="Capture Done!", fg=SUCCESS_COLOR)
        else:
            self.status_lbl.config(text="Capture stopped early.", fg=DANGER_COLOR)

    def save_student(self):
        try:
            roll, name, dept, class_name = self.roll_entry.get().strip(), self.name_entry.get().strip(), self.dept_var.get(), self.class_var.get()
            if not all([roll, name, dept, class_name]): return
            
            img_path = os.path.join("images", "students", roll)
            if db.add_student(roll, name, dept, class_name, img_path):
                self.status_lbl.config(text="Training ML model...", fg=ACCENT_COLOR)
                self.update()
                build_all_encodings()
                messagebox.showinfo("Success", f"Student '{name}' registered!")
                self.reset_page()
                self.controller.show_page("MainMenu")
            else:
                messagebox.showerror("Error", "Roll Number already exists!")
        except Exception as e:
            messagebox.showerror("Error", str(e))

    def reset_page(self):
        self.stop_camera()
        self.roll_entry.delete(0, tk.END)
        self.name_entry.delete(0, tk.END)
        self.sample_count = 0
        self.progress_bar['value'] = 0
        self.progress_lbl.config(text="0 / 20 samples")
        self.save_btn.config(state="disabled")
        self.status_lbl.config(text="")

    def reset_ui_buttons(self):
        self.capture_btn.config(state="normal", text="Open Webcam & Capture Faces")
        self.stop_cam_btn.config(state="disabled")
        self.is_capturing = False
