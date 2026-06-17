# HRMS Salary Slip Bot — Run Guide

## Prerequisites

- Python 3.10+
- Node.js 22+
- Chromium (required by `whatsapp-web.js` for QR authentication)

---

## 1. Backend — OpenWA Server

Start the WhatsApp API gateway:

```bash
cd openwa-server
npm install
npm run start:dev
```

Runs at: **http://localhost:2785**  
Swagger docs: **http://localhost:2785/api/docs**

---

## 2. Frontend — Flask GUI

Start the salary slip management dashboard (separate terminal):

```bash
cd bot
set PYTHONPATH=%CD%..
python -m bot.gui.app
```

Or from project root:

```bash
set PYTHONPATH=D:\HRMS BOT\HRMS BOT
python -m bot.gui.app
```

Runs at: **http://127.0.0.1:5050**

---

## 3. WhatsApp Session — QR Authentication

If the session is disconnected, re-authenticate by scanning a QR code:

### a) Start the session

```bash
curl -X POST http://localhost:2785/api/sessions/{SESSION_ID}/start ^
  -H "X-API-Key: {API_KEY}"
```

### b) Get QR code

```bash
curl http://localhost:2785/api/sessions/{SESSION_ID}/qr ^
  -H "X-API-Key: {API_KEY}"
```

This returns a base64 PNG data URL. Save it to a file and open it:

```bash
# PowerShell
$qr = curl http://localhost:2785/api/sessions/{SESSION_ID}/qr -H "X-API-Key: {API_KEY}" | ConvertFrom-Json
$bytes = [Convert]::FromBase64String($qr.qrCode -replace 'data:image/png;base64,', '')
[IO.File]::WriteAllBytes("qr.png", $bytes)
```

### c) Scan with phone

Open **qr.png** and scan it with WhatsApp on your phone (Linked Devices → Link a Device).

### d) Verify session is ready

```bash
curl http://localhost:2785/api/sessions/{SESSION_ID} ^
  -H "X-API-Key: {API_KEY}"
```

Look for `"status": "ready"`.

---

## 4. Environment Configuration

**.env** file (at project root):

```env
OPENWA_BASE_URL=http://localhost:2785/api
OPENWA_API_KEY=owa_k1_...
OPENWA_SESSION_ID=9aef67ee-...
COUNTRY_CODE=91
EXCEL_PATH=employees.xlsx
SALARY_SLIPS_DIR=salary_slips
SMTP_HOST=smtp.gmail.com
SMTP_PORT=587
SMTP_USER=hradmin@example.com
SMTP_PASS=...
SMTP_FROM=hradmin@example.com
DELAY_BETWEEN_MESSAGES_SECONDS=5
MAX_RETRIES=3
CHANNEL=whatsapp
```

---

## 5. Usage

1. Start **OpenWA backend** (Step 1)
2. Start **Flask GUI** (Step 2)
3. Ensure **WhatsApp session** is `"ready"` (Step 3)
4. Open **http://127.0.0.1:5050** in browser
5. Configure paths, click **Load Data**
6. Select employees with checkboxes (or send to all)
7. Click **Send Selected (N)** or **Send All**

---

## Quick Start (all in one)

```bash
# Terminal 1: OpenWA Backend
cd openwa-server
npm run start:dev

# Terminal 2: Flask GUI
set PYTHONPATH=D:\HRMS BOT\HRMS BOT
python -m bot.gui.app
```

Then authenticate the WhatsApp session via the OpenWA dashboard at **http://localhost:2886** or the QR API above.
