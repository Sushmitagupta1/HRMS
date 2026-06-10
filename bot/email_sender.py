import smtplib
from email.mime.base import MIMEBase
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from email import encoders
from pathlib import Path


class EmailSender:
    def __init__(self, smtp_host: str, smtp_port: int, smtp_user: str, smtp_pass: str, from_email: str):
        self.smtp_host = smtp_host
        self.smtp_port = smtp_port
        self.smtp_user = smtp_user
        self.smtp_pass = smtp_pass
        self.from_email = from_email

    def send_salary_slip(self, pdf_path: Path, to_email: str, employee_name: str, emp_id: str, month: str = "", year: str = "") -> tuple[bool, str]:
        try:
            msg = MIMEMultipart()
            msg["From"] = self.from_email
            msg["To"] = to_email
            msg["Subject"] = f"Salary Slip - {month} {year}" if month and year else "Salary Slip"

            body = f"Dear {employee_name},\n\nPlease find attached your salary slip"
            if month and year:
                body += f" for {month} {year}"
            body += ".\n\nThis is an automated message from HRMS.\n\nRegards,\nHR Department"
            msg.attach(MIMEText(body, "plain"))

            with open(pdf_path, "rb") as f:
                part = MIMEBase("application", "octet-stream")
                part.set_payload(f.read())

            encoders.encode_base64(part)
            name_part = employee_name.replace(" ", "_")
            if month and year:
                fname = f"salary_slip_{emp_id}_{name_part}_{month}_{year}.pdf"
            else:
                fname = f"salary_slip_{emp_id}_{name_part}.pdf"
            part.add_header("Content-Disposition", f"attachment; filename={fname}")
            msg.attach(part)

            with smtplib.SMTP(self.smtp_host, self.smtp_port, timeout=30) as server:
                server.starttls()
                server.login(self.smtp_user, self.smtp_pass)
                server.send_message(msg)

            return True, to_email

        except Exception as e:
            return False, str(e)
