"""Checks the Gemini setup. Run: python check_ai.py  (prints no secret)."""
import os
from dotenv import load_dotenv

print('.env file found:', os.path.exists('.env'))
load_dotenv()
key = os.getenv('GEMINI_API_KEY', '').strip()
model = os.getenv('AI_MODEL', 'gemini-3.8-flash').strip()
print('Key set:', bool(key), '| length:', len(key), '| starts with AIza:', key.startswith('AIza'))
print('Model:', model)
if key:
    try:
        from google import genai
        client = genai.Client(api_key=key)
        r = client.models.generate_content(model=model, contents='Say hello in Bangla in 3 words.')
        print('SUCCESS, Gemini replied:', r.text)
    except Exception as e:
        print('FAILED:', type(e).__name__, str(e)[:400])
