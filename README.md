# Shobdo – a voice-first assistant (Bangla and English)

For elderly people and people with limited reading ability. Speak, listen, confirm.

## Features
Voice reminders with clarification and confirmation, read-aloud messages, contact calling
(the user presses call), emergency help, shopping list, voice navigation, repeat / slower / stop.
**Digital Guide (প্রযুক্তি সহায়ক):** step-by-step help with Wi-Fi, Bluetooth, text size, sound,
calls, photos, WhatsApp, battery and scam safety on Android, iPhone, Windows and Mac. It only
speaks the steps and never changes the device. See [docs/GUIDE.md](docs/GUIDE.md).

## Run (Windows)
    python -m venv .venv
    .\.venv\Scripts\python.exe -m pip install -r requirements.txt
    copy .env.example .env      (set SECRET_KEY, MONGO_URI, DEMO_LOGIN_ENABLED=true)
    .\.venv\Scripts\python.exe run.py
Open http://127.0.0.1:5000 in Chrome. MongoDB must be running.

## Run (Mac, e.g. MacBook Air M1)
    python3 -m venv .venv && source .venv/bin/activate
    pip install -r requirements.txt
    cp .env.example .env        (set SECRET_KEY, MONGO_URI, DEMO_LOGIN_ENABLED=true)
    python run.py
A 403 on port 5000 means AirPlay Receiver is on: System Settings → General → AirDrop & Handoff.

## Tests
    .\.venv\Scripts\python.exe -m pytest -q

## Limitations (demo)
Messages and contacts are sample data. Replies and bill payment are simulations.
The shopping list is stored in the browser. Reminders are spoken only while the page is open.

## AI conversation and sign-in (Features 17-20)
- Talk about anything: `POST /api/assistant` sends what the user said to Google Gemini on the
  server (key in `.env` as `GEMINI_API_KEY`, never in the browser). Gemini sorts it into
  conversation (answered), app action (turned into a normal command that still needs "yes"),
  or sensitive (only points to the red SOS button). No key = the old keyword commands.
- History: last 10 exchanges per user (`conversations` collection, deleted after 7 days).
  `GET /api/assistant/history`, `DELETE /api/assistant/history` (New conversation button).
- Sign-in pages: `/login`, `/register` (normal or caregiver account, never admin), `/pair`.
- Elderly users never type a password: the caregiver page (`/caregiver`) gives a 6-digit
  one-time code; typing it at `/pair` keeps that phone signed in for 180 days, until the
  caregiver presses "Sign out this phone".
