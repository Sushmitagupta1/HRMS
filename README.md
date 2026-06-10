# HRMS Salary Slip WhatsApp & Email Bot

Send salary slips to employees via **WhatsApp** and **Email** automatically.

```
Excel (employees.xlsx)  ─┐
                          ├──► Python Bot ──► OpenWA API ──► WhatsApp
PDFs (salary_slips/)   ──┤                ├──► SMTP       ──► Email
                          └──► Flask GUI  ──► Browser UI
```

## Features

- 📄 Reads employee data from Excel
- 📎 Matches PDF salary slips to employees by code
- 💬 Sends PDFs via WhatsApp (using OpenWA)
- 📧 Sends PDFs via Email (SMTP)
- 🖥️ Web dashboard (Flask UI)
- 📊 Distribution summary with success/fail counts

## Prerequisites

- Python 3.10+
- Node.js 22+
- A WhatsApp number for the bot

## Quick Start

### 1. OpenWA Server

```bash
cd openwa-server
npm install
npm run build
node dist/main.js
```

OpenWA runs at `http://localhost:2785` — API key shown in console on first run.

### 2. Python Bot

```bash
# Virtual environment
python -m venv venv
.\venv\Scripts\activate      # Windows
source venv/bin/activate     # Linux/Mac

# Install dependencies
pip install -r bot/requirements.txt
```

### 3. Configure

Copy `.env` and set:

| Variable | Description |
|----------|-------------|
| `OPENWA_API_KEY` | API key from OpenWA |
| `OPENWA_SESSION_ID` | WhatsApp session ID |
| `COUNTRY_CODE` | Country code (default: 91 for India) |
| `SMTP_HOST` | SMTP server (e.g. `smtp.gmail.com`) |
| `SMTP_USER` | Email address |
| `SMTP_PASS` | App password |

### 4. Prepare Data

- **Excel:** Place `employees.xlsx` with columns: Id, Name, Mobile, Email
- **PDFs:** Place salary slips in `salary_slips/` named `EMPCODE_Name.pdf`

### 5. Send Salary Slips

```bash
# WhatsApp only
python bot/main.py

# WhatsApp + Email
python bot/main.py --email

# Dry run (preview only)
python bot/main.py --dry-run
```

### 6. Web Dashboard

```bash
python bot/gui/app.py
```

Open http://127.0.0.1:5050

## Excel Format

| Id | Name | Mobile | Email |
|----|------|--------|-------|
| EMP001 | John Doe | 9876543210 | john@example.com |

Auto-detects: `Employee ID`, `Emp Code`, `Phone`, `Contact`, etc.

## PDF Naming

`EMPCODE_Name.pdf` — part before first `_` or `-` is the employee code.

Examples: `EMP001_John_Doe.pdf`, `EMP002_Jane_Smith.pdf`

## Configuration

| Variable | Default | Description |
|----------|---------|-------------|
| `OPENWA_BASE_URL` | `http://localhost:2785/api` | OpenWA API URL |
| `OPENWA_API_KEY` | — | OpenWA API key |
| `OPENWA_SESSION_ID` | — | WhatsApp session ID |
| `COUNTRY_CODE` | `91` | Country code |
| `EXCEL_PATH` | `employees.xlsx` | Employee Excel file |
| `SALARY_SLIPS_DIR` | `salary_slips` | PDFs directory |
| `SMTP_HOST` | `smtp.gmail.com` | SMTP server |
| `SMTP_PORT` | `587` | SMTP port |
| `SMTP_USER` | — | SMTP username/email |
| `SMTP_PASS` | — | SMTP app password |
| `DELAY_BETWEEN_MESSAGES_SECONDS` | `5` | Delay between sends |
| `MAX_RETRIES` | `3` | Retry attempts per send |

## Commands

| Flag | Description |
|------|-------------|
| `--dry-run` | Preview without sending |
| `--email` | Also send via email |
| `-y` / `--yes` | Auto-confirm prompts |
| `--month` | Salary month (for filename) |
| `--year` | Salary year (for filename) |
