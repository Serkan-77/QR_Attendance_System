# QR Attendance System

A local MVP demo for a **QR-code-based class attendance system** built with Python, FastAPI, SQLite, and React Native (Expo).

> This is a student demo project — simple, clean, and fully working on a local network.

---

## What It Does

A teacher opens an attendance session for a course. The system generates a static QR code for that course. Students scan the QR code with the mobile app, and attendance is recorded instantly into a SQLite database.

---

## Tech Stack

| Layer | Technology |
|-------|-----------|
| Backend API | Python · FastAPI · SQLite |
| QR Generation | `qrcode` library |
| Web Admin Panel | Vanilla HTML / CSS / JS |
| Mobile App | React Native · Expo · expo-camera |

---

## Project Structure

```
QR_Attendance_System/
├── backend/
│   ├── api.py          → FastAPI server (REST API + serves admin panel)
│   ├── app.py          → Terminal CLI menu (alternative to web panel)
│   ├── database.py     → All SQLite operations
│   ├── qr_utils.py     → QR code image generation
│   ├── scanner.py      → Webcam QR scanner (optional, desktop only)
│   ├── admin.html      → Web admin panel (dark/purple UI)
│   ├── requirements.txt
│   ├── attendance.db   → Auto-created on first run
│   └── qrcodes/        → Auto-created, stores QR PNG images
│
└── mobile/
    ├── App.js          → Full mobile app (single file)
    ├── app.json
    ├── package.json
    └── babel.config.js
```

---

## Features

### Web Admin Panel (`/admin`)
- Add teachers and students
- Create courses and assign teachers
- Enroll students into courses
- Start / end attendance sessions
- Generate and display QR codes per course
- View all attendance records

### Mobile App
- Dark purple theme
- Enter student number
- Scan course QR code with camera
- Pinch-to-zoom for students far from the board
- View personal attendance history

### Backend Validation
Before recording attendance, the system checks:
1. Student exists in the database
2. QR token matches the course
3. Student is enrolled in the course
4. An active attendance session exists
5. Student has not already signed in this session

---

## Database Tables

| Table | Description |
|-------|-------------|
| `users` | Teachers and students (role-based) |
| `courses` | Course info + unique QR token per course |
| `course_students` | Student enrollment per course |
| `attendance_sessions` | Open/closed sessions per course |
| `attendance_records` | Individual attendance entries |

---

## API Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| `GET` | `/` | Health check |
| `GET` | `/admin` | Web admin panel |
| `POST` | `/scan` | Mobile QR scan → record attendance |
| `GET` | `/student/{number}/attendance` | Student's attendance history |
| `GET/POST` | `/admin/teachers` | List / add teachers |
| `GET/POST` | `/admin/students` | List / add students |
| `GET/POST` | `/admin/courses` | List / add courses |
| `GET/POST` | `/admin/enrollments` | List / enroll students |
| `GET` | `/admin/sessions` | List sessions |
| `POST` | `/admin/sessions/start` | Start attendance session |
| `POST` | `/admin/sessions/end` | End attendance session |
| `POST` | `/admin/qr/{course_id}` | Generate QR code |
| `GET` | `/qr/{course_id}` | Serve QR image |
| `GET` | `/admin/attendance` | All attendance records |

---

## Getting Started

### 1. Backend Setup

```bash
cd backend
pip install -r requirements.txt
python api.py
```

Server starts at `http://0.0.0.0:8000`

**Web Admin Panel:** Open `http://localhost:8000/admin` in your browser.

---

### 2. Mobile App Setup

```bash
cd mobile
npm install
npx expo start
```

**Before running**, update the API URL in `mobile/App.js`:

```javascript
// Find your computer's IP with: ipconfig (Windows)
const API_BASE_URL = 'http://YOUR_LOCAL_IP:8000';
```

> Your phone and computer must be on the **same Wi-Fi network**.

Scan the Expo QR code with the **Expo Go** app on your phone.

---

## Step-by-Step Demo

| Step | Where | Action |
|------|-------|--------|
| 1 | Admin Panel | Add a teacher |
| 2 | Admin Panel | Add a student (set a student number e.g. `1001`) |
| 3 | Admin Panel | Add a course, assign the teacher |
| 4 | Admin Panel | Enroll the student into the course |
| 5 | Admin Panel | Go to **QR Codes** → Generate QR for the course |
| 6 | Admin Panel | Go to **Sessions** → Start attendance session |
| 7 | Mobile App | Enter student number `1001` |
| 8 | Mobile App | Tap **Scan QR Code** → point at the QR image |
| 9 | Mobile App | "Attendance Recorded" alert appears |
| 10 | Admin Panel | Go to **Attendance** → confirm the record |

---

## Notes

- This is a **local demo only** — no cloud, no authentication, no production hardening.
- The webcam scanner (`scanner.py`) requires `opencv-python` and `pyzbar`.
- QR codes are static per course (token stored in DB). Regenerating creates a new token.
- A student cannot sign in twice for the same session.
- A course cannot have more than one active session at a time.
