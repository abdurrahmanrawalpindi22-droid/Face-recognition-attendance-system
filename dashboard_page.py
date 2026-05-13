"""
=============================================================
DASHBOARD MODULE - Face Recognition Attendance System
=============================================================
This page gives the admin full control:
1. View all registered students in a table
2. View attendance records by date or all records
3. Search students by roll number
4. Export attendance to CSV or Excel
5. Delete student records
6. View attendance percentage report

Tables are created using tkinter Treeview widget (simple table).
=============================================================
"""

import tkinter as tk
from tkinter import ttk, messagebox, filedialog
import csv
import os
from datetime import datetime, timedelta

import database as db

# Import colors from constants module
from constants import PRIMARY_COLOR, SECONDARY_COLOR, BG_COLOR, CARD_BG, TEXT_COLOR, SUCCESS_COLOR, DANGER_COLOR, ACCENT_COLOR


class DashboardPage(tk.Frame):
    """
    Admin Dashboard with student management and attendance reports.
    """

    def __init__(self, parent, controller):
        super().__init__(parent, bg=BG_COLOR)
        self.controller = controller

        # ----- Header -----
        header = tk.Frame(self, bg=PRIMARY_COLOR, height=60)
        header.pack(fill="x")
        header.pack_propagate(False)

        tk.Label(header, text="Admin Dashboard",
                 font=("Segoe UI", 16, "bold"),
                 bg=PRIMARY_COLOR, fg="white").pack(side="left", padx=20, pady=10)

        back_btn = tk.Button(header, text="Back to Menu",
                             font=("Segoe UI", 10, "bold"),
                             bg="white", fg=PRIMARY_COLOR,
                             cursor="hand2", width=12,
                             command=lambda: controller.show_page("MainMenu"))
        back_btn.pack(side="right", padx=20, pady=12)

        # ----- Tabbed Interface using Buttons -----
        tab_bar = tk.Frame(self, bg=CARD_BG, height=40)
        tab_bar.pack(fill="x", padx=20, pady=(15, 0))
        tab_bar.pack_propagate(False)

        self.tabs = {}
        tab_names = [("Students", "students"), ("Attendance", "attendance"),
                     ("Search", "search"), ("Reports", "reports")]

        for i, (label, key) in enumerate(tab_names):
            btn = tk.Button(tab_bar, text=label, font=("Segoe UI", 11, "bold"),
                            bg=PRIMARY_COLOR, fg="white", cursor="hand2",
                            relief="flat", padx=20,
                            command=lambda k=key: self.switch_tab(k))
            btn.pack(side="left", padx=(20 if i == 0 else 5, 0), pady=5)
            self.tabs[key] = btn

        # ----- Content Frame (holds tab contents) -----
        self.content_frame = tk.Frame(self, bg=BG_COLOR)
        self.content_frame.pack(fill="both", expand=True, padx=20, pady=15)

        # Build all tab contents
        self.build_students_tab()
        self.build_attendance_tab()
        self.build_search_tab()
        self.build_reports_tab()

        self.current_tab_key = None
        self.switch_tab("students")  # Show students tab by default

    # =========================================================
    # TAB SWITCHING
    # =========================================================

    def switch_tab(self, key):
        """
        Hides all tab frames and shows the selected one.
        Updates button colors to show which tab is active.
        """
        # Hide all frames
        for frame in [self.students_frame, self.attendance_frame,
                      self.search_frame, self.reports_frame]:
            frame.pack_forget()

        # Show selected frame
        if key == "students":
            self.students_frame.pack(fill="both", expand=True)
            self.load_students_table()
        elif key == "attendance":
            self.attendance_frame.pack(fill="both", expand=True)
            self.load_attendance_table()
        elif key == "search":
            self.search_frame.pack(fill="both", expand=True)
        elif key == "reports":
            self.reports_frame.pack(fill="both", expand=True)
            self.load_reports()

        # Update button colors
        for k, btn in self.tabs.items():
            if k == key:
                btn.config(bg=SECONDARY_COLOR)
            else:
                btn.config(bg=PRIMARY_COLOR)

        self.current_tab_key = key

    # =========================================================
    # STUDENTS TAB
    # =========================================================

    def build_students_tab(self):
        self.students_frame = tk.Frame(self.content_frame, bg=BG_COLOR)

        # Toolbar
        toolbar = tk.Frame(self.students_frame, bg=BG_COLOR)
        toolbar.pack(fill="x", pady=(0, 10))

        tk.Button(toolbar, text="Refresh", font=("Segoe UI", 10),
                  bg=ACCENT_COLOR, fg="white", cursor="hand2",
                  command=self.load_students_table).pack(side="left", padx=(0, 10))

        tk.Button(toolbar, text="Delete Selected", font=("Segoe UI", 10),
                  bg=DANGER_COLOR, fg="white", cursor="hand2",
                  command=self.delete_selected_student).pack(side="left")

        # Treeview (Table) for students
        cols = ("Roll", "Name", "Department", "Class", "Created")
        self.student_tree = ttk.Treeview(self.students_frame, columns=cols,
                                          show="headings", height=18)

        for col in cols:
            self.student_tree.heading(col, text=col)
            self.student_tree.column(col, width=180, anchor="center")

        # Scrollbar
        vsb = ttk.Scrollbar(self.students_frame, orient="vertical",
                            command=self.student_tree.yview)
        self.student_tree.configure(yscrollcommand=vsb.set)

        self.student_tree.pack(side="left", fill="both", expand=True)
        vsb.pack(side="right", fill="y")

    def load_students_table(self):
        """
        Fetches all students from DB and fills the table.
        """
        # Clear existing rows
        for row in self.student_tree.get_children():
            self.student_tree.delete(row)

        students = db.get_all_students()
        for s in students:
            self.student_tree.insert("", "end", values=(
                s["roll_number"], s["full_name"],
                s["department"], s["class_name"], s["created_at"]
            ))

    def delete_selected_student(self):
        """
        Deletes the selected student from the table and database.
        """
        selected = self.student_tree.selection()
        if not selected:
            messagebox.showwarning("No Selection", "Please select a student to delete.")
            return

        item = self.student_tree.item(selected[0])
        roll = item["values"][0]
        name = item["values"][1]

        if messagebox.askyesno("Confirm Delete",
                               f"Are you sure you want to delete\n{name} ({roll})?"):
            db.delete_student(roll)
            self.load_students_table()
            messagebox.showinfo("Deleted", "Student deleted successfully.")

    # =========================================================
    # ATTENDANCE TAB
    # =========================================================

    def build_attendance_tab(self):
        self.attendance_frame = tk.Frame(self.content_frame, bg=BG_COLOR)

        # Toolbar with date picker and export
        toolbar = tk.Frame(self.attendance_frame, bg=BG_COLOR)
        toolbar.pack(fill="x", pady=(0, 10))

        tk.Label(toolbar, text="Date (YYYY-MM-DD):", font=("Segoe UI", 11),
                 bg=BG_COLOR, fg=TEXT_COLOR).pack(side="left")

        self.date_entry = tk.Entry(toolbar, font=("Segoe UI", 11),
                                   width=14, relief="solid", bd=1)
        self.date_entry.pack(side="left", padx=(5, 10))
        self.date_entry.insert(0, datetime.now().strftime("%Y-%m-%d"))

        tk.Button(toolbar, text="Load by Date", font=("Segoe UI", 10),
                  bg=PRIMARY_COLOR, fg="white", cursor="hand2",
                  command=self.load_attendance_by_date).pack(side="left", padx=(0, 10))

        tk.Button(toolbar, text="Load All", font=("Segoe UI", 10),
                  bg=SECONDARY_COLOR, fg="white", cursor="hand2",
                  command=self.load_attendance_table).pack(side="left", padx=(0, 10))

        tk.Button(toolbar, text="Export CSV", font=("Segoe UI", 10),
                  bg=SUCCESS_COLOR, fg="white", cursor="hand2",
                  command=self.export_attendance_csv).pack(side="left")

        tk.Button(toolbar, text="Export Excel", font=("Segoe UI", 10),
                  bg=ACCENT_COLOR, fg="white", cursor="hand2",
                  command=self.export_attendance_excel).pack(side="left", padx=(10, 0))

        # Treeview for attendance
        cols = ("Roll", "Name", "Department", "Class", "Date", "Time", "Status")
        self.attendance_tree = ttk.Treeview(self.attendance_frame, columns=cols,
                                            show="headings", height=18)

        for col in cols:
            self.attendance_tree.heading(col, text=col)
            self.attendance_tree.column(col, width=140, anchor="center")

        vsb = ttk.Scrollbar(self.attendance_frame, orient="vertical",
                            command=self.attendance_tree.yview)
        self.attendance_tree.configure(yscrollcommand=vsb.set)

        self.attendance_tree.pack(side="left", fill="both", expand=True)
        vsb.pack(side="right", fill="y")

    def load_attendance_table(self):
        """
        Loads ALL attendance records into the table.
        """
        for row in self.attendance_tree.get_children():
            self.attendance_tree.delete(row)

        records = db.get_all_attendance()
        for r in records:
            self.attendance_tree.insert("", "end", values=(
                r["roll_number"], r["full_name"], r.get("department", ""),
                r.get("class_name", ""), r["date"], r["time"], r["status"]
            ))

    def load_attendance_by_date(self):
        """
        Loads attendance records for the selected date.
        """
        date_str = self.date_entry.get().strip()
        for row in self.attendance_tree.get_children():
            self.attendance_tree.delete(row)

        records = db.get_attendance_by_date(date_str)
        for r in records:
            self.attendance_tree.insert("", "end", values=(
                r["roll_number"], r["full_name"], r.get("department", ""),
                r.get("class_name", ""), r["date"], r["time"], r["status"]
            ))

        if len(records) == 0:
            messagebox.showinfo("No Data", f"No attendance records found for {date_str}.")

    def export_attendance_csv(self):
        """
        Exports currently displayed attendance records to a CSV file.
        """
        filename = filedialog.asksaveasfilename(
            defaultextension=".csv",
            filetypes=[("CSV files", "*.csv")],
            initialfile=f"attendance_{datetime.now().strftime('%Y%m%d')}"
        )
        if not filename:
            return

        # Get all visible rows from tree
        rows = []
        for item in self.attendance_tree.get_children():
            rows.append(self.attendance_tree.item(item)["values"])

        headers = ["Roll Number", "Name", "Department", "Class", "Date", "Time", "Status"]
        try:
            with open(filename, "w", newline="", encoding="utf-8") as f:
                writer = csv.writer(f)
                writer.writerow(headers)
                writer.writerows(rows)
            messagebox.showinfo("Export Success", f"Data exported to {filename}")
        except Exception as e:
            messagebox.showerror("Export Error", f"Failed to export: {str(e)}")

    def export_attendance_excel(self):
        """
        Exports attendance to Excel format using openpyxl.
        """
        filename = filedialog.asksaveasfilename(
            defaultextension=".xlsx",
            filetypes=[("Excel files", "*.xlsx")],
            initialfile=f"attendance_{datetime.now().strftime('%Y%m%d')}"
        )
        if not filename:
            return

        try:
            from openpyxl import Workbook

            wb = Workbook()
            ws = wb.active
            ws.title = "Attendance"

            # Headers
            headers = ["Roll Number", "Name", "Department", "Class", "Date", "Time", "Status"]
            ws.append(headers)

            # Data rows
            for item in self.attendance_tree.get_children():
                ws.append(self.attendance_tree.item(item)["values"])

            # Auto-adjust column widths
            for column in ws.columns:
                max_length = 0
                column_letter = column[0].column_letter
                for cell in column:
                    try:
                        if len(str(cell.value)) > max_length:
                            max_length = len(str(cell.value))
                    except:
                        pass
                adjusted_width = min(max_length + 2, 30)
                ws.column_dimensions[column_letter].width = adjusted_width

            wb.save(filename)
            messagebox.showinfo("Export Success", f"Data exported to {filename}")
        except ImportError:
            messagebox.showerror("Error", "openpyxl is not installed. Please run: pip install openpyxl")
        except Exception as e:
            messagebox.showerror("Export Error", f"Failed to export: {str(e)}")

    # =========================================================
    # SEARCH TAB
    # =========================================================

    def build_search_tab(self):
        self.search_frame = tk.Frame(self.content_frame, bg=BG_COLOR)

        # Search input area
        input_frame = tk.Frame(self.search_frame, bg=CARD_BG, padx=20, pady=20,
                               highlightbackground=PRIMARY_COLOR, highlightthickness=1)
        input_frame.pack(fill="x", pady=(0, 15))

        tk.Label(input_frame, text="Search Student by Roll Number",
                 font=("Segoe UI", 14, "bold"),
                 bg=CARD_BG, fg=PRIMARY_COLOR).pack(anchor="w", pady=(0, 15))

        search_box = tk.Frame(input_frame, bg=CARD_BG)
        search_box.pack(fill="x")

        tk.Label(search_box, text="Roll Number:", font=("Segoe UI", 11),
                 bg=CARD_BG, fg=TEXT_COLOR).pack(side="left")

        self.search_entry = tk.Entry(search_box, font=("Segoe UI", 12),
                                      width=20, relief="solid", bd=1)
        self.search_entry.pack(side="left", padx=(10, 10), ipady=5)

        tk.Button(search_box, text="Search", font=("Segoe UI", 11, "bold"),
                  bg=PRIMARY_COLOR, fg="white", cursor="hand2",
                  command=self.search_student).pack(side="left")

        # Result display
        self.result_frame = tk.Frame(self.search_frame, bg=BG_COLOR)
        self.result_frame.pack(fill="both", expand=True)

        self.search_result_label = tk.Label(self.result_frame, text="",
                                             font=("Segoe UI", 12),
                                             bg=BG_COLOR, fg=TEXT_COLOR)
        self.search_result_label.pack(pady=20)

    def search_student(self):
        """
        Searches for a student by roll number and displays their info.
        """
        roll = self.search_entry.get().strip()
        if not roll:
            messagebox.showwarning("Empty Input", "Please enter a roll number.")
            return

        student = db.get_student_by_roll(roll)
        if student:
            # Get attendance percentage
            present, total, percentage = db.get_attendance_percentage(roll)

            result_text = (
                f"Student Found!\n\n"
                f"Roll Number: {student['roll_number']}\n"
                f"Name: {student['full_name']}\n"
                f"Department: {student['department']}\n"
                f"Class: {student['class_name']}\n"
                f"Registered: {student['created_at']}\n\n"
                f"--- Attendance Report ---\n"
                f"Days Present: {present}\n"
                f"Total Working Days: {total}\n"
                f"Attendance Percentage: {percentage}%"
            )
            self.search_result_label.config(text=result_text, fg=SUCCESS_COLOR)
        else:
            self.search_result_label.config(text=f"No student found with roll number: {roll}",
                                             fg=DANGER_COLOR)

    # =========================================================
    # REPORTS TAB
    # =========================================================

    def build_reports_tab(self):
        self.reports_frame = tk.Frame(self.content_frame, bg=BG_COLOR)

        tk.Label(self.reports_frame, text="Overall Attendance Report",
                 font=("Segoe UI", 14, "bold"),
                 bg=BG_COLOR, fg=PRIMARY_COLOR).pack(pady=(0, 15))

        # Report treeview
        cols = ("Roll", "Name", "Department", "Present Days", "Total Days", "Percentage")
        self.report_tree = ttk.Treeview(self.reports_frame, columns=cols,
                                        show="headings", height=18)

        for col in cols:
            self.report_tree.heading(col, text=col)
            self.report_tree.column(col, width=150, anchor="center")

        vsb = ttk.Scrollbar(self.reports_frame, orient="vertical",
                            command=self.report_tree.yview)
        self.report_tree.configure(yscrollcommand=vsb.set)

        self.report_tree.pack(side="left", fill="both", expand=True)
        vsb.pack(side="right", fill="y")

        tk.Button(self.reports_frame, text="Refresh Report", font=("Segoe UI", 10),
                  bg=ACCENT_COLOR, fg="white", cursor="hand2",
                  command=self.load_reports).pack(pady=(10, 0))

    def load_reports(self):
        """
        Loads attendance percentage report for all students.
        """
        # Clear existing rows
        for row in self.report_tree.get_children():
            self.report_tree.delete(row)

        students = db.get_all_students()
        for s in students:
            present, total, percentage = db.get_attendance_percentage(s["roll_number"])
            self.report_tree.insert("", "end", values=(
                s["roll_number"], s["full_name"], s["department"],
                present, total, f"{percentage}%"
            ))

    def refresh_data(self):
        """
        Called when this page is opened to refresh data.
        """
        if self.current_tab_key == "students":
            self.load_students_table()
        elif self.current_tab_key == "attendance":
            self.load_attendance_table()
        elif self.current_tab_key == "reports":
            self.load_reports()
