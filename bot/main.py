#!/usr/bin/env python3
import sys
import time
from datetime import datetime
from pathlib import Path

from config import Config
from excel_reader import ExcelReader
from pdf_matcher import PDFMatcher
from whatsapp_sender import WhatsAppSender
from email_sender import EmailSender


def print_banner():
    print("=" * 60)
    print("  HRMS Salary Slip WhatsApp Bot")
    print("  Powered by OpenWA")
    print("=" * 60)


def print_summary(success: int, failed: int, skipped_no_pdf: int, skipped_no_phone: int, duration: float):
    print()
    print("=" * 60)
    print("  DISTRIBUTION SUMMARY")
    print("=" * 60)
    print(f"  Successfully sent:       {success}")
    print(f"  Failed:                  {failed}")
    print(f"  Skipped (no PDF found):  {skipped_no_pdf}")
    print(f"  Skipped (no phone):      {skipped_no_phone}")
    print(f"  Total processed:         {success + failed + skipped_no_pdf + skipped_no_phone}")
    print(f"  Duration:                {duration:.1f} seconds")
    print("=" * 60)


def main():
    print_banner()

    dry_run = "--dry-run" in sys.argv
    auto_yes = "-y" in sys.argv or "--yes" in sys.argv
    send_email = "--email" in sys.argv

    month = ""
    year = ""
    for i, arg in enumerate(sys.argv):
        if arg == "--month" and i + 1 < len(sys.argv):
            month = sys.argv[i + 1]
        elif arg == "--year" and i + 1 < len(sys.argv):
            year = sys.argv[i + 1]

    cfg = Config()

    excel_path = Path(cfg.EXCEL_PATH)
    if not excel_path.exists():
        excel_path = Path(__file__).parent.parent / cfg.EXCEL_PATH

    slips_dir = Path(cfg.SALARY_SLIPS_DIR)
    if not slips_dir.exists():
        slips_dir = Path(__file__).parent.parent / cfg.SALARY_SLIPS_DIR

    if not cfg.OPENWA_API_KEY or cfg.OPENWA_API_KEY == "your-api-key-here":
        if not dry_run:
            print("\n[ERROR] Please configure OPENWA_API_KEY in .env file")
            sys.exit(1)

    if not cfg.OPENWA_SESSION_ID or cfg.OPENWA_SESSION_ID == "your-session-id-here":
        if not dry_run:
            print("\n[ERROR] Please configure OPENWA_SESSION_ID in .env file")
            sys.exit(1)

    if dry_run:
        print("\n  [DRY RUN MODE] No messages will be sent")

    print(f"\n[1/4] Reading employees from: {excel_path}")
    try:
        reader = ExcelReader(str(excel_path))
        employees = reader.read_employees()
        print(f"  Found {len(employees)} employees with mobile numbers")
    except Exception as e:
        print(f"  [ERROR] Failed to read Excel: {e}")
        sys.exit(1)

    if not employees:
        print("  [ERROR] No employees found in Excel file")
        sys.exit(1)

    print(f"\n[2/4] Scanning salary slips from: {slips_dir}")
    try:
        matcher = PDFMatcher(str(slips_dir))
        employee_ids = {emp.emp_id for emp in employees}
        matched, unmatched_slips, missing_slips = matcher.match_slips_to_employees(employee_ids)
        all_slips = matcher.scan_slips()
        print(f"  Found {len(all_slips)} PDF files")
        print(f"  Matched: {len(matched)} employees")
    except Exception as e:
        print(f"  [ERROR] Failed to scan salary slips: {e}")
        sys.exit(1)

    if unmatched_slips:
        print(f"\n  Warning: {len(unmatched_slips)} PDF(s) have no matching employee in Excel:")
        for s in unmatched_slips:
            print(f"    - {s}")

    if missing_slips:
        print(f"\n  Warning: {len(missing_slips)} employee(s) have no salary slip PDF:")
        for eid in missing_slips:
            print(f"    - {eid}")

    if not matched:
        print("\n  [ERROR] No matches found between PDFs and employees")
        sys.exit(1)

    if dry_run:
        print(f"\n  [DRY RUN] Would send {len(matched)} salary slips")
        for emp_id, slip in matched:
            emp = next((e for e in employees if e.emp_id == emp_id), None)
            name_part = emp.name.replace(" ", "_") if emp else "unknown"
            if month and year:
                fname = f"salary_slip_{emp_id}_{name_part}_{month}_{year}.pdf"
            else:
                fname = f"salary_slip_{emp_id}_{name_part}.pdf"
            print(f"    - {emp_id}: {fname}")
        print("\n  Dry run complete. Remove --dry-run to send for real.")
        return 0

    print(f"\n[3/4] Connecting to OpenWA...")
    sender = WhatsAppSender(
        base_url=cfg.OPENWA_BASE_URL,
        api_key=cfg.OPENWA_API_KEY,
        session_id=cfg.OPENWA_SESSION_ID,
        country_code=cfg.COUNTRY_CODE,
    )

    if not sender.check_health():
        print("  [WARNING] OpenWA health check failed. Server may be unreachable.")
        if not auto_yes:
            proceed = input("  Continue anyway? (y/N): ")
            if proceed.lower() != "y":
                print("  Aborted.")
                sys.exit(1)

    email_sender = None
    if send_email:
        if not cfg.SMTP_USER or not cfg.SMTP_PASS:
            print("  [ERROR] SMTP credentials not configured in .env (SMTP_USER, SMTP_PASS)")
            sys.exit(1)
        email_sender = EmailSender(
            smtp_host=cfg.SMTP_HOST,
            smtp_port=cfg.SMTP_PORT,
            smtp_user=cfg.SMTP_USER,
            smtp_pass=cfg.SMTP_PASS,
            from_email=cfg.SMTP_FROM or cfg.SMTP_USER,
        )
        print(f"  Email channel enabled (SMTP: {cfg.SMTP_HOST}:{cfg.SMTP_PORT})")

    print(f"\n[4/4] Sending salary slips...")
    print(f"  Delay between messages: {cfg.DELAY_BETWEEN_MESSAGES_SECONDS}s")
    print()

    emp_map = {emp.emp_id: emp for emp in employees}

    success_count = 0
    failed_count = 0
    skipped_no_pdf = 0
    skipped_no_phone = 0

    start_time = time.time()

    for idx, (emp_id, slip) in enumerate(matched, 1):
        employee = emp_map.get(emp_id)
        if not employee:
            skipped_no_pdf += 1
            continue

        if not employee.mobile:
            print(f"  [{idx}/{len(matched)}] {employee.name} ({emp_id}) — SKIPPED (no phone)")
            skipped_no_phone += 1
            continue

        print(f"  [{idx}/{len(matched)}] Sending to {employee.name} (mobile: {employee.mobile})...", end=" ")

        success, result = sender.send_salary_slip(
            pdf_path=slip.file_path,
            mobile=employee.mobile,
            employee_name=employee.name,
            emp_id=emp_id,
            month=month,
            year=year,
            max_retries=cfg.MAX_RETRIES,
        )

        if success:
            print(f"WA OK ({result})")
            success_count += 1
        else:
            print(f"WA FAILED ({result})")
            failed_count += 1

        if email_sender and employee.email:
            print(f"     Sending email to {employee.email}...", end=" ")
            e_success, e_result = email_sender.send_salary_slip(
                pdf_path=slip.file_path,
                to_email=employee.email,
                employee_name=employee.name,
                emp_id=emp_id,
                month=month,
                year=year,
            )
            if e_success:
                print(f"Email OK")
                success_count += 1
            else:
                print(f"Email FAILED ({e_result})")
                failed_count += 1

        if idx < len(matched):
            time.sleep(cfg.DELAY_BETWEEN_MESSAGES_SECONDS)

    duration = time.time() - start_time

    print_summary(success_count, failed_count, skipped_no_pdf, skipped_no_phone, duration)

    return 0 if failed_count == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
