# Shobdo – a voice-first assistant (Bangla and English)

For elderly people and people with limited reading ability. Speak, listen, confirm.

## Features
Voice reminders with clarification and confirmation, read-aloud messages, contact calling
(the user presses call), emergency help, shopping list, voice navigation, repeat / slower / stop.

## Run (Windows)
    python -m venv .venv
    .\.venv\Scripts\python.exe -m pip install -r requirements.txt
    copy .env.example .env      (set SECRET_KEY, MONGO_URI, DEMO_LOGIN_ENABLED=true)
    .\.venv\Scripts\python.exe run.py
Open http://127.0.0.1:5000 in Chrome. MongoDB must be running.

## Tests
    .\.venv\Scripts\python.exe -m pytest -q

## Limitations (demo)
Messages and contacts are sample data. Replies and bill payment are simulations.
The shopping list is stored in the browser. Reminders are spoken only while the page is open.