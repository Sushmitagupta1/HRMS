import json
import os
import threading
import time
from io import StringIO
from pathlib import Path

import requests
from flask import Flask, jsonify, render_template, request

from bot.config import Config
from bot.excel_reader import ExcelReader
from bot.pdf_matcher import PDFMatcher
from bot.whatsapp_sender import WhatsAppSender
from bot.email_sender import EmailSender

app = Flask(__name__)

PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent
ENV_PATH = PROJECT_ROOT / ".env"

send_state = {
    "running": False,
    "logs": [],
    "progress": {"total": 0, "sent": 0, "failed": 0, "skipped": 0, "current": 0},
    "summary": None,
}


def add_log(message: str):
    ts = time.strftime("%H:%M:%S")
    send_state["logs"].append(f"[{ts}] {message}")
    if len(send_state["logs"]) > 1000:
        send_state["logs"] = send_state["logs"][-500:]


def send_worker(cfg: Config, month: str = "", year: str = "", channel: str = "whatsapp",
               smtp_host: str = "", smtp_port: int = 587, smtp_user: str = "",
               smtp_pass: str = "", smtp_from: str = "", employee_ids: list = None):
    send_state["running"] = True
    send_state["logs"] = []
    send_state["summary"] = None
    send_state["progress"] = {"total": 0, "sent": 0, "failed": 0, "skipped": 0, "current": 0}

    try:
        excel_path = Path(cfg.EXCEL_PATH)
        if not excel_path.exists():
            excel_path = PROJECT_ROOT / cfg.EXCEL_PATH

        slips_dir = Path(cfg.SALARY_SLIPS_DIR)
        if not slips_dir.exists():
            slips_dir = PROJECT_ROOT / cfg.SALARY_SLIPS_DIR

        add_log("Reading employees from Excel...")
        reader = ExcelReader(str(excel_path))
        employees = reader.read_employees()
        add_log(f"Found {len(employees)} employees")

        add_log("Scanning salary slips...")
        matcher = PDFMatcher(str(slips_dir))
        emp_ids = {e.emp_id for e in employees}
        matched, unmatch, missing = matcher.match_slips_to_employees(emp_ids)
        add_log(f"Matched {len(matched)} employees to PDFs")

        if employee_ids:
            matched = [(eid, slip) for eid, slip in matched if eid in employee_ids]
            add_log(f"Filtered to {len(matched)} selected employees")

        if not matched:
            add_log("ERROR: No matches found")
            send_state["running"] = False
            return

        send_whatsapp = channel in ("whatsapp", "both")
        send_email_ch = channel in ("email", "both")

        wa_sender = None
        em_sender = None

        if send_whatsapp:
            add_log("Connecting to OpenWA...")
            wa_sender = WhatsAppSender(
                base_url=cfg.OPENWA_BASE_URL,
                api_key=cfg.OPENWA_API_KEY,
                session_id=cfg.OPENWA_SESSION_ID,
                country_code=cfg.COUNTRY_CODE,
            )
            if not wa_sender.check_health():
                add_log("WARNING: OpenWA health check failed")

        if send_email_ch:
            add_log(f"SMTP: {smtp_host}:{smtp_port}")
            em_sender = EmailSender(
                smtp_host=smtp_host or cfg.SMTP_HOST,
                smtp_port=int(smtp_port) if smtp_port else cfg.SMTP_PORT,
                smtp_user=smtp_user or cfg.SMTP_USER,
                smtp_pass=smtp_pass or cfg.SMTP_PASS,
                from_email=smtp_from or cfg.SMTP_FROM or smtp_user or cfg.SMTP_USER,
            )

        emp_map = {e.emp_id: e for e in employees}
        total = len(matched)
        send_state["progress"]["total"] = total

        for idx, (emp_id, slip) in enumerate(matched, 1):
            send_state["progress"]["current"] = idx
            employee = emp_map.get(emp_id)

            if not employee:
                add_log(f"[{idx}/{total}] {emp_id}: SKIPPED (no employee record)")
                send_state["progress"]["skipped"] += 1
                continue

            if send_whatsapp:
                if not employee.mobile:
                    add_log(f"[{idx}/{total}] {employee.name}: SKIPPED WhatsApp (no phone)")
                    send_state["progress"]["skipped"] += 1
                else:
                    add_log(f"[{idx}/{total}] WhatsApp -> {employee.name} ({employee.mobile})...")
                    wa_ok, wa_result = wa_sender.send_salary_slip(
                        pdf_path=slip.file_path,
                        mobile=employee.mobile,
                        employee_name=employee.name,
                        emp_id=emp_id,
                        month=month,
                        year=year,
                        max_retries=cfg.MAX_RETRIES,
                    )
                    if wa_ok:
                        add_log(f"  WhatsApp OK (msg_id: {wa_result})")
                        send_state["progress"]["sent"] += 1
                    else:
                        add_log(f"  WhatsApp FAILED ({wa_result})")
                        send_state["progress"]["failed"] += 1

            if send_email_ch:
                if not employee.email:
                    add_log(f"[{idx}/{total}] {employee.name}: SKIPPED Email (no email)")
                    send_state["progress"]["skipped"] += 1
                else:
                    add_log(f"[{idx}/{total}] Email -> {employee.name} ({employee.email})...")
                    em_ok, em_result = em_sender.send_salary_slip(
                        pdf_path=slip.file_path,
                        to_email=employee.email,
                        employee_name=employee.name,
                        emp_id=emp_id,
                        month=month,
                        year=year,
                    )
                    if em_ok:
                        add_log(f"  Email OK")
                        send_state["progress"]["sent"] += 1
                    else:
                        add_log(f"  Email FAILED ({em_result})")
                        send_state["progress"]["failed"] += 1

            if idx < total:
                time.sleep(cfg.DELAY_BETWEEN_MESSAGES_SECONDS)

        p = send_state["progress"]
        send_state["summary"] = {
            "sent": p["sent"],
            "failed": p["failed"],
            "skipped": p["skipped"],
            "total": total,
        }
        add_log("Distribution complete!")

    except Exception as e:
        add_log(f"ERROR: {e}")

    send_state["running"] = False


@app.route("/")
def index():
    return render_template("index.html")


@app.route("/api/config", methods=["GET"])
def get_config():
    cfg = Config()
    return jsonify({
        "OPENWA_BASE_URL": cfg.OPENWA_BASE_URL,
        "OPENWA_API_KEY": cfg.OPENWA_API_KEY,
        "OPENWA_SESSION_ID": cfg.OPENWA_SESSION_ID,
        "COUNTRY_CODE": cfg.COUNTRY_CODE,
        "EXCEL_PATH": cfg.EXCEL_PATH,
        "SALARY_SLIPS_DIR": cfg.SALARY_SLIPS_DIR,
        "DELAY_BETWEEN_MESSAGES_SECONDS": cfg.DELAY_BETWEEN_MESSAGES_SECONDS,
        "MAX_RETRIES": cfg.MAX_RETRIES,
        "SMTP_HOST": cfg.SMTP_HOST,
        "SMTP_PORT": str(cfg.SMTP_PORT),
        "SMTP_USER": cfg.SMTP_USER,
        "SMTP_PASS": cfg.SMTP_PASS,
        "SMTP_FROM": cfg.SMTP_FROM,
        "CHANNEL": cfg.CHANNEL,
    })


@app.route("/api/config", methods=["POST"])
def save_config():
    data = request.json
    if not data:
        return jsonify({"error": "No data"}), 400

    lines = []
    if ENV_PATH.exists():
        existing = {}
        with open(ENV_PATH) as f:
            for line in f:
                line = line.strip()
                if line and not line.startswith("#") and "=" in line:
                    k, v = line.split("=", 1)
                    existing[k.strip()] = v.strip()

        for k, v in data.items():
            existing[k] = str(v)

        for k, v in existing.items():
            lines.append(f"{k}={v}")
    else:
        for k, v in data.items():
            lines.append(f"{k}={v}")

    with open(ENV_PATH, "w") as f:
        f.write("\n".join(lines) + "\n")

    return jsonify({"success": True})


@app.route("/api/load", methods=["POST"])
def load_data():
    data = request.json
    excel_path = data.get("excel_path", "")
    slips_dir = data.get("slips_dir", "")

    ep = Path(excel_path)
    if not ep.exists():
        ep = PROJECT_ROOT / excel_path
    if not ep.exists():
        return jsonify({"error": f"Excel file not found: {excel_path}"}), 400

    sp = Path(slips_dir)
    if not sp.exists():
        sp = PROJECT_ROOT / slips_dir
    if not sp.exists():
        return jsonify({"error": f"Directory not found: {slips_dir}"}), 400

    try:
        reader = ExcelReader(str(ep))
        employees = reader.read_employees()

        matcher = PDFMatcher(str(sp))
        matched, unmatched_pdfs, missing_emps = matcher.match_slips_to_employees({e.emp_id for e in employees})

        all_slips = matcher.scan_slips()
        slip_map = {s.emp_id: s.original_filename for s in all_slips}

        emp_list = []
        for emp in employees:
            emp_list.append({
                "emp_id": emp.emp_id,
                "name": emp.name,
                "mobile": emp.mobile,
                "email": emp.email,
                "has_pdf": emp.emp_id in slip_map,
                "pdf_name": slip_map.get(emp.emp_id, ""),
            })

        return jsonify({
            "employees": emp_list,
            "total_employees": len(employees),
            "matched": len(matched),
            "unmatched_pdfs": unmatched_pdfs,
            "missing_employees": missing_emps,
        })

    except Exception as e:
        return jsonify({"error": str(e)}), 500


@app.route("/api/send", methods=["POST"])
def start_send():
    if send_state["running"]:
        return jsonify({"error": "Already running"}), 400

    data = request.json or {}
    month = data.get("month", "")
    year = data.get("year", "")
    channel = data.get("channel", "whatsapp")
    smtp_host = data.get("smtp_host", "")
    smtp_port = data.get("smtp_port", 587)
    smtp_user = data.get("smtp_user", "")
    smtp_pass = data.get("smtp_pass", "")
    smtp_from = data.get("smtp_from", "")
    employee_ids = data.get("employee_ids", None)

    cfg = Config()
    thread = threading.Thread(
        target=send_worker,
        args=(cfg, month, year, channel, smtp_host, smtp_port, smtp_user, smtp_pass, smtp_from, employee_ids),
        daemon=True,
    )
    thread.start()
    return jsonify({"success": True})


@app.route("/api/status")
def get_status():
    cfg = Config()
    sender = WhatsAppSender(cfg.OPENWA_BASE_URL, cfg.OPENWA_API_KEY, cfg.OPENWA_SESSION_ID, cfg.COUNTRY_CODE)
    connected = sender.check_health()
    return jsonify({
        "running": send_state["running"],
        "logs": send_state["logs"][-50:],
        "progress": send_state["progress"],
        "summary": send_state["summary"],
        "connected": connected,
    })


@app.route("/api/session/info")
def session_info():
    cfg = Config()
    headers = {"X-API-Key": cfg.OPENWA_API_KEY}
    try:
        resp = requests.get(
            f"{cfg.OPENWA_BASE_URL}/sessions/{cfg.OPENWA_SESSION_ID}",
            headers=headers, timeout=5,
        )
        return jsonify(resp.json())
    except Exception as e:
        return jsonify({"status": "error", "error": str(e)}), 500


@app.route("/api/session/qr", methods=["POST"])
def session_qr():
    cfg = Config()
    headers = {"X-API-Key": cfg.OPENWA_API_KEY}

    try:
        requests.post(
            f"{cfg.OPENWA_BASE_URL}/sessions/{cfg.OPENWA_SESSION_ID}/start",
            headers=headers, timeout=10,
        )

        for _ in range(30):
            time.sleep(2)
            resp = requests.get(
                f"{cfg.OPENWA_BASE_URL}/sessions/{cfg.OPENWA_SESSION_ID}",
                headers=headers, timeout=5,
            )
            data = resp.json()
            status = data.get("status")

            if status == "ready":
                return jsonify({"status": "ready", "phone": data.get("phone")})

            if status in ("qr_ready", "initializing", "authenticating"):
                qr_resp = requests.get(
                    f"{cfg.OPENWA_BASE_URL}/sessions/{cfg.OPENWA_SESSION_ID}/qr",
                    headers=headers, timeout=10,
                )
                if qr_resp.status_code == 200:
                    return jsonify({"status": "qr", "qr": qr_resp.json()})

        return jsonify({"status": "timeout"}), 408

    except Exception as e:
        return jsonify({"status": "error", "error": str(e)}), 500


def run_gui(host="127.0.0.1", port=5050, debug=False):
    app.run(host=host, port=port, debug=debug)


if __name__ == "__main__":
    run_gui(debug=True)
