import os
import sqlite3
import secrets
from datetime import datetime

# Database file lives in the same folder as this script
DB_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "attendance.db")


def connect_db():
    conn = sqlite3.connect(DB_PATH)
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def create_tables():
    conn = connect_db()
    cursor = conn.cursor()

    cursor.execute("""
    CREATE TABLE IF NOT EXISTS users (
        id              INTEGER PRIMARY KEY AUTOINCREMENT,
        name            TEXT    NOT NULL,
        email           TEXT    UNIQUE NOT NULL,
        password        TEXT    NOT NULL,
        role            TEXT    NOT NULL CHECK(role IN ('teacher', 'student')),
        student_number  TEXT    UNIQUE
    )
    """)

    cursor.execute("""
    CREATE TABLE IF NOT EXISTS courses (
        id          INTEGER PRIMARY KEY AUTOINCREMENT,
        course_name TEXT    NOT NULL,
        course_code TEXT    NOT NULL,
        teacher_id  INTEGER NOT NULL,
        qr_token    TEXT    NOT NULL,
        FOREIGN KEY (teacher_id) REFERENCES users(id) ON DELETE CASCADE
    )
    """)

    cursor.execute("""
    CREATE TABLE IF NOT EXISTS course_students (
        id          INTEGER PRIMARY KEY AUTOINCREMENT,
        course_id   INTEGER NOT NULL,
        student_id  INTEGER NOT NULL,
        FOREIGN KEY (course_id)  REFERENCES courses(id) ON DELETE CASCADE,
        FOREIGN KEY (student_id) REFERENCES users(id)   ON DELETE CASCADE,
        UNIQUE(course_id, student_id)
    )
    """)

    cursor.execute("""
    CREATE TABLE IF NOT EXISTS attendance_sessions (
        id          INTEGER PRIMARY KEY AUTOINCREMENT,
        course_id   INTEGER NOT NULL,
        started_at  TEXT    NOT NULL,
        ended_at    TEXT,
        is_active   INTEGER NOT NULL DEFAULT 1,
        FOREIGN KEY (course_id) REFERENCES courses(id) ON DELETE CASCADE
    )
    """)

    cursor.execute("""
    CREATE TABLE IF NOT EXISTS attendance_records (
        id          INTEGER PRIMARY KEY AUTOINCREMENT,
        session_id  INTEGER NOT NULL,
        course_id   INTEGER NOT NULL,
        student_id  INTEGER NOT NULL,
        scanned_at  TEXT    NOT NULL,
        status      TEXT    NOT NULL DEFAULT 'present',
        FOREIGN KEY (session_id) REFERENCES attendance_sessions(id) ON DELETE CASCADE,
        FOREIGN KEY (course_id)  REFERENCES courses(id)             ON DELETE CASCADE,
        FOREIGN KEY (student_id) REFERENCES users(id)               ON DELETE CASCADE,
        UNIQUE(session_id, student_id)
    )
    """)

    conn.commit()
    conn.close()


# ─── Teachers ────────────────────────────────────────────────────────────────

def add_teacher(name, email, password):
    conn = connect_db()
    cursor = conn.cursor()
    try:
        cursor.execute(
            "INSERT INTO users (name, email, password, role, student_number) VALUES (?, ?, ?, 'teacher', NULL)",
            (name, email, password)
        )
        conn.commit()
        return True, "Teacher added successfully."
    except sqlite3.IntegrityError as e:
        return False, f"Error: {e}"
    finally:
        conn.close()


def list_teachers():
    conn = connect_db()
    cursor = conn.cursor()
    cursor.execute("SELECT id, name, email FROM users WHERE role = 'teacher' ORDER BY id")
    rows = cursor.fetchall()
    conn.close()
    return rows


# ─── Students ────────────────────────────────────────────────────────────────

def add_student(name, email, password, student_number):
    conn = connect_db()
    cursor = conn.cursor()
    try:
        cursor.execute(
            "INSERT INTO users (name, email, password, role, student_number) VALUES (?, ?, ?, 'student', ?)",
            (name, email, password, student_number)
        )
        conn.commit()
        return True, "Student added successfully."
    except sqlite3.IntegrityError as e:
        return False, f"Error: {e}"
    finally:
        conn.close()


def list_students():
    conn = connect_db()
    cursor = conn.cursor()
    cursor.execute("SELECT id, name, email, student_number FROM users WHERE role = 'student' ORDER BY id")
    rows = cursor.fetchall()
    conn.close()
    return rows


def get_student_by_number(student_number):
    conn = connect_db()
    cursor = conn.cursor()
    cursor.execute(
        "SELECT id, name, email, student_number FROM users WHERE role = 'student' AND student_number = ?",
        (student_number,)
    )
    row = cursor.fetchone()
    conn.close()
    return row


# ─── Courses ─────────────────────────────────────────────────────────────────

def add_course(course_name, course_code, teacher_id):
    qr_token = secrets.token_hex(8)
    conn = connect_db()
    cursor = conn.cursor()
    try:
        cursor.execute(
            "INSERT INTO courses (course_name, course_code, teacher_id, qr_token) VALUES (?, ?, ?, ?)",
            (course_name, course_code, teacher_id, qr_token)
        )
        conn.commit()
        return True, "Course added successfully."
    except sqlite3.IntegrityError as e:
        return False, f"Error: {e}"
    finally:
        conn.close()


def list_courses():
    conn = connect_db()
    cursor = conn.cursor()
    cursor.execute("""
        SELECT c.id, c.course_name, c.course_code, u.name
        FROM courses c
        JOIN users u ON c.teacher_id = u.id
        ORDER BY c.id
    """)
    rows = cursor.fetchall()
    conn.close()
    return rows


def get_course_by_id(course_id):
    conn = connect_db()
    cursor = conn.cursor()
    cursor.execute(
        "SELECT id, course_name, course_code, teacher_id, qr_token FROM courses WHERE id = ?",
        (course_id,)
    )
    row = cursor.fetchone()
    conn.close()
    return row


# ─── Enrollment ──────────────────────────────────────────────────────────────

def enroll_student_to_course(course_id, student_id):
    conn = connect_db()
    cursor = conn.cursor()
    try:
        cursor.execute(
            "INSERT INTO course_students (course_id, student_id) VALUES (?, ?)",
            (course_id, student_id)
        )
        conn.commit()
        return True, "Student enrolled successfully."
    except sqlite3.IntegrityError as e:
        return False, f"Error: {e}"
    finally:
        conn.close()


def list_course_students():
    conn = connect_db()
    cursor = conn.cursor()
    cursor.execute("""
        SELECT cs.id, c.course_name, u.name, u.student_number
        FROM course_students cs
        JOIN courses c ON cs.course_id = c.id
        JOIN users u   ON cs.student_id = u.id
        ORDER BY c.course_name, u.name
    """)
    rows = cursor.fetchall()
    conn.close()
    return rows


def is_student_enrolled(course_id, student_id):
    conn = connect_db()
    cursor = conn.cursor()
    cursor.execute(
        "SELECT id FROM course_students WHERE course_id = ? AND student_id = ?",
        (course_id, student_id)
    )
    result = cursor.fetchone()
    conn.close()
    return result is not None


# ─── Attendance Sessions ─────────────────────────────────────────────────────

def start_attendance_session(course_id):
    conn = connect_db()
    cursor = conn.cursor()

    cursor.execute(
        "SELECT id FROM attendance_sessions WHERE course_id = ? AND is_active = 1",
        (course_id,)
    )
    if cursor.fetchone():
        conn.close()
        return False, "This course already has an active attendance session."

    started_at = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    cursor.execute(
        "INSERT INTO attendance_sessions (course_id, started_at, is_active) VALUES (?, ?, 1)",
        (course_id, started_at)
    )
    conn.commit()
    conn.close()
    return True, "Attendance session started successfully."


def list_attendance_sessions():
    conn = connect_db()
    cursor = conn.cursor()
    cursor.execute("""
        SELECT s.id, c.course_name, s.started_at, s.ended_at, s.is_active
        FROM attendance_sessions s
        JOIN courses c ON s.course_id = c.id
        ORDER BY s.id DESC
    """)
    rows = cursor.fetchall()
    conn.close()
    return rows


def end_attendance_session(session_id):
    conn = connect_db()
    cursor = conn.cursor()

    cursor.execute("SELECT id, is_active FROM attendance_sessions WHERE id = ?", (session_id,))
    session = cursor.fetchone()

    if not session:
        conn.close()
        return False, "Session not found."

    if session[1] == 0:
        conn.close()
        return False, "This session is already closed."

    ended_at = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    cursor.execute(
        "UPDATE attendance_sessions SET is_active = 0, ended_at = ? WHERE id = ?",
        (ended_at, session_id)
    )
    conn.commit()
    conn.close()
    return True, "Attendance session ended successfully."


def get_active_session_by_course(course_id):
    conn = connect_db()
    cursor = conn.cursor()
    cursor.execute(
        "SELECT id, course_id, started_at FROM attendance_sessions WHERE course_id = ? AND is_active = 1",
        (course_id,)
    )
    row = cursor.fetchone()
    conn.close()
    return row


# ─── Attendance Records ───────────────────────────────────────────────────────

def add_attendance_record(session_id, course_id, student_id):
    scanned_at = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    conn = connect_db()
    cursor = conn.cursor()
    try:
        cursor.execute(
            "INSERT INTO attendance_records (session_id, course_id, student_id, scanned_at, status) VALUES (?, ?, ?, ?, 'present')",
            (session_id, course_id, student_id, scanned_at)
        )
        conn.commit()
        return True, "Attendance recorded successfully."
    except sqlite3.IntegrityError:
        return False, "Student has already signed attendance for this session."
    finally:
        conn.close()


def list_attendance_records():
    conn = connect_db()
    cursor = conn.cursor()
    cursor.execute("""
        SELECT ar.id, c.course_name, u.name, u.student_number, ar.scanned_at, ar.status
        FROM attendance_records ar
        JOIN courses c ON ar.course_id = c.id
        JOIN users u   ON ar.student_id = u.id
        ORDER BY ar.id DESC
    """)
    rows = cursor.fetchall()
    conn.close()
    return rows


# ─── Student Attendance View ─────────────────────────────────────────────────

def get_student_attendance(student_number):
    """Returns all attendance records for one student."""
    student = get_student_by_number(student_number)
    if not student:
        return None

    conn = connect_db()
    cursor = conn.cursor()
    cursor.execute("""
        SELECT ar.id, c.course_name, c.course_code, ar.scanned_at, ar.status
        FROM attendance_records ar
        JOIN courses c ON ar.course_id = c.id
        WHERE ar.student_id = ?
        ORDER BY ar.scanned_at DESC
    """, (student[0],))
    rows = cursor.fetchall()
    conn.close()

    return {
        "student": {"id": student[0], "name": student[1], "student_number": student[3]},
        "records": [
            {"id": r[0], "course_name": r[1], "course_code": r[2], "scanned_at": r[3], "status": r[4]}
            for r in rows
        ],
    }


# ─── Core QR Attendance Logic ─────────────────────────────────────────────────

def process_qr_attendance(student_number, qr_data):
    """
    Full validation pipeline:
      1. Student exists
      2. QR data is valid format
      3. Course exists
      4. Token matches
      5. Student is enrolled
      6. Active session exists
      7. Record attendance (rejects duplicate)
    """
    student = get_student_by_number(student_number)
    if not student:
        return False, "Student not found."

    # Parse "course_id=1;token=abcdef123456"
    try:
        parts = dict(part.split("=") for part in qr_data.strip().split(";"))
        course_id = int(parts["course_id"])
        token = parts["token"]
    except Exception:
        return False, "Invalid QR data format."

    course = get_course_by_id(course_id)
    if not course:
        return False, "Course not found."

    if token != course[4]:
        return False, "Invalid QR token."

    student_id = student[0]

    if not is_student_enrolled(course_id, student_id):
        return False, "Student is not enrolled in this course."

    active_session = get_active_session_by_course(course_id)
    if not active_session:
        return False, "No active attendance session for this course."

    return add_attendance_record(active_session[0], course_id, student_id)
