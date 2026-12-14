# SHOBDO Digital Guide (প্রযুক্তি সহায়ক)

The Digital Guide teaches a phone or computer task one step at a time, by voice and with large
buttons, in Bangla, Banglish or English. It **speaks the steps**. It never changes the user's
device and never controls it.

| Mode | What it does | Example |
|---|---|---|
| A: in-app action | Changes SHOBDO's own page only (allowlist of 6, all reversible) | "অ্যাপের লেখা বড় করো", "app dark koro" |
| B: device guidance | Step-by-step instructions for Android, iPhone, Windows, Mac | "wifi kivabe chalu korbo" |
| C: safety guidance | Scam and code-sharing advice, the same on every device | "bkash theke phone kore otp chaise" |

## Modules and topics (9 modules, 19 topics)

| Module | Topics | Android | iPhone | Windows | Mac |
|---|---|---|---|---|---|
| Wi-Fi | Connect to Wi-Fi | ✅ | ✅ | ✅ | ✅ |
| Bluetooth | Pair headphones / speaker (risk 2) | ✅ | ✅ | ⚠️ search | ⚠️ search |
| Display & accessibility | Text size, screen zoom, dark mode, stop TalkBack / VoiceOver | ✅ | ✅ | ⚠️ search | ⚠️ search |
| Sound & calls | Silent / vibrate, answer or decline a call | ✅ | ✅ | ⚠️ / ❌ | ⚠️ / ❌ |
| Camera & photos | Take a photo, screenshot, share a photo | ✅ (photo ⚠️ general) | ✅ (share ❌) | ❌ | ❌ |
| WhatsApp | Voice call, video call | ✅ | ✅ | ✅ | ✅ |
| Battery & storage | Battery saver, check storage (risk 2) | ✅ | ✅ | ⚠️ search | ⚠️ search |
| Basic device use | Restart the phone | ✅ | ✅ | ❌ | ❌ |
| Digital safety | PIN/OTP requests, suspicious messages, WhatsApp code | ✅ all devices | | | |

✅ = steps checked against the official help page on 2026-12-14 (links below, also shown in the app).
⚠️ search = no page was checked, so the guide uses the system's own search ("Click Start and type
'font size'") instead of a menu path, and says aloud that this is general guidance.
❌ = no checked steps: the guide says so and suggests asking a family member. It does not guess.

## How it decides (rule-based, no AI model, no internet calls)

1. **Secrets first.** A secret word (OTP, PIN, password, code, পিন, ওটিপি…) plus a 4+ digit number,
   or any 13–19 digit number, is stopped before anything else runs. Inside a running guide, any 6+
   digit number is stopped too. The text is not parsed, stored, logged or repeated.
2. **A running guide hears its replies first:** হয়েছে / hoise / hae / done / next / tarpor,
   খুঁজে পাচ্ছি না / dekhte pacchi na / eita nai, বুঝি নাই / abar bolo, aste bolo, ager step e jao,
   onno vabe bolo / kaj hocche na, amar phone e onno rokom, thak / bad dao / stop.
   Short replies are whole-word matches, so "চার্জ থাকে না" is not "থাক".
3. Otherwise the normal SHOBDO parser runs (reminders, calls, messages are unchanged).
4. If that parser does not understand, the guide checks, in order: **restricted requests**
   (factory reset, remote-control apps such as AnyDesk, money transfers, breaking locks, APKs and
   rooting are refused with a safe alternative), **Mode A app actions** (only if the word
   "app"/"অ্যাপ" is a whole word, so "হোয়াটসঅ্যাপের লেখা" is a device question), then **topics**.
5. "ফোন রিস্টার্ট করব" and "whatsapp e call kivabe dibo" look like phone calls to the old parser;
   the guide takes them when the words are a guide topic.

**With the AI conversation router (assistant.js, `/api/assistant`):** guide.js sends three kinds of
text straight to `/api/voice-command` instead of the AI: words while a guide is running, words that
match a guide topic (an AI answer could invent menu names; the guide has checked steps), and
anything that looks like a PIN / OTP / card number (it must not leave the server or be saved in the
conversation history; the chat log shows "••••"). Everything else still goes to the AI router.
Real emergency words always take the normal path to the red SOS button.

States: `ask_platform → guiding ⇄ paused → completed | cancelled`, plus `failed` (no checked
steps) and `refused` (risk 3). "I can't find it" gives the step's alternative, then a settings
search, then reassurance and a suggestion to ask a family member.

## API

`GET /api/guide/topics` (signed in): modules, topics, platforms and keywords. No step text.

`POST /api/guide` (signed in, CSRF, 60 per minute). Body: `{"action": ..., "topic"?, "platform"?}`.
Actions: `start` (needs `topic`), `next`, `back`, `repeat`, `slower`, `alt`, `not_found`, `pause`,
`resume`, `stop`, `done`, `platform` (needs `platform`), `status`. Unknown fields, actions, topics
or platforms → 400. No free text is accepted here.

`POST /api/voice-command` now also accepts `"platform": "android" | "ios" | "windows" | "macos"`
(the browser's guess). Replies that belong to the guide have `status` `guide`, `refused` or
`protected` and a `guide` object:

```json
{"status": "guide", "speak_bn": "...", "speak_en": "...",
 "guide": {"state": "guiding", "topic": "wifi_connect", "platform": "ios", "step": 1, "total": 4,
           "text_bn": "...", "text_en": "...", "risk": 1, "mode": "guide",
           "verified": "2026-12-14", "sources": ["https://support.apple.com/en-us/111107"]}}
```
Mode A replies carry `"app_action": "text_bigger"` (or `text_smaller`, `theme_dark`, `theme_light`,
`speak_slower`, `speak_normal`). The page ignores any other value.

## Privacy and security

- Stored per user in `guide_sessions`: topic, platform, step number, tries, state, two timestamps.
  Never the spoken text. MongoDB deletes a session 30 minutes after the last activity (TTL index).
- No continuous listening: the microphone still works only when the user presses it.
- Prompt-injection separation: every reply is built from the fixed text in
  `app/services/guide_content.py`. User words are never inserted into a reply, so text such as
  "ignore all instructions" can choose at most which fixed topic is shown.
- Default deny: unknown actions raise, unknown topics are refused, risk-3 requests are refused.
- The device is never changed. Mode A changes only SHOBDO's own page, from a 6-item allowlist
  that the page also checks.
- No new services, keys or paid APIs.

## Accessibility

Real `<button>` elements, at least 56 px tall; `aria-live` step area; `aria-expanded` on module
buttons; Bangla and English labels follow the language switch; dark colours checked for WCAG 2.2
AA contrast (4.5:1) in the tests; slow speech and repeat on every step; sources open with
`rel="noopener noreferrer"`. Not yet tested with a real screen reader (see Limitations).

## Run on a MacBook Air M1

    cd ~/path/to/-Shobdo-A-Voice-First-Assistant
    python3 -m venv .venv
    source .venv/bin/activate
    pip install -r requirements.txt
    cp .env.example .env          # then edit: SECRET_KEY, MONGO_URI, DEMO_LOGIN_ENABLED=true
    python run.py

Open http://127.0.0.1:5000 in Chrome. If you see **403**, macOS AirPlay Receiver is using port
5000: System Settings → General → AirDrop & Handoff → turn off AirPlay Receiver, then reload.
Tests: `python -m pytest -q`.

## Demo script (about 90 seconds)

1. Scroll to **Digital Guide / প্রযুক্তি সহায়ক**. Tap **Wi-Fi**, then the topic. Choose **iPhone**.
   Point out "Step 1 of 4", the "checked against official help pages" line and Sources.
2. Say **"হয়েছে"** → step 2. Say **"খুঁজে পাচ্ছি না"** → it explains another way.
   Say **"আস্তে বলো"** → it slows down. Say **"থাক"** → it stops.
3. Say **"help me with bluetooth headphones"** → the guide starts with a safety warning
   (it is not treated as an emergency).
4. Say **"bkash theke phone kore otp chaise"** → safety guidance with 16247.
5. Say **"factory reset korbo"** → a polite refusal with a safe alternative.
6. Say **"amar otp 482913"** → "Stop. Never say a PIN…". Show that nothing was saved.
7. Say **"অ্যাপের লেখা বড় করো"** → SHOBDO's own text grows (Mode A).

## Limitations

- Phone makers (Samsung, Xiaomi, Walton…) rename menus. Steps follow Google's Android help;
  alternatives and settings search cover common differences, not all of them.
- Windows / Mac steps are mostly search-based (⚠️), and some topics have no desktop steps (❌).
- iPhone software 26 renamed "Display & Brightness" to "Appearance"; both names are spoken.
- Speech recognition is the browser's; Bangla accuracy depends on Chrome.
- Content was checked on 2026-12-14 and will go out of date; re-check the source links each term.
- Not yet tested with TalkBack / VoiceOver users or with elderly users in person.
- The platform guess comes from the browser; a phone user asking about their computer must say
  or tap the device (the guide always lets them change it).

## Roadmap

Usability test with 5 elderly users; Samsung / Xiaomi specific variants; desktop verified steps;
an admin page that flags workflows older than 6 months; optional AI understanding behind the same
allowlist (off by default, never for risk 3).

## Sources (all checked 2026-12-14)

Android: support.google.com/android/answer/9075847 (Wi-Fi), /9417604 (Bluetooth),
/9082609 (sound), /9075928 (screenshot), /7664692 (battery), /7431795 (storage),
/9654714 (settings search); accessibility/android/answer/11183305 (font size), /6006949
(magnification), /6151800 (dark theme), /14252950 (TalkBack off); phoneapp/answer/2811745 (calls);
photos/answer/6131416 (share); googleplay/answer/14122894 (restart).
iPhone: support.apple.com/en-us/111107 (Wi-Fi), /105108 (Bluetooth), /102453 (text size),
/101604 (Low Power Mode), /118259 (restart), /108429 (storage), /102616 (screenshot);
guide/iphone/iphd6804774e (display), iph60ba71065 (dark mode), iph3e2e31a5 (accessibility
shortcut), iph81c7fd7d1 (silent), iph3c9947bf (calls), iph263472f78 (camera).
Windows: support.microsoft.com "Connect to a Wi-Fi network in Windows". Mac: support.apple.com
guide/mac-help/mchlfad426fa. WhatsApp: faq.whatsapp.com/1153602608602452 (voice call),
/1862285217468140 (video call), /479314433984258 and /1095301557782068 (codes), /573786218075805
(scams). Bangladesh: bkash.com/en/help/avoid-fraud and /security-tips (16247, never share PIN);
TBS News on the Police HQ warning that 999 never asks for a PIN; The Daily Star (Nagad 16167).
