import base64
import re
import time
from pathlib import Path

import requests


class WhatsAppSender:
    def __init__(self, base_url: str, api_key: str, session_id: str, country_code: str = "91"):
        self.base_url = base_url.rstrip("/")
        self.api_key = api_key
        self.session_id = session_id
        self.country_code = country_code
        self.headers = {
            "X-API-Key": api_key,
            "Content-Type": "application/json",
        }

    def _format_chat_id(self, mobile: str) -> str:
        mobile = re.sub(r"[^\d]", "", mobile)
        if len(mobile) > 10 and mobile.startswith(self.country_code):
            return f"{mobile}@c.us"
        return f"{self.country_code}{mobile.lstrip('0')}@c.us"

    def check_health(self) -> bool:
        try:
            resp = requests.get(f"{self.base_url}/health", timeout=5)
            return resp.status_code == 200
        except requests.RequestException:
            return False

    def send_document(self, pdf_path: Path, chat_id: str, filename: str = "", caption: str = "") -> dict:
        if not filename:
            filename = pdf_path.name

        with open(pdf_path, "rb") as f:
            pdf_base64 = base64.b64encode(f.read()).decode("utf-8")

        payload = {
            "chatId": chat_id,
            "base64": pdf_base64,
            "mimetype": "application/pdf",
            "filename": filename,
        }

        if caption:
            payload["caption"] = caption

        headers = {
            **self.headers,
            "X-Request-ID": f"req_{int(time.time() * 1000)}",
        }

        resp = requests.post(
            f"{self.base_url}/sessions/{self.session_id}/messages/send-document",
            headers=headers,
            json=payload,
            timeout=60,
        )

        try:
            return resp.json()
        except Exception:
            return {"success": False, "error": {"message": f"HTTP {resp.status_code}: {resp.text[:500]}"}}

    def send_salary_slip(self, pdf_path: Path, mobile: str, employee_name: str, emp_id: str, month: str = "", year: str = "", max_retries: int = 3) -> tuple[bool, str]:
        chat_id = self._format_chat_id(mobile)
        name_part = employee_name.replace(" ", "_")
        if month and year:
            filename = f"salary_slip_{emp_id}_{name_part}_{month}_{year}.pdf"
            caption = f"Dear {employee_name}, please find attached your salary slip for {month} {year}."
        else:
            filename = f"salary_slip_{emp_id}_{name_part}.pdf"
            caption = f"Dear {employee_name}, please find attached your salary slip."

        for attempt in range(1, max_retries + 1):
            try:
                result = self.send_document(
                    pdf_path=pdf_path,
                    chat_id=chat_id,
                    filename=filename,
                    caption=caption,
                )

                if isinstance(result, dict):
                    if result.get("messageId"):
                        return True, result["messageId"]
                    error_msg = "unknown"
                    error_obj = result.get("error")
                    if isinstance(error_obj, dict):
                        error_msg = error_obj.get("message", str(result))
                    elif isinstance(error_obj, str):
                        error_msg = error_obj
                    else:
                        error_msg = str(result)
                else:
                    error_msg = str(result)

                    if attempt < max_retries:
                        print(f"    Retry {attempt}/{max_retries}: {error_msg}")
                        time.sleep(2)
                    else:
                        return False, error_msg

            except requests.RequestException as e:
                if attempt < max_retries:
                    print(f"    Retry {attempt}/{max_retries}: {e}")
                    time.sleep(2)
                else:
                    return False, str(e)

        return False, "Max retries exceeded"
