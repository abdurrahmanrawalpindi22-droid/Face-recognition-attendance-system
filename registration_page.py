"""
=============================================================
REGISTRATION MODULE - Face Recognition Attendance System
=============================================================
This page lets the admin register a new student:
1. Fill in Roll Number, Name, Department, Class
2. Open webcam to capture multiple face samples
3. Save everything to database and image folder

How face capture works:
- We open the webcam using OpenCV
- We detect the face rectangle using OpenCV's Haar Cascade
- When user presses 'Space', we save the current frame
- We save 10-20 samples for good accuracy
- After saving, we rebuild the face encoding database
=============================================================
"""

import tkinter as tk
from tkinter import ttk, messagebox
import cv2                  # OpenCV for camera
import os
from PIL import Image, ImageTk  # Pillow for showing webcam preview in tkinter
import database as db
from face_utils import build_all_encodings

# Import colors from constants module
from constants import PRIMARY_COLOR, SECONDARY_COLOR, BG_COLOR, CARD_BG, TEXT_COLOR, SUCCESS_COLOR, DANGER_COLOR, ACCENT_COLOR


class RegistrationPage(tk.Frame):
    """
    Page for registering a new student.
    Parent = container frame, controller = MainApp instance.
    """

    def __init__(self, parent, controller):
        super().__init__(parent, bg=BG_COLOR)
        self.controller = controller

        # ----- Header -----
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

        # ----- Main Content (two columns) -----
        content = tk.Frame(self, bg=BG_COLOR)
        content.pack(fill="both", expand=True, padx=30, pady=20)

        # Left side: Form
        form_frame = tk.Frame(content, bg=CARD_BG, padx=25, pady=25,
                              highlightbackground=PRIMARY_COLOR, highlightthickness=1)
        form_frame.pack(side="left", fill="y", padx=(0, 20))

        tk.Label(form_frame, text="New Student Details",
                 font=("Segoe UI", 14, "bold"),
                 bg=CARD_BG, fg=PRIMARY_COLOR).pack(anchor="w", pady=(0, 20))

        # Roll Number
        tk.Label(form_frame, text="Roll Number *", font=("Segoe UI", 11),
                 bg=CARD_BG, fg=TEXT_COLOR).pack(anchor="w")
        self.roll_entry = tk.Entry(form_frame, font=("Segoe UI", 12),
                                   width=28, relief="solid", bd=1)
        self.roll_entry.pack(fill="x", pady=(5, 15), ipady=4)

        # Full Name
        tk.Label(form_frame, text="Full Name *", font=("Segoe UI", 11),
                 bg=CARD_BG, fg=TEXT_COLOR).pack(anchor="w")
        self.name_entry = tk.Entry(form_frame, font=("Segoe UI", 12),
                                   width=28, relief="solid", bd=1)
        self.name_entry.pack(fill="x", pady=(5, 15), ipady=4)

        # Department (Dropdown)
        tk.Label(form_frame, text="Department *", font=("Segoe UI", 11),
                 bg=CARD_BG, fg=TEXT_COLOR).pack(anchor="w")
        self.dept_var = tk.StringVar(value="Computer Science")
        dept_options = ["Computer Science", "Software Engineering", "Data Science",
                        "Information Technology", "Artificial Intelligence",
                        "Electrical Engineering", "Mechanical Engineering",
                        "Civil Engineering", "Business Administration"]
        self.dept_combo = ttk.Combobox(form_frame, textvariable=self.dept_var,
                                        values=dept_options, font=("Segoe UI", 12),
                                        state="readonly", width=26)
        self.dept_combo.pack(fill="x", pady=(5, 15), ipady=4)

        # Class (Dropdown)
        tk.Label(form_frame, text="Class / Section *", font=("Segoe UI", 11),
                 bg=CARD_BG, fg=TEXT_COLOR).pack(anchor="w")
        self.class_var = tk.StringVar(value="BSCS-5A")
        class_options = ["BSCS-1A", "BSCS-1B", "BSCS-2A", "BSCS-2B",
                         "BSCS-3A", "BSCS-3B", "BSCS-4A", "BSCS-4B",
                         "BSCS-5A", "BSCS-5B", "BSCS-6A", "BSCS-6B",
                         "BSCS-7A", "BSCS-7B", "BSCS-8A", "BSCS-8B",
                         "SE-1A", "SE-1B", "SE-2A", "SE-2B", "SE-3A", "SE-3B",
                         "SE-4A", "SE-4B", "DS-1A", "DS-1B", "DS-2A", "DS-2B"]
        self.class_combo = ttk.Combobox(form_frame, textvariable=self.class_var,
                                         values=class_options, font=("Segoe UI", 12),
                                         state="readonly", width=26)
        self.class_combo.pack(fill="x", pady=(5, 25), ipady=4)

        # Capture Button
        self.capture_btn = tk.Button(form_frame, text="Open Webcam & Capture Faces",
                                     font=("Segoe UI", 11, "bold"),
                                     bg=SECONDARY_COLOR, fg="white",
                                     activebackground=PRIMARY_COLOR,
                                     cursor="hand2", pady=8,
                                     command=self.open_webcam,
                                     relief="flat")
        self.capture_btn.pack(fill="x", pady=(0, 10))

        # Auto-Capture will happen automatically when camera opens

        # Stop Camera Button
        self.stop_cam_btn = tk.Button(form_frame, text="Stop Camera",
                                      font=("Segoe UI", 11, "bold"),
                                      bg=DANGER_COLOR, fg="white",
                                      activebackground="#d32f2f",
                                      cursor="hand2", pady=8,
                                      command=self.stop_camera,
                                      relief="flat", state="disabled")
        self.stop_cam_btn.pack(fill="x", pady=(0, 10))

        # Save Button (disabled until capture is done)
        self.save_btn = tk.Button(form_frame, text="Save Student to Database",
                                  font=("Segoe UI", 11, "bold"),
                                  bg=SUCCESS_COLOR, fg="white",
                                  activebackground="#388e3c",
                                  cursor="hand2", pady=8,
                                  command=self.save_student,
                                  relief="flat", state="disabled")
        self.save_btn.pack(fill="x")

        # Status Label
        self.status_lbl = tk.Label(form_frame, text="",
                                     font=("Segoe UI", 10),
                                     bg=CARD_BG, fg=TEXT_COLOR)
        self.status_lbl.pack(pady=(15, 0))

        # Progress Bar (shows sample capture progress)
        tk.Label(form_frame, text="Capture Progress", font=("Segoe UI", 10, "bold"),
                 bg=CARD_BG, fg=TEXT_COLOR).pack(anchor="w", pady=(15, 5))
        self.progress_bar = ttk.Progressbar(form_frame, orient="horizontal",
                                          length=280, mode="determinate",
                                          maximum=20)
        self.progress_bar.pack(fill="x", pady=(0, 5))
        self.progress_lbl = tk.Label(form_frame, text="0 / 20 samples",
                                      font=("Segoe UI", 9),
                                      bg=CARD_BG, fg="gray")
        self.progress_lbl.pack()

        # Right side: Webcam Preview Area
        self.cam_frame = tk.Frame(content, bg="black", width=500, height=420)
        self.cam_frame.pack(side="right", fill="both", expand=True)
        self.cam_frame.pack_propagate(False)

        self.cam_lbl = tk.Label(self.cam_frame, bg="black", text="Camera Preview",
                                fg="white", font=("Segoe UI", 14))
        self.cam_lbl.pack(expand=True)

        # ----- Internal State -----
        self.captured_images = []   # List of file paths where we saved images
        self.current_camera = None  # OpenCV VideoCapture object
        self.is_capturing = False   # Flag to control webcam loop
        self.sample_count = 0       # How many images saved so far
        self.current_frame = None   # Store current frame for auto capture
        self.auto_capture_timer = None  # Timer for auto-capturing

    def open_webcam(self):
        """
        Opens the webcam and starts showing live preview.
        User presses SPACE to capture a sample.
        Press ESC or click 'Stop' to close camera.
        """
        # Check if camera is already open
        if self.is_capturing and self.current_camera is not None:
            messagebox.showinfo("Camera Already Open", "Camera is already running. Press ESC to stop.")
            return

        # Validate form first
        roll = self.roll_entry.get().strip()
        name = self.name_entry.get().strip()
        dept = self.dept_var.get().strip()
        class_name = self.class_var.get().strip()
        if not roll or not name or not dept or not class_name:
            messagebox.showwarning("Missing Info", "Please fill all fields.")
            return

        # Reset state
        self.captured_images = []
        self.sample_count = 0
        self.is_capturing = True
        self.capture_btn.config(state="disabled", text="Auto-Capturing...")
        self.stop_cam_btn.config(state="normal")  # Enable stop button
        self.save_btn.config(state="disabled")
        self.progress_bar['value'] = 0  # Reset progress bar
        self.progress_lbl.config(text="0 / 20 samples")
        self.status_lbl.config(text="Auto-capturing 20 samples... Please look at camera", fg=ACCENT_COLOR)

        # Open default camera (0 = first webcam)
        self.current_camera = cv2.VideoCapture(0)
        if not self.current_camera.isOpened():
            messagebox.showerror("Camera Error", "Could not open webcam. Please check your camera.")
            self.capture_btn.config(state="normal", text="Open Webcam & Capture Faces")
            self.stop_cam_btn.config(state="disabled")
            self.is_capturing = False
            return

        # Start the live preview loop
        self.update_camera_frame()

    def update_camera_frame(self):
        """
        This function runs repeatedly while the camera is open.
        It reads a frame, shows it in the GUI, and checks for key presses.
        """
        if not self.is_capturing or self.current_camera is None:
            return

        ret, frame = self.current_camera.read()
        if not ret:
            return

        # Flip horizontally so it looks like a mirror (easier for user)
        frame = cv2.flip(frame, 1)

        # Store current frame for manual capture
        self.current_frame = frame.copy()

        # Detect face rectangle using Haar Cascade (simple and fast)
        # We load the built-in OpenCV face detector
        face_cascade = cv2.CascadeClassifier(cv2.data.haarcascades + "haarcascade_frontalface_default.xml")
        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
        faces = face_cascade.detectMultiScale(gray, scaleFactor=1.3, minNeighbors=5)

        # Draw green rectangle around detected faces
        for (x, y, w, h) in faces:
            cv2.rectangle(frame, (x, y), (x + w, y + h), (0, 255, 0), 2)

        # Show count on frame
        cv2.putText(frame, f"Samples: {self.sample_count}", (10, 30),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.8, (0, 255, 255), 2)
        cv2.putText(frame, "Click Capture Button | ESC to Stop", (10, frame.shape[0] - 10),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 255), 1)

        # Convert BGR (OpenCV) to RGB (Pillow/Tkinter)
        rgb_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        # Resize to fit the preview area nicely
        rgb_frame = cv2.resize(rgb_frame, (500, 420))

        # Convert to PIL Image and then to ImageTk format
        img = Image.fromarray(rgb_frame)
        imgtk = ImageTk.PhotoImage(image=img)

        # Update the label with new image
        self.cam_lbl.imgtk = imgtk  # Keep a reference so GC doesn't delete it
        self.cam_lbl.configure(image=imgtk)

        # Auto-capture logic - capture every 500ms until we have 20 samples
        if self.sample_count < 20:
            self.auto_capture_timer = self.after(500, lambda: self.auto_capture_and_continue())

        # Continue camera loop
        self.after(15, self.update_camera_frame)

    def auto_capture_and_continue(self):
        """
        Automatically captures a sample and schedules the next capture.
        Stops when we reach 20 samples.
        """
        if not self.is_capturing or self.sample_count >= 20:
            return

        if self.current_frame is not None:
            self.capture_sample(self.current_frame)

        # Auto-stop when we reach 20 samples
        if self.sample_count >= 20:
            self.status_lbl.config(text="20 samples captured! Stopping camera...", fg=SUCCESS_COLOR)
            self.after(1000, self.stop_camera)  # Stop after 1 second delay

    def manual_capture(self):
        """Legacy method - no longer used with auto-capture."""
        pass

    def capture_sample(self, frame):
        """
        Saves the current frame as an image file.
        We save up to 15 samples per student.
        """
        if self.sample_count >= 20:
            return  # Max 20 samples

        roll = self.roll_entry.get().strip()
        name = self.name_entry.get().strip()

        # Create folder for this student: images/students/<roll_number>/
        student_folder = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                                      "images", "students", roll)
        os.makedirs(student_folder, exist_ok=True)

        # Save a text file with the student's name (for face_utils to read later)
        name_file = os.path.join(student_folder, "name.txt")
        with open(name_file, "w", encoding="utf-8") as f:
            f.write(name)

        # Save image with unique filename using timestamp
        from datetime import datetime
        filename = f"sample_{self.sample_count + 1}_{datetime.now().strftime('%H%M%S')}.jpg"
        filepath = os.path.join(student_folder, filename)
        cv2.imwrite(filepath, frame)

        self.captured_images.append(filepath)
        self.sample_count += 1
        self.status_lbl.config(text=f"Auto-captured: {self.sample_count}/20 samples", fg=SUCCESS_COLOR)
        # Update progress bar
        self.progress_bar['value'] = self.sample_count
        self.progress_lbl.config(text=f"{self.sample_count} / 20 samples")

        # Play a simple beep sound using winsound (built-in on Windows)
        try:
            import winsound
            winsound.MessageBeep()
        except Exception:
            pass  # Sound is optional, ignore errors

    def stop_camera(self):
        """
        Closes the webcam and enables the Save button.
        """
        self.is_capturing = False

        # Cancel any pending auto-capture timer
        if self.auto_capture_timer is not None:
            self.after_cancel(self.auto_capture_timer)
            self.auto_capture_timer = None

        if self.current_camera is not None:
            self.current_camera.release()
            self.current_camera = None

        cv2.destroyAllWindows()

        # Re-enable the capture button
        self.capture_btn.config(state="normal", text="Open Webcam & Capture Faces")
        self.stop_cam_btn.config(state="disabled")  # Disable stop button

        # Clear the camera preview
        self.cam_lbl.configure(image="", text="Camera Preview")
        self.current_frame = None

        if self.sample_count >= 20:
            self.save_btn.config(state="normal")
            self.status_lbl.config(
                text=f"Done! {self.sample_count} images auto-captured. Click 'Save Student' to store.",
                fg=SUCCESS_COLOR)
        elif self.sample_count > 0:
            self.save_btn.config(state="disabled")
            self.status_lbl.config(
                text=f"Auto-captured {self.sample_count}/20 images. Waiting for more...",
                fg=ACCENT_COLOR)
        else:
            self.status_lbl.config(text="No images captured.", fg=DANGER_COLOR)

    def save_student(self):
        """
        Saves student info to database and rebuilds face encodings.
        """
        try:
            print(f"Save button clicked. Sample count: {self.sample_count}")
            roll = self.roll_entry.get().strip()
            name = self.name_entry.get().strip()
            dept = self.dept_var.get().strip()
            class_name = self.class_var.get().strip()

            print(f"Form data: roll={roll}, name={name}, dept={dept}, class={class_name}")

            if not all([roll, name, dept, class_name]):
                messagebox.showwarning("Missing Info", "Please fill all fields.")
                print("Missing fields")
                return

            if self.sample_count < 20:
                messagebox.showwarning("Not Enough Samples", 
                    f"System auto-captured {self.sample_count} samples. Need 20 total.\nPlease open camera again.")
                print(f"Not enough samples: {self.sample_count}")
                return

            print("Proceeding to save...")
            # Folder path where images are stored
            image_folder = os.path.join("images", "students", roll)

            # Add to database
            success = db.add_student(roll, name, dept, class_name, image_folder)
            print(f"Database add result: {success}")
            if not success:
                messagebox.showerror("Error", f"Roll Number '{roll}' already exists!")
                return

            # Rebuild face encodings so the new student is recognized
            print("Building face model...")
            count = build_all_encodings()
            print(f"Model built with {count} samples")

            messagebox.showinfo("Success",
                f"Student '{name}' registered successfully!\n"
                f"Face encodings rebuilt: {count} total samples.")

            # Reset form
            self.roll_entry.delete(0, tk.END)
            self.name_entry.delete(0, tk.END)
            self.sample_count = 0
            self.captured_images = []
            self.save_btn.config(state="disabled")
            self.progress_bar['value'] = 0  # Reset progress bar
            self.progress_lbl.config(text="0 / 15 samples")
            self.status_lbl.config(text="Student saved successfully. Register another?", fg=SUCCESS_COLOR)

            # Go back to main menu after saving
            self.reset_page()
            self.controller.show_page("MainMenu")
        except Exception as e:
            messagebox.showerror("Error", f"Failed to save student: {str(e)}")
            print(f"Error in save_student: {e}")
            import traceback
            traceback.print_exc()

    def reset_page(self):
        """
        Fully resets the registration page when leaving or returning.
        Clears all fields, camera preview, and internal state.
        """
        # Stop camera if running
        if self.is_capturing:
            self.is_capturing = False
            # Cancel any pending auto-capture timer
            if self.auto_capture_timer is not None:
                self.after_cancel(self.auto_capture_timer)
                self.auto_capture_timer = None
            if self.current_camera is not None:
                self.current_camera.release()
                self.current_camera = None
            cv2.destroyAllWindows()

        # Reset form fields
        self.roll_entry.delete(0, tk.END)
        self.name_entry.delete(0, tk.END)

        # Reset internal state
        self.captured_images = []
        self.sample_count = 0
        self.current_frame = None
        self.auto_capture_timer = None

        # Reset progress bar
        self.progress_bar['value'] = 0
        self.progress_lbl.config(text="0 / 20 samples")

        # Reset camera preview
        self.cam_lbl.configure(image="", text="Camera Preview")

        # Reset buttons
        self.capture_btn.config(state="normal", text="Open Webcam & Capture Faces")
        self.stop_cam_btn.config(state="disabled")
        self.save_btn.config(state="disabled")

        # Reset status
        self.status_lbl.config(text="", fg=TEXT_COLOR)
