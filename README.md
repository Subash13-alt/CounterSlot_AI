# CounterSlot AI

AI-powered citizen service assistant. Citizens learn what a government service needs, check their documents, find an open e-Sevai Maiyam / CSC / bank branch, book a slot, contact the operator on WhatsApp, verify everything before leaving home, and track their application. Operators manage appointments and centre availability.

Stack: Flask, SQLite, Bootstrap 5, Leaflet + OpenStreetMap, Chart.js, Google Gemini (optional, with rule-based fallback).

https://counterslot-ai.onrender.com

## Setup

```bash
cd CounterSlot-AI
python -m venv venv
venv\Scripts\activate          # Windows
# source venv/bin/activate     # macOS / Linux
pip install -r requirements.txt
copy .env.example .env         # Windows   (macOS/Linux: cp .env.example .env)
```

Optional: put your Gemini key in `.env` (`GEMINI_API_KEY=...`, free from https://aistudio.google.com/apikey). Without a key the assistant runs in rule-based fallback mode and still works.

## Run

```bash
python app.py
```

Open http://127.0.0.1:5000. The database (`counterslot.db`) is created with demo data on first run. To reset the demo data: `python database.py`.

An internet connection is needed for the map tiles, Bootstrap, Leaflet and Chart.js (loaded from CDNs).

## Demo logins

| Role | Mobile | Password |
|---|---|---|
| Citizen | 9876543210 | citizen123 |
| Operator (T. Nagar e-Sevai Maiyam) | 9876543211 | operator123 |

The login page also has click-to-fill buttons.

## Suggested demo script

1. Log in as citizen. On the dashboard ask: "I want to apply for an income certificate."
2. The AI card shows procedure, documents (Aadhaar and address proof available, income proof missing), charges and time.
3. My Documents: pick Income Certificate, see the checklist, add Income Proof.
4. Find Nearby Centres: filter, click markers, try "Use my location".
5. Book Appointment: choose service, centre, date, slot. Open WhatsApp from the confirmation.
6. Verify Before You Leave: YELLOW for a pending appointment, GREEN once the operator accepts and documents are ready, RED for Perambur CSC (closed) with alternatives.
7. Application Tracking: add an application, press "Simulate update".
8. Log in as operator (second browser or private window): accept the request, then Centre Availability: set status to Closed.
9. Back as citizen: the centre shows Closed, verification turns RED and a notification arrives.

## What is simulated

- Centre statuses, waiting times and portal status (Operational / Degraded / Down) are demo data edited by the operator. Verification results are labelled as simulated.
- Application tracking is manual. There is no live government API.
- Service fees, timelines and eligibility are sample information and are flagged "confirm before relying on this" in the UI.
- WhatsApp numbers are samples.

## Files

```
app.py            Flask routes, Gemini integration and fallback, verification logic
database.py       SQLite schema and demo data
templates/        Jinja pages (citizen and operator)
static/           CSS and shared JavaScript
uploads/          Private uploaded documents (served only to their owner)
```

## Gemini behaviour

Gemini (REST API, `GEMINI_MODEL`, default `gemini-2.5-flash`) understands the message, picks a service from the knowledge base and writes a short reply in the user's language. The procedure, documents, charges and timelines always come from the `services` table, never from the model. If the key is missing or the call fails, keyword matching with English, Tamil, Hindi and Tanglish keywords takes over.

## Not production-ready

No CSRF tokens, no rate limiting, demo passwords. Use it as a hackathon prototype.

## Deploy (Render example)

1. Push this folder to a GitHub repository (do not commit `.env` or `counterslot.db`).
2. On render.com create a new Web Service from the repo. Build command: `pip install -r requirements.txt`. Start command: `gunicorn app:app --workers 1 --threads 4`.
3. Environment variables: `SECRET_KEY` (long random text), `GEMINI_API_KEY` (optional), `GEMINI_MODEL` (optional).
4. SQLite and uploaded files live on disk. Free instances reset their disk on every restart, so demo data returns to its original state. For data that survives, add a persistent disk (paid) mounted at `/var/data` and set `DATABASE_PATH=/var/data/counterslot.db` and `UPLOAD_DIR=/var/data/uploads`.
5. Use the HTTPS URL Render gives you. The "Use my location" button only works over HTTPS.
