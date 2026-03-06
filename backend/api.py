import os
import uvicorn
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from pydantic import BaseModel
from typing import Optional

from database import (
    create_tables,
    add_teacher, list_teachers,
    add_student, list_students,
    add_course, list_courses, get_course_by_id,
    enroll_student_to_course, list_course_students,
    start_attendance_session, list_attendance_sessions, end_attendance_session,
    list_attendance_records,
    process_qr_attendance,
    get_student_attendance,
)
from qr_utils import generate_course_qr

BASE_DIR = os.path.dirname(os.path.abspath(__file__))

app = FastAPI(title="QR Attendance API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.on_event("startup")
def on_startup():
    create_tables()


# ─── Request Models ───────────────────────────────────────────────────────────

class ScanRequest(BaseModel):
    student_number: str
    qr_data: str

class TeacherRequest(BaseModel):
    name: str
    email: str
    password: str

class StudentRequest(BaseModel):
    name: str
    email: str
    password: str
    student_number: str

class CourseRequest(BaseModel):
    course_name: str
    course_code: str
    teacher_id: int

class EnrollRequest(BaseModel):
    course_id: int
    student_id: int

class SessionStartRequest(BaseModel):
    course_id: int

class SessionEndRequest(BaseModel):
    session_id: int


# ─── Health ───────────────────────────────────────────────────────────────────

@app.get("/")
def root():
    return {"message": "QR Attendance API is running"}


# ─── Admin Panel HTML ─────────────────────────────────────────────────────────

@app.get("/admin")
def admin_panel():
    return FileResponse(os.path.join(BASE_DIR, "admin.html"))


# ─── Mobile: Scan QR ─────────────────────────────────────────────────────────

@app.post("/scan")
def scan_qr(payload: ScanRequest):
    success, message = process_qr_attendance(payload.student_number, payload.qr_data)
    return {"success": success, "message": message}


# ─── Mobile: Student Attendance ───────────────────────────────────────────────

@app.get("/student/{student_number}/attendance")
def student_attendance(student_number: str):
    result = get_student_attendance(student_number)
    if result is None:
        raise HTTPException(status_code=404, detail="Student not found.")
    return result


# ─── Admin: Teachers ─────────────────────────────────────────────────────────

@app.get("/admin/teachers")
def get_teachers():
    rows = list_teachers()
    return [{"id": r[0], "name": r[1], "email": r[2]} for r in rows]

@app.post("/admin/teachers")
def create_teacher(payload: TeacherRequest):
    ok, msg = add_teacher(payload.name, payload.email, payload.password)
    return {"success": ok, "message": msg}


# ─── Admin: Students ─────────────────────────────────────────────────────────

@app.get("/admin/students")
@app.get("/students")
def get_students():
    rows = list_students()
    return [{"id": r[0], "name": r[1], "email": r[2], "student_number": r[3]} for r in rows]

@app.post("/admin/students")
def create_student(payload: StudentRequest):
    ok, msg = add_student(payload.name, payload.email, payload.password, payload.student_number)
    return {"success": ok, "message": msg}


# ─── Admin: Courses ───────────────────────────────────────────────────────────

@app.get("/admin/courses")
@app.get("/courses")
def get_courses():
    rows = list_courses()
    return [{"id": r[0], "course_name": r[1], "course_code": r[2], "teacher": r[3]} for r in rows]

@app.post("/admin/courses")
def create_course(payload: CourseRequest):
    ok, msg = add_course(payload.course_name, payload.course_code, payload.teacher_id)
    return {"success": ok, "message": msg}


# ─── Admin: Enrollments ───────────────────────────────────────────────────────

@app.get("/admin/enrollments")
def get_enrollments():
    rows = list_course_students()
    return [{"id": r[0], "course": r[1], "student": r[2], "student_number": r[3]} for r in rows]

@app.post("/admin/enrollments")
def create_enrollment(payload: EnrollRequest):
    ok, msg = enroll_student_to_course(payload.course_id, payload.student_id)
    return {"success": ok, "message": msg}


# ─── Admin: Sessions ─────────────────────────────────────────────────────────

@app.get("/admin/sessions")
def get_sessions():
    rows = list_attendance_sessions()
    return [
        {
            "id": r[0],
            "course": r[1],
            "started_at": r[2],
            "ended_at": r[3],
            "is_active": bool(r[4]),
        }
        for r in rows
    ]

@app.post("/admin/sessions/start")
def start_session(payload: SessionStartRequest):
    ok, msg = start_attendance_session(payload.course_id)
    return {"success": ok, "message": msg}

@app.post("/admin/sessions/end")
def end_session(payload: SessionEndRequest):
    ok, msg = end_attendance_session(payload.session_id)
    return {"success": ok, "message": msg}


# ─── Admin: QR Codes ─────────────────────────────────────────────────────────

@app.post("/admin/qr/{course_id}")
def generate_qr(course_id: int):
    course = get_course_by_id(course_id)
    if not course:
        raise HTTPException(status_code=404, detail="Course not found.")
    file_path, qr_data = generate_course_qr(course[0], course[4])
    return {"success": True, "qr_data": qr_data, "image_url": f"/qr/{course_id}"}

@app.get("/qr/{course_id}")
def serve_qr(course_id: int):
    qr_path = os.path.join(BASE_DIR, "qrcodes", f"course_{course_id}.png")
    if not os.path.exists(qr_path):
        raise HTTPException(status_code=404, detail="QR not generated yet.")
    return FileResponse(qr_path, media_type="image/png")


# ─── Admin: Attendance Records ────────────────────────────────────────────────

@app.get("/admin/attendance")
@app.get("/attendance-records")
def get_attendance_records():
    rows = list_attendance_records()
    return [
        {
            "id": r[0],
            "course": r[1],
            "student": r[2],
            "student_number": r[3],
            "scanned_at": r[4],
            "status": r[5],
        }
        for r in rows
    ]


# ─── Run ──────────────────────────────────────────────────────────────────────

if __name__ == "__main__":
    uvicorn.run("api:app", host="0.0.0.0", port=8000, reload=True)
