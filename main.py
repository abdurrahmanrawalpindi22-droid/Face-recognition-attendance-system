"""
=============================================================
MAIN APPLICATION - Face Recognition Attendance System
=============================================================
This is the ENTRY POINT of the entire application.
When you run:  python main.py
This script:
1. Initializes the SQLite database
2. Opens a login window
3. After successful login, shows the main menu
4. Lets you navigate between:
   - Registration Page
   - Attendance Page
   - Dashboard Page

Architecture:
- We use tkinter (built-in Python GUI library)
- We use a "controller" pattern:
  MainApp is the main window (Tk root)
  It creates frames for each page and stacks them
  Only the active page is visible at a time
=============================================================
"""

import tkinter as tk              # Standard Python GUI library
from tkinter import messagebox  # messagebox = popup dialogs
import os
import sys

# Add the project folder to Python path so imports work
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, BASE_DIR)

# Import our own modules
import database as db
from face_utils import build_all_encodings
from constants import (PRIMARY_COLOR, SECONDARY_COLOR, ACCENT_COLOR,
                       BG_COLOR, CARD_BG, TEXT_COLOR, SUCCESS_COLOR, DANGER_COLOR)

# Import the page modules (we will create these files next)
from registration_page import RegistrationPage
from attendance_page import AttendancePage
from dashboard_page import DashboardPage


import utils.transport
import utils.session
class MainApp(tk.Tk):
    """
    This is the MAIN WINDOW of our application.
    It inherits from tk.Tk (the root window).
    """

    def __init__(self):
        super().__init__()

        # ----- Window Settings -----
        self.title("Face Recognition Attendance System")
        self.geometry("1100x700")
        self.configure(bg=BG_COLOR)
        self.resizable(True, True)

        # Try to set a nice icon (if available)
        try:
            self.iconbitmap(os.path.join(BASE_DIR, "icon.ico"))
        except tk.TclError:
            pass  # Icon not found, that's okay

        # ----- Initialize Database -----
        db.init_database()

        # ----- Container Frame (holds all pages) -----
        # We use a single container frame and stack pages on top of each other
        self.container = tk.Frame(self, bg=BG_COLOR)
        self.container.pack(fill="both", expand=True)
        # Make the container use grid layout with weight so pages fill space
        self.container.grid_rowconfigure(0, weight=1)
        self.container.grid_columnconfigure(0, weight=1)

        # ----- Create All Pages -----
        # Dictionary to store page frames by name
        self.pages = {}

        for PageClass in (LoginPage, MainMenu, RegistrationPage, AttendancePage, DashboardPage):
            page_name = PageClass.__name__
            frame = PageClass(parent=self.container, controller=self)
            self.pages[page_name] = frame
            # Put all pages in the same grid cell (they stack on top of each other)
            frame.grid(row=0, column=0, sticky="nsew")

        # Show login page first
        self.show_page("LoginPage")

    def show_page(self, page_name):
        """
        Brings the requested page to the front (makes it visible).
        """
        frame = self.pages[page_name]
        frame.tkraise()  # Raise this frame above all others

        # Optional: refresh data when certain pages are opened
        if page_name == "DashboardPage":
            frame.refresh_data()
        elif page_name == "RegistrationPage":
            frame.reset_page()


class LoginPage(tk.Frame):
    """
    The FIRST screen users see.
    Asks for admin username and password.
    """

    def __init__(self, parent, controller):
        super().__init__(parent, bg=BG_COLOR)
        self.controller = controller

        # Center everything vertically and horizontally
        self.place(relx=0.5, rely=0.5, anchor="center")

        # ----- Login Card (white box in center) -----
        card = tk.Frame(self, bg=CARD_BG, padx=40, pady=40,
                        highlightbackground=PRIMARY_COLOR, highlightthickness=2)
        card.pack()

        # ----- Title -----
        title = tk.Label(card, text="UNIVERSITY ATTENDANCE",
                         font=("Segoe UI", 20, "bold"),
                         bg=CARD_BG, fg=PRIMARY_COLOR)
        title.pack(pady=(0, 5))

        subtitle = tk.Label(card, text="Face Recognition System",
                            font=("Segoe UI", 14),
                            bg=CARD_BG, fg=SECONDARY_COLOR)
        subtitle.pack(pady=(0, 25))

        # ----- Username -----
        tk.Label(card, text="Admin Username", font=("Segoe UI", 11),
                 bg=CARD_BG, fg=TEXT_COLOR).pack(anchor="w")
        self.username_entry = tk.Entry(card, font=("Segoe UI", 12),
                                       width=30, relief="solid", bd=1)
        self.username_entry.pack(pady=(5, 15), ipady=5)
        self.username_entry.insert(0, "admin")  # Default for easy testing

        # ----- Password -----
        tk.Label(card, text="Password", font=("Segoe UI", 11),
                 bg=CARD_BG, fg=TEXT_COLOR).pack(anchor="w")
        self.password_entry = tk.Entry(card, font=("Segoe UI", 12),
                                       width=30, relief="solid", bd=1, show="*")
        self.password_entry.pack(pady=(5, 25), ipady=5)
        self.password_entry.insert(0, "admin123")

        # ----- Login Button -----
        login_btn = tk.Button(card, text="LOGIN",
                              font=("Segoe UI", 12, "bold"),
                              bg=PRIMARY_COLOR, fg="white",
                              activebackground=SECONDARY_COLOR,
                              activeforeground="white",
                              cursor="hand2",
                              width=25, pady=8,
                              command=self.do_login,
                              relief="flat")
        login_btn.pack(pady=(0, 10))

        # Bind Enter key to login
        self.username_entry.bind("<Return>", lambda e: self.do_login())
        self.password_entry.bind("<Return>", lambda e: self.do_login())

        # ----- Footer -----
        footer = tk.Label(card, text="Default: admin / admin123",
                          font=("Segoe UI", 9), bg=CARD_BG, fg="gray")
        footer.pack(pady=(10, 0))

    def do_login(self):
        """
        Checks username and password against the database.
        If correct, shows the main menu.
        """
        username = self.username_entry.get().strip()
        password = self.password_entry.get().strip()

        if db.verify_admin(username, password):
            self.controller.show_page("MainMenu")
        else:
            messagebox.showerror("Login Failed", "Invalid username or password!")


class MainMenu(tk.Frame):
    """
    The navigation hub after login.
    Shows big buttons to go to Registration, Attendance, or Dashboard.
    """

    def __init__(self, parent, controller):
        super().__init__(parent, bg=BG_COLOR)
        self.controller = controller

        # ----- Top Header Bar -----
        header = tk.Frame(self, bg=PRIMARY_COLOR, height=70)
        header.pack(fill="x")
        header.pack_propagate(False)

        tk.Label(header, text="Face Recognition Attendance System",
                 font=("Segoe UI", 18, "bold"),
                 bg=PRIMARY_COLOR, fg="white").pack(side="left", padx=20, pady=10)

        logout_btn = tk.Button(header, text="Logout",
                               font=("Segoe UI", 10, "bold"),
                               bg=DANGER_COLOR, fg="white",
                               activebackground="#d32f2f",
                               cursor="hand2", width=10,
                               command=lambda: controller.show_page("LoginPage"))
        logout_btn.pack(side="right", padx=20, pady=15)

        # ----- Main Content Area -----
        content = tk.Frame(self, bg=BG_COLOR)
        content.pack(expand=True, fill="both", padx=50, pady=50)

        tk.Label(content, text="Main Menu",
                 font=("Segoe UI", 24, "bold"),
                 bg=BG_COLOR, fg=PRIMARY_COLOR).pack(pady=(0, 30))

        # ----- Button Grid -----
        btn_frame = tk.Frame(content, bg=BG_COLOR)
        btn_frame.pack()

        # Button 1: Register Student
        self.create_menu_button(btn_frame, "Register Student",
                                "Add new students with face samples",
                                PRIMARY_COLOR,
                                lambda: controller.show_page("RegistrationPage"),
                                0, 0)

        # Button 2: Mark Attendance
        self.create_menu_button(btn_frame, "Mark Attendance",
                                "Open camera & auto-mark attendance",
                                SUCCESS_COLOR,
                                lambda: controller.show_page("AttendancePage"),
                                0, 1)

        # Button 3: Dashboard
        self.create_menu_button(btn_frame, "Admin Dashboard",
                                "View records, reports & export",
                                SECONDARY_COLOR,
                                lambda: controller.show_page("DashboardPage"),
                                1, 0)

        # Button 4: Rebuild Face Data
        self.create_menu_button(btn_frame, "Rebuild Face Data",
                                "Refresh AI model after registration",
                                ACCENT_COLOR,
                                self.rebuild_faces,
                                1, 1)

    def create_menu_button(self, parent, title, subtitle, color, command, row, col):
        """
        Helper to create a big square menu button.
        """
        btn = tk.Frame(parent, bg=CARD_BG, width=280, height=180,
                       highlightbackground=color, highlightthickness=2,
                       cursor="hand2")
        btn.grid(row=row, column=col, padx=20, pady=20)
        btn.grid_propagate(False)

        # Click anywhere on the card to trigger command
        btn.bind("<Button-1>", lambda e: command())

        title_lbl = tk.Label(btn, text=title, font=("Segoe UI", 16, "bold"),
                             bg=CARD_BG, fg=color)
        title_lbl.pack(expand=True)
        title_lbl.bind("<Button-1>", lambda e: command())

        sub_lbl = tk.Label(btn, text=subtitle, font=("Segoe UI", 10),
                           bg=CARD_BG, fg="gray")
        sub_lbl.pack(pady=(0, 20))
        sub_lbl.bind("<Button-1>", lambda e: command())

    def rebuild_faces(self):
        """
        Re-scans all student images and rebuilds the face encoding file.
        This must be done after adding new students.
        """
        count = build_all_encodings()
        messagebox.showinfo("Rebuild Complete",
                            f"Successfully loaded {count} face encodings.")


# ============================================================
# MAIN ENTRY POINT
# ============================================================
if __name__ == "__main__":
    # Create the application window
    app = MainApp()

    # Start the tkinter event loop (keeps window open)
    app.mainloop()
