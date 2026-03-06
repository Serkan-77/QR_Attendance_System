"""
QR Attendance System — Terminal Menu
Run with:  python app.py
"""

from database import (
    create_tables,
    add_teacher, list_teachers,
    add_student, list_students,
    add_course, list_courses, get_course_by_id,
    enroll_student_to_course, list_course_students,
    start_attendance_session, list_attendance_sessions, end_attendance_session,
    list_attendance_records,
)
from qr_utils import generate_course_qr

# scanner.py requires opencv + pyzbar. Import only when actually needed.
try:
    from scanner import scan_qr_and_mark_attendance
    SCANNER_AVAILABLE = True
except ImportError:
    SCANNER_AVAILABLE = False


# ─── Display Helpers ──────────────────────────────────────────────────────────

def show_teachers():
    rows = list_teachers()
    if not rows:
        print("\nNo teachers found.\n")
        return
    print("\n--- Teachers ---")
    for r in rows:
        print(f"  ID: {r[0]}  |  Name: {r[1]}  |  Email: {r[2]}")
    print()


def show_students():
    rows = list_students()
    if not rows:
        print("\nNo students found.\n")
        return
    print("\n--- Students ---")
    for r in rows:
        print(f"  ID: {r[0]}  |  Name: {r[1]}  |  Email: {r[2]}  |  Student No: {r[3]}")
    print()


def show_courses():
    rows = list_courses()
    if not rows:
        print("\nNo courses found.\n")
        return
    print("\n--- Courses ---")
    for r in rows:
        print(f"  ID: {r[0]}  |  Course: {r[1]}  |  Code: {r[2]}  |  Teacher: {r[3]}")
    print()


def show_course_students():
    rows = list_course_students()
    if not rows:
        print("\nNo enrollments found.\n")
        return
    print("\n--- Course Enrollments ---")
    for r in rows:
        print(f"  ID: {r[0]}  |  Course: {r[1]}  |  Student: {r[2]}  |  Student No: {r[3]}")
    print()


def show_attendance_sessions():
    rows = list_attendance_sessions()
    if not rows:
        print("\nNo attendance sessions found.\n")
        return
    print("\n--- Attendance Sessions ---")
    for r in rows:
        status = "Active" if r[4] == 1 else "Closed"
        print(f"  Session ID: {r[0]}  |  Course: {r[1]}  |  Started: {r[2]}  |  Ended: {r[3]}  |  {status}")
    print()


def show_attendance_records():
    rows = list_attendance_records()
    if not rows:
        print("\nNo attendance records found.\n")
        return
    print("\n--- Attendance Records ---")
    for r in rows:
        print(f"  ID: {r[0]}  |  Course: {r[1]}  |  Student: {r[2]}  |  No: {r[3]}  |  Time: {r[4]}  |  {r[5]}")
    print()


# ─── Action Handlers ──────────────────────────────────────────────────────────

def handle_add_teacher():
    name     = input("  Teacher name:     ")
    email    = input("  Teacher email:    ")
    password = input("  Teacher password: ")
    ok, msg  = add_teacher(name, email, password)
    print(f"  {msg}\n")


def handle_add_student():
    name           = input("  Student name:     ")
    email          = input("  Student email:    ")
    password       = input("  Student password: ")
    student_number = input("  Student number:   ")
    ok, msg = add_student(name, email, password, student_number)
    print(f"  {msg}\n")


def handle_add_course():
    show_teachers()
    teacher_id  = int(input("  Enter teacher ID:  "))
    course_name = input("  Course name:       ")
    course_code = input("  Course code:       ")
    ok, msg = add_course(course_name, course_code, teacher_id)
    print(f"  {msg}\n")


def handle_enroll_student():
    show_courses()
    course_id = int(input("  Enter course ID:  "))
    show_students()
    student_id = int(input("  Enter student ID: "))
    ok, msg = enroll_student_to_course(course_id, student_id)
    print(f"  {msg}\n")


def handle_start_session():
    show_courses()
    course_id = int(input("  Enter course ID to start session: "))
    ok, msg = start_attendance_session(course_id)
    print(f"  {msg}\n")


def handle_end_session():
    show_attendance_sessions()
    session_id = int(input("  Enter session ID to end: "))
    ok, msg = end_attendance_session(session_id)
    print(f"  {msg}\n")


def handle_generate_qr():
    show_courses()
    course_id = int(input("  Enter course ID to generate QR: "))
    course = get_course_by_id(course_id)
    if not course:
        print("  Course not found.\n")
        return
    file_path, qr_data = generate_course_qr(course[0], course[4])
    print(f"  QR saved to: {file_path}")
    print(f"  QR data:     {qr_data}\n")


def handle_scan_qr():
    if not SCANNER_AVAILABLE:
        print("  Webcam scanner is not available (opencv or pyzbar not installed).\n")
        return
    student_number = input("  Enter student number: ").strip()
    ok, msg = scan_qr_and_mark_attendance(student_number)
    print(f"  {msg}\n")


# ─── Main Menu ────────────────────────────────────────────────────────────────

MENU = """
=== QR Attendance System ===
 1.  Add Teacher
 2.  Add Student
 3.  List Teachers
 4.  List Students
 5.  Add Course
 6.  List Courses
 7.  Enroll Student to Course
 8.  List Course Students
 9.  Start Attendance Session
 10. List Attendance Sessions
 11. End Attendance Session
 12. Generate Course QR
 13. Scan QR (Webcam)
 14. List Attendance Records
 0.  Exit
"""

ACTIONS = {
    "1":  handle_add_teacher,
    "2":  handle_add_student,
    "3":  show_teachers,
    "4":  show_students,
    "5":  handle_add_course,
    "6":  show_courses,
    "7":  handle_enroll_student,
    "8":  show_course_students,
    "9":  handle_start_session,
    "10": show_attendance_sessions,
    "11": handle_end_session,
    "12": handle_generate_qr,
    "13": handle_scan_qr,
    "14": show_attendance_records,
}


def main():
    create_tables()

    while True:
        print(MENU)
        choice = input("Select an option: ").strip()

        if choice == "0":
            print("Exiting. Goodbye!")
            break

        action = ACTIONS.get(choice)
        if not action:
            print("  Invalid option. Please try again.\n")
            continue

        try:
            action()
        except ValueError:
            print("  Please enter a valid numeric value.\n")
        except Exception as e:
            print(f"  Unexpected error: {e}\n")


if __name__ == "__main__":
    main()
