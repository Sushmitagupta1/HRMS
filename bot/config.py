import os
from dotenv import load_dotenv

load_dotenv()


class Config:
    OPENWA_BASE_URL: str = os.getenv("OPENWA_BASE_URL", "http://localhost:2785/api")
    OPENWA_API_KEY: str = os.getenv("OPENWA_API_KEY", "")
    OPENWA_SESSION_ID: str = os.getenv("OPENWA_SESSION_ID", "")

    COUNTRY_CODE: str = os.getenv("COUNTRY_CODE", "91")

    EXCEL_PATH: str = os.getenv("EXCEL_PATH", "employees.xlsx")
    SALARY_SLIPS_DIR: str = os.getenv("SALARY_SLIPS_DIR", "salary_slips")

    SMTP_HOST: str = os.getenv("SMTP_HOST", "smtp.gmail.com")
    SMTP_PORT: int = int(os.getenv("SMTP_PORT", "587"))
    SMTP_USER: str = os.getenv("SMTP_USER", "")
    SMTP_PASS: str = os.getenv("SMTP_PASS", "")
    SMTP_FROM: str = os.getenv("SMTP_FROM", "")

    CHANNEL: str = os.getenv("CHANNEL", "whatsapp")

    DELAY_BETWEEN_MESSAGES_SECONDS: int = int(os.getenv("DELAY_BETWEEN_MESSAGES_SECONDS", "5"))
    MAX_RETRIES: int = int(os.getenv("MAX_RETRIES", "3"))
