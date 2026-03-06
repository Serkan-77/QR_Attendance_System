import os
import qrcode

# QR codes are saved next to this script, inside qrcodes/
QR_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "qrcodes")


def generate_course_qr(course_id, qr_token):
    """
    Generates a QR code PNG for the given course and saves it to qrcodes/.
    Returns (file_path, qr_data).
    """
    qr_data = f"course_id={course_id};token={qr_token}"

    os.makedirs(QR_DIR, exist_ok=True)
    file_path = os.path.join(QR_DIR, f"course_{course_id}.png")

    qr = qrcode.QRCode(version=1, box_size=10, border=4)
    qr.add_data(qr_data)
    qr.make(fit=True)

    img = qr.make_image(fill_color="black", back_color="white")
    img.save(file_path)

    return file_path, qr_data
