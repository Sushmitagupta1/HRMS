import base64, requests, time

api_key = 'owa_k1_a0b09585026194e8279aab71581c0ad0bbfe98600247b34b71ccd00ed018e212'
session_id = '9aef67ee-a655-4058-a1bf-87dab4da559a'
headers = {'X-API-Key': api_key, 'Content-Type': 'application/json'}

slips = [
    ('salary_slips/1001_Rahul Patel.pdf', '916202740250@c.us', 'krish kumar', '1001'),
    ('salary_slips/1002_Neha Shah.pdf', '919726003240@c.us', 'Neha Shah', '1002'),
    ('salary_slips/1003_Amit Kumar.pdf', '917698612324@c.us', 'Amit Kumar', '1003'),
]

for path, chat_id, name, emp_id in slips:
    try:
        with open(path, 'rb') as f:
            pdf_b64 = base64.b64encode(f.read()).decode()
        safe_name = name.replace(' ', '_')
        payload = {
            'chatId': chat_id,
            'base64': pdf_b64,
            'mimetype': 'application/pdf',
            'filename': f'salary_slip_{emp_id}_{safe_name}.pdf',
            'caption': f'Dear {name}, please find attached your salary slip.'
        }
        r = requests.post(f'http://localhost:2785/api/sessions/{session_id}/messages/send-document',
                         headers=headers, json=payload, timeout=60)
        if r.status_code == 201:
            print(f'{name}: OK')
        else:
            print(f'{name}: FAILED ({r.status_code}) - {r.text[:200]}')
        time.sleep(5)
    except Exception as e:
        print(f'{name}: ERROR - {e}')
