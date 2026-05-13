"""
=============================================================
DATABASE MODULE - Face Recognition Attendance System
=============================================================
This file handles everything related to the database.
We use SQLite because it is lightweight and does not need
a separate server like MySQL. The database file is stored
locally as 'attendance_system.db'.

Tables we create:
1. admins     - To store login credentials for admin
2. students   - To store student details
3. attendance - To store daily attendance records
=============================================================
"""

import sqlite3      # Built-in Python library for SQLite database
import os           # For file path handling
from datetime import datetime  # For getting current date and time

# Get the folder where this script is located
# This makes sure the .db file is always in the project folder
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
# Full path to our database file
DB_PATH = os.path.join(BASE_DIR, "attendance_system.db")


def get_connection():
    """
    This function creates and returns a connection to the SQLite database.
    Every time we want to read or write data, we call this function first.
    """
    conn = sqlite3.connect(DB_PATH)
    # This makes sure SQLite returns rows that we can access like dictionaries
    conn.row_factory = sqlite3.Row
    return conn


def init_database():
    """
    This function creates all the tables if they do not already exist.
    Call this once when the application starts.
    """
    conn = get_connection()
    cursor = conn.cursor()

    # =========================================================
    # TABLE 1: admins
    # Stores username and password for admin login
    # =========================================================
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS admins (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE NOT NULL,
            password TEXT NOT NULL
        )
    """)

    # =========================================================
    # TABLE 2: students
    # Stores student information and the folder path where
    # their face images are saved
    # =========================================================
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS students (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            roll_number TEXT UNIQUE NOT NULL,
            full_name TEXT NOT NULL,
            department TEXT NOT NULL,
            class_name TEXT NOT NULL,
            image_folder TEXT NOT NULL,
            created_at TEXT NOT NULL
        )
    """)

    # =========================================================
    # TABLE 3: attendance
    # Stores who was present on which date and time
    # We also store the date separately so we can prevent
    # duplicate attendance on the same day
    # =========================================================
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS attendance (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            student_id INTEGER NOT NULL,
            roll_number TEXT NOT NULL,
            full_name TEXT NOT NULL,
            date TEXT NOT NULL,
            time TEXT NOT NULL,
            status TEXT NOT NULL DEFAULT 'Present',
            FOREIGN KEY (student_id) REFERENCES students(id)
        )
    """)

    # =========================================================
    # Insert default admin if not exists
    # Default login: admin / admin123
    # =========================================================
    cursor.execute("SELECT * FROM admins WHERE username = 'admin'")
    if cursor.fetchone() is None:
        cursor.execute(
            "INSERT INTO admins (username, password) VALUES (?, ?)",
            ("admin", "admin123")
        )

    conn.commit()   # Save changes to disk
    conn.close()    # Close the connection
    print("[INFO] Database initialized successfully.")


# =============================================================
# HELPER FUNCTIONS FOR STUDENTS TABLE
# =============================================================

def add_student(roll_number, full_name, department, class_name, image_folder):
    """
    Adds a new student to the database.
    Returns True if successful, False if roll number already exists.
    """
    conn = get_connection()
    cursor = conn.cursor()
    try:
        cursor.execute("""
            INSERT INTO students (roll_number, full_name, department, class_name, image_folder, created_at)
            VALUES (?, ?, ?, ?, ?, ?)
        """, (roll_number, full_name, department, class_name, image_folder, datetime.now().strftime("%Y-%m-%d %H:%M:%S")))
        conn.commit()
        return True
    except sqlite3.IntegrityError:
        # This happens when roll_number is duplicate (UNIQUE constraint)
        return False
    finally:
        conn.close()


def get_all_students():
    """
    Returns a list of all students as dictionaries.
    """
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM students ORDER BY roll_number")
    rows = cursor.fetchall()
    conn.close()
    # Convert each sqlite3.Row to a normal dictionary
    return [dict(row) for row in rows]


def get_student_by_roll(roll_number):
    """
    Returns one student by roll number, or None if not found.
    """
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM students WHERE roll_number = ?", (roll_number,))
    row = cursor.fetchone()
    conn.close()
    return dict(row) if row else None


def delete_student(roll_number):
    """
    Deletes a student and all their attendance records.
    Returns True if a row was deleted.
    """
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("DELETE FROM attendance WHERE roll_number = ?", (roll_number,))
    cursor.execute("DELETE FROM students WHERE roll_number = ?", (roll_number,))
    conn.commit()
    deleted = cursor.rowcount > 0
    conn.close()
    return deleted


def update_student(old_roll, new_roll, full_name, department, class_name):
    """
    Updates student details. Also updates roll_number in attendance table.
    """
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("""
        UPDATE students SET roll_number=?, full_name=?, department=?, class_name=?
        WHERE roll_number=?
    """, (new_roll, full_name, department, class_name, old_roll))
    cursor.execute("UPDATE attendance SET roll_number=? WHERE roll_number=?", (new_roll, old_roll))
    conn.commit()
    conn.close()


# =============================================================
# HELPER FUNCTIONS FOR ATTENDANCE TABLE
# =============================================================

def mark_attendance(student_id, roll_number, full_name):
    """
    Marks attendance for today. If already marked, returns False.
    If successful, returns True.
    """
    today = datetime.now().strftime("%Y-%m-%d")
    now_time = datetime.now().strftime("%H:%M:%S")

    conn = get_connection()
    cursor = conn.cursor()

    # Check if attendance already marked today for this student
    cursor.execute("""
        SELECT * FROM attendance WHERE student_id = ? AND date = ?
    """, (student_id, today))

    if cursor.fetchone() is not None:
        conn.close()
        return False  # Already marked today

    # Insert new attendance record
    cursor.execute("""
        INSERT INTO attendance (student_id, roll_number, full_name, date, time, status)
        VALUES (?, ?, ?, ?, ?, ?)
    """, (student_id, roll_number, full_name, today, now_time, "Present"))

    conn.commit()
    conn.close()
    return True


def get_attendance_by_date(date_str):
    """
    Returns all attendance records for a specific date.
    """
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("""
        SELECT a.*, s.department, s.class_name
        FROM attendance a
        JOIN students s ON a.student_id = s.id
        WHERE a.date = ?
        ORDER BY a.time
    """, (date_str,))
    rows = cursor.fetchall()
    conn.close()
    return [dict(row) for row in rows]


def get_all_attendance():
    """
    Returns all attendance records ordered by date descending.
    """
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("""
        SELECT a.*, s.department, s.class_name
        FROM attendance a
        JOIN students s ON a.student_id = s.id
        ORDER BY a.date DESC, a.time DESC
    """)
    rows = cursor.fetchall()
    conn.close()
    return [dict(row) for row in rows]


def get_attendance_percentage(roll_number):
    """
    Calculates attendance percentage for a student.
    We count distinct dates the student was present, divided by
    total working days (total distinct dates in attendance table).
    """
    conn = get_connection()
    cursor = conn.cursor()

    # Total distinct working days recorded
    cursor.execute("SELECT COUNT(DISTINCT date) FROM attendance")
    total_days = cursor.fetchone()[0]

    if total_days == 0:
        conn.close()
        return 0, 0, 0

    # Days this student was present
    cursor.execute("""
        SELECT COUNT(*) FROM attendance WHERE roll_number = ?
    """, (roll_number,))
    present_days = cursor.fetchone()[0]

    percentage = round((present_days / total_days) * 100, 2)
    conn.close()
    return present_days, total_days, percentage


# =============================================================
# HELPER FUNCTIONS FOR ADMIN TABLE
# =============================================================

def verify_admin(username, password):
    """
    Checks if username and password match an admin in the database.
    Returns True if valid, False otherwise.
    """
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM admins WHERE username = ? AND password = ?", (username, password))
    row = cursor.fetchone()
    conn.close()
    return row is not None


# =============================================================
# ENTRY POINT: Initialize DB when this file runs directly
# =============================================================
if __name__ == "__main__":
    init_database()
