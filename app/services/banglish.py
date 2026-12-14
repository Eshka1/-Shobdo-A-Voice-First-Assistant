"""Romanized Bangla -> Bangla script, word by word, so one rule set serves both.
Only a closed word list is converted; names and English words pass through."""
import re
import unicodedata

_PAIRS = """kal:কাল kalke:কালকে klk:কালকে aj:আজ ajke:আজকে porshu:পরশু
sokal:সকাল sokale:সকালে shokal:সকাল shokale:সকালে bhor:ভোর bhore:ভোরে dupur:দুপুর dupure:দুপুরে
bikal:বিকাল bikale:বিকালে shondha:সন্ধ্যা shondhay:সন্ধ্যায় raat:রাত rat:রাত raate:রাতে rate:রাতে
sare:সাড়ে sharey:সাড়ে pone:পৌনে poune:পৌনে sowa:সোয়া shoa:সোয়া
dao:দাও dio:দিও diyo:দিও den:দেন diyen:দিয়েন deo:দিও daika:ডেকে deke:ডেকে
uthaia:উঠিয়ে uthiye:উঠিয়ে mone:মনে korai:করিয়ে koriye:করিয়ে koraia:করিয়ে
amake:আমাকে amare:আমাকে amar:আমার amr:আমার
hae:হ্যাঁ ha:হ্যাঁ hum:হুম ji:জি accha:আচ্ছা thik:ঠিক ache:আছে kore:করে na:না lagbe:লাগবে bad:বাদ
phone:ফোন koro:করো dibo:দিব ase:আছে"""
WORDS = {k: unicodedata.normalize('NFC', v) for k, v in (p.split(':') for p in _PAIRS.split())}
# "bad" and "rate" are also English words: convert them only in a Bangla phrase
_GUARD = {'bad': r'(?= dao)', 'rate': r'(?= \d)'}
_RE = re.compile('|'.join(rf'\b{w}\b{_GUARD.get(w, "")}' for w in WORDS), re.I)


def to_bangla(text):
    text = re.sub(r'(\d)\s*(?:tay|ta)\b', r'\1টায়', text, flags=re.I)
    return unicodedata.normalize('NFC', _RE.sub(lambda m: WORDS[m.group(0).lower()], text))
