"""
Desktop webcam QR scanner — for local testing only.
Requires:  pip install opencv-python pyzbar
On Windows you may also need the libzbar DLL (bundled with pyzbar on most installs).
"""

import cv2
from pyzbar.pyzbar import decode
from database import process_qr_attendance


def scan_qr_and_mark_attendance(student_number):
    """
    Opens the default webcam, waits for a QR code, then records attendance.
    Returns (success: bool, message: str).
    """
    cap = cv2.VideoCapture(0)

    if not cap.isOpened():
        return False, "Camera could not be opened."

    print("\n  Camera started. Point the QR code at the camera.")
    print("  Press Q to cancel.\n")

    while True:
        ret, frame = cap.read()
        if not ret:
            cap.release()
            cv2.destroyAllWindows()
            return False, "Failed to read from camera."

        for obj in decode(frame):
            qr_text = obj.data.decode("utf-8")

            # Draw a green box around the detected QR
            x, y, w, h = obj.rect
            cv2.rectangle(frame, (x, y), (x + w, y + h), (0, 255, 0), 2)
            cv2.putText(frame, "QR Detected", (x, y - 10),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.8, (0, 255, 0), 2)
            cv2.imshow("QR Scanner", frame)
            cv2.waitKey(800)

            cap.release()
            cv2.destroyAllWindows()
            return process_qr_attendance(student_number, qr_text)

        cv2.imshow("QR Scanner", frame)

        if cv2.waitKey(1) & 0xFF == ord("q"):
            break

    cap.release()
    cv2.destroyAllWindows()
    return False, "QR scanning cancelled."
