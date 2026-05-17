"""
=============================================================================
ADMIN DASHBOARD MODULE - Face Recognition Attendance System
=============================================================================
PURPOSE:
This module creates the 'Admin Dashboard' where the administrator can 
manage the entire system. It acts as the "Central Control Room".

MAIN FEATURES:
1. Student Management: View and delete registered students.
2. Attendance Logs: View history by date or see all records.
3. Export Data: Save attendance reports as CSV or Excel files.
4. Statistical Reports: Auto-calculate attendance % for the entire class.

TECH STACK:
- Tkinter: For building the windows and buttons.
- ttk (Treeview): For creating the data tables (rows and columns).
- openpyxl: To generate professional Excel files.
=============================================================================
"""

import tkinter as tk                # Standard GUI library
from tkinter import ttk, messagebox, filedialog # Tables, Popups, and File Save dialogs
import csv                          # To handle CSV file format
import os                           # To handle file paths and folders
from datetime import datetime       # To handle dates (today, yesterday, etc.)
from openpyxl import Workbook # for excel files
# Import our custom database functions
import database as db

# Import our pre-defined color theme
from constants import (PRIMARY_COLOR, SECONDARY_COLOR, BG_COLOR, CARD_BG, 
                       TEXT_COLOR, SUCCESS_COLOR, DANGER_COLOR, ACCENT_COLOR)


class DashboardPage(tk.Frame):
    """
    This class creates the Dashboard Screen. 
    It is a 'Frame' that gets swapped into the main window.
    """

    def __init__(self, parent, controller):
        """
        INITIALIZATION: Sets up the main layout when the page is first created.
        """
        super().__init__(parent, bg=BG_COLOR)
        self.controller = controller  # Reference to the MainApp to switch pages

        # ---------------------------------------------------------
        # HEADER SECTION (The Blue Bar at the top)
        # ---------------------------------------------------------
        header = tk.Frame(self, bg=PRIMARY_COLOR, height=60)
        header.pack(fill="x")
        header.pack_propagate(False) # Prevents the frame from shrinking to fit text

        # Title Label
        tk.Label(header, text="Admin Dashboard",
                 font=("Segoe UI", 16, "bold"),
                 bg=PRIMARY_COLOR, fg="white").pack(side="left", padx=20, pady=10)

        # Back Button to return to the Main Menu
        back_btn = tk.Button(header, text="Back to Menu",
                             font=("Segoe UI", 10, "bold"),
                             bg="white", fg=PRIMARY_COLOR,
                             cursor="hand2", width=12,
                             command=lambda: controller.show_page("MainMenu"))
        back_btn.pack(side="right", padx=20, pady=12)

        # ---------------------------------------------------------
        # TAB NAVIGATION (Buttons to switch between sub-pages)
        # ---------------------------------------------------------
        tab_bar = tk.Frame(self, bg=CARD_BG, height=45)
        tab_bar.pack(fill="x", padx=20, pady=(15, 0))
        tab_bar.pack_propagate(False)

        self.tabs = {} # To store button references so we can change their colors
        tab_names = [("Students List", "students"), ("Attendance Logs", "attendance"),
                     ("Full Reports", "reports")]

        # Create a button for each tab
        for i, (label, key) in enumerate(tab_names):
            btn = tk.Button(tab_bar, text=label, font=("Segoe UI", 10, "bold"),
                            bg=PRIMARY_COLOR, fg="white", cursor="hand2",
                            relief="flat", padx=15,
                            command=lambda k=key: self.switch_tab(k))
            btn.pack(side="left", padx=(20 if i == 0 else 5, 0), pady=7)
            self.tabs[key] = btn

        # ---------------------------------------------------------
        # MAIN CONTENT AREA (Where tables and search forms appear)
        # ---------------------------------------------------------
        self.content_frame = tk.Frame(self, bg=BG_COLOR)
        self.content_frame.pack(fill="both", expand=True, padx=20, pady=15)

        # Pre-build all the tab contents (they are hidden by default)
        self.build_students_tab()
        self.build_attendance_tab()
        self.build_reports_tab()

        self.current_tab_key = None
        self.switch_tab("students")  # Start by showing the "Students" list

    # =========================================================================
    # TAB SWITCHING LOGIC
    # =========================================================================
    def switch_tab(self, key):
        """
        This function handles the logic of hiding old frames and showing the new one.
        It also updates the tab button colors to show which one is 'Active'.
        """
        # 1. Hide all frames using pack_forget()
        for frame in [self.students_frame, self.attendance_frame, self.reports_frame]:
            frame.pack_forget()

        # 2. Show only the one user clicked on
        if key == "students":
            self.students_frame.pack(fill="both", expand=True)
            self.load_students_table()
        elif key == "attendance":
            self.attendance_frame.pack(fill="both", expand=True)
            self.load_attendance_table()
        elif key == "reports":
            self.reports_frame.pack(fill="both", expand=True)
            self.load_reports()

        # 3. Highlight the active button (Secondary color) and reset others (Primary color)
        for k, btn in self.tabs.items():
            if k == key:
                btn.config(bg=SECONDARY_COLOR)
            else:
                btn.config(bg=PRIMARY_COLOR)

        self.current_tab_key = key

    # =========================================================================
    # TAB 1: REGISTERED STUDENTS LIST
    # =========================================================================
    def build_students_tab(self):
        """Creates the UI for viewing and deleting students."""
        self.students_frame = tk.Frame(self.content_frame, bg=BG_COLOR)

        # Toolbar for buttons
        toolbar = tk.Frame(self.students_frame, bg=BG_COLOR)
        toolbar.pack(fill="x", pady=(0, 10))

        tk.Button(toolbar, text="↻ Refresh List", font=("Segoe UI", 9, "bold"),
                  bg=ACCENT_COLOR, fg="white", cursor="hand2",
                  command=self.load_students_table).pack(side="left", padx=(0, 10))

        tk.Button(toolbar, text="🗑 Delete Selected", font=("Segoe UI", 9, "bold"),
                  bg=DANGER_COLOR, fg="white", cursor="hand2",
                  command=self.delete_selected_student).pack(side="left")

        # TREEVIEW: This is the table widget
        cols = ("Roll", "Name", "Department", "Class", "Date Registered")
        self.student_tree = ttk.Treeview(self.students_frame, columns=cols,
                                          show="headings", height=18)

        # Set headings and column widths
        for col in cols:
            self.student_tree.heading(col, text=col)
            self.student_tree.column(col, width=150, anchor="center")

        # Scrollbar so user can scroll through many students
        vsb = ttk.Scrollbar(self.students_frame, orient="vertical",
                            command=self.student_tree.yview)
        self.student_tree.configure(yscrollcommand=vsb.set)

        self.student_tree.pack(side="left", fill="both", expand=True)
        vsb.pack(side="right", fill="y")

    def load_students_table(self):
        """Fetches data from the database and puts it into the table rows."""
        # First, clear any old data in the table
        for row in self.student_tree.get_children():
            self.student_tree.delete(row)

        # Get data from database.py
        students = db.get_all_students()
        for s in students:
            self.student_tree.insert("", "end", values=(
                s["roll_number"], s["full_name"],
                s["department"], s["class_name"], s["created_at"]
            ))

    def delete_selected_student(self):
        """Handles deleting a student when the admin clicks 'Delete Selected'."""
        selected = self.student_tree.selection() # Get the clicked row
        if not selected:
            messagebox.showwarning("No Selection", "Please select a student to delete.")
            return

        # Get the Roll Number from the selected row
        item = self.student_tree.item(selected[0])
        roll = item["values"][0]
        name = item["values"][1]

        # Ask for confirmation before deleting
        if messagebox.askyesno("Confirm Delete",
                               f"Are you sure you want to delete\n{name} ({roll})?\n"
                               "This will also delete their attendance history."):
            db.delete_student(roll)
            self.load_students_table() # Refresh the table
            messagebox.showinfo("Deleted", "Student removed from system.")

    # =========================================================================
    # TAB 2: ATTENDANCE HISTORY
    # =========================================================================
    def build_attendance_tab(self):
        """Creates the UI for viewing attendance records."""
        self.attendance_frame = tk.Frame(self.content_frame, bg=BG_COLOR)

        # Toolbar with date entry and export buttons
        toolbar = tk.Frame(self.attendance_frame, bg=BG_COLOR)
        toolbar.pack(fill="x", pady=(0, 10))

        tk.Label(toolbar, text="Select Date:", font=("Segoe UI", 10),
                 bg=BG_COLOR, fg=TEXT_COLOR).pack(side="left")

        self.date_entry = tk.Entry(toolbar, font=("Segoe UI", 10),
                                   width=12, relief="solid", bd=1)
        self.date_entry.pack(side="left", padx=(5, 10))
        self.date_entry.insert(0, datetime.now().strftime("%Y-%m-%d"))

        # Action Buttons
        tk.Button(toolbar, text="Filter by Date", font=("Segoe UI", 9, "bold"),
                  bg=PRIMARY_COLOR, fg="white", cursor="hand2",
                  command=self.load_attendance_by_date).pack(side="left", padx=(0, 10))

        tk.Button(toolbar, text="Show All History", font=("Segoe UI", 9, "bold"),
                  bg=SECONDARY_COLOR, fg="white", cursor="hand2",
                  command=self.load_attendance_table).pack(side="left", padx=(0, 10))

        tk.Button(toolbar, text="📥 Export CSV", font=("Segoe UI", 9, "bold"),
                  bg=SUCCESS_COLOR, fg="white", cursor="hand2",
                  command=self.export_attendance_csv).pack(side="left", padx=(10, 0))

        tk.Button(toolbar, text="📊 Export Excel", font=("Segoe UI", 9, "bold"),
                  bg=ACCENT_COLOR, fg="white", cursor="hand2",
                  command=self.export_attendance_excel).pack(side="left", padx=(10, 0))

        # Attendance Table
        cols = ("Roll", "Name", "Department", "Class", "Date", "Time", "Status")
        self.attendance_tree = ttk.Treeview(self.attendance_frame, columns=cols,
                                            show="headings", height=18)

        for col in cols:
            self.attendance_tree.heading(col, text=col)
            self.attendance_tree.column(col, width=120, anchor="center")

        vsb = ttk.Scrollbar(self.attendance_frame, orient="vertical",
                            command=self.attendance_tree.yview)
        self.attendance_tree.configure(yscrollcommand=vsb.set)

        self.attendance_tree.pack(side="left", fill="both", expand=True)
        vsb.pack(side="right", fill="y")

    def load_attendance_table(self):
        """Loads every single attendance record ever made."""
        for row in self.attendance_tree.get_children():
            self.attendance_tree.delete(row)

        records = db.get_all_attendance()
        for r in records:
            self.attendance_tree.insert("", "end", values=(
                r["roll_number"], r["full_name"], r.get("department", ""),
                r.get("class_name", ""), r["date"], r["time"], r["status"]
            ))

    def load_attendance_by_date(self):
        """Loads attendance only for the date typed in the box."""
        date_str = self.date_entry.get().strip()
        for row in self.attendance_tree.get_children():
            self.attendance_tree.delete(row)

        records = db.get_attendance_by_date(date_str)
        for r in records:
            self.attendance_tree.insert("", "end", values=(
                r["roll_number"], r["full_name"], r.get("department", ""),
                r.get("class_name", ""), r["date"], r["time"], r["status"]
            ))

        if not records:
            messagebox.showinfo("No Records", f"No one was marked present on {date_str}.")

    # ---------------------------------------------------------
    # EXPORT FUNCTIONS (CSV & EXCEL)
    # ---------------------------------------------------------
    def export_attendance_csv(self):
        """Saves what you see in the table to a .csv file."""
        filename = filedialog.asksaveasfilename(
            defaultextension=".csv",
            filetypes=[("CSV files", "*.csv")],
            initialfile=f"Attendance_Report_{datetime.now().strftime('%Y%m%d')}"
        )
        if not filename: return

        # Extract data from the UI table (Treeview)
        rows = [self.attendance_tree.item(item)["values"] for item in self.attendance_tree.get_children()]
        headers = ["Roll Number", "Name", "Department", "Class", "Date", "Time", "Status"]

        try:
            with open(filename, "w", newline="", encoding="utf-8") as f:
                writer = csv.writer(f)
                writer.writerow(headers)
                writer.writerows(rows)
            messagebox.showinfo("Success", f"CSV file saved to:\n{filename}")
        except Exception as e:
            messagebox.showerror("Error", f"Could not save file: {e}")

    def export_attendance_excel(self):
        """Saves what you see in the table to a professional .xlsx Excel file."""
        filename = filedialog.asksaveasfilename(
            defaultextension=".xlsx",
            filetypes=[("Excel files", "*.xlsx")],
            initialfile=f"Attendance_Report_{datetime.now().strftime('%Y%m%d')}"
        )
        if not filename: return

        try:
          
            wb = Workbook()
            ws = wb.active
            ws.title = "Attendance"

            # 1. Add Headers
            ws.append(["Roll Number", "Name", "Department", "Class", "Date", "Time", "Status"])

            # 2. Add Data Rows
            for item in self.attendance_tree.get_children():
                ws.append(self.attendance_tree.item(item)["values"])

            # 3. Fancy auto-resize columns
            for column in ws.columns:
                max_length = max(len(str(cell.value)) for cell in column)
                ws.column_dimensions[column[0].column_letter].width = max_length + 2

            wb.save(filename)
            messagebox.showinfo("Success", f"Excel report generated!\nLocation: {filename}")
        except ImportError:
            messagebox.showerror("Missing Library", "Please install openpyxl: pip install openpyxl")
        except Exception as e:
            messagebox.showerror("Error", f"Failed to export: {e}")

    # =========================================================================
    # TAB 3: CLASS-WIDE REPORTS
    # =========================================================================
    def build_reports_tab(self):
        """Creates the UI for viewing overall class performance."""
        self.reports_frame = tk.Frame(self.content_frame, bg=BG_COLOR)

        tk.Label(self.reports_frame, text="Class Attendance Summary (%)",
                 font=("Segoe UI", 14, "bold"), bg=BG_COLOR, fg=PRIMARY_COLOR).pack(pady=(0, 15))

        # Report Table
        cols = ("Roll #", "Full Name", "Department", "Days Present", "Total Days", "Percentage")
        self.report_tree = ttk.Treeview(self.reports_frame, columns=cols, show="headings", height=18)

        for col in cols:
            self.report_tree.heading(col, text=col)
            self.report_tree.column(col, width=130, anchor="center")

        vsb = ttk.Scrollbar(self.reports_frame, orient="vertical", command=self.report_tree.yview)
        self.report_tree.configure(yscrollcommand=vsb.set)

        self.report_tree.pack(side="left", fill="both", expand=True)
        vsb.pack(side="right", fill="y")

    def load_reports(self):
        """Loops through every student and calculates their attendance %."""
        for row in self.report_tree.get_children():
            self.report_tree.delete(row)

        students = db.get_all_students()
        for s in students:
            # Call DB to get stats for each student
            present, total, percentage = db.get_attendance_percentage(s["roll_number"])
            
            self.report_tree.insert("", "end", values=(
                s["roll_number"], s["full_name"], s["department"],
                present, total, f"{percentage}%"
            ))

    def refresh_data(self):
        """
        Special function called by MainApp whenever the user enters this page.
        It ensures the data is up-to-date.
        """
        if self.current_tab_key == "students":
            self.load_students_table()
        elif self.current_tab_key == "attendance":
            self.load_attendance_table()
        elif self.current_tab_key == "reports":
            self.load_reports()
