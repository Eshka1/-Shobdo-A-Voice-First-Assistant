"""SHOBDO Digital Guide engine: understands the request, walks the user through steps.

Pure logic (no Flask), like voice_service.py. Rule-based on purpose: no AI model, no network.
- The guide only SPEAKS steps. It never changes the user's device.
- Default deny: unknown actions, unknown topics and restricted requests are refused.
- Privacy: user text is never stored, logged or echoed back. A session keeps only
  topic, platform, step number, state and timestamps, and expires after 30 minutes.
"""
import re
import unicodedata
from datetime import datetime, timedelta, timezone

from app.services.guide_content import (APP_ACTIONS, MODULES, PLATFORMS, RESTRICTED, TOPICS,
                                        VERIFIED_ON)

UTC = timezone.utc
SESSION_TTL = timedelta(minutes=30)
ACTIVE = ('ask_platform', 'guiding', 'paused')
ACTIONS = ('start', 'next', 'back', 'repeat', 'slower', 'alt', 'not_found', 'pause', 'resume',
           'stop', 'done', 'platform', 'status')
_BN_DIGITS = str.maketrans('০১২৩৪৫৬৭৮৯', '0123456789')
_TO_BN = str.maketrans('0123456789', '০১২৩৪৫৬৭৮৯')


def _norm(text):
    t = unicodedata.normalize('NFC', text or '').translate(_BN_DIGITS).lower()
    return ' ' + re.sub(r'[।?!,;:"\'()\[\]]', ' ', t).strip() + ' '


_LETTER = r'[a-z0-9\u0980-\u09ff]'


def _has(norm, phrase, whole=False):
    """Topic keywords: Bangla matches anywhere (Bangla adds endings: ওয়াইফাইতে), Latin must start
    a word, so 'pin' never matches 'spinning'. whole=True (short replies like "ha", "থাক")
    needs a full word on both sides, so "থাকে" is not "থাক" and "hang" is not "ha"."""
    phrase = unicodedata.normalize('NFC', phrase)
    if whole:
        return re.search(f'(?<!{_LETTER})' + re.escape(phrase) + f'(?!{_LETTER})', norm) is not None
    if re.search(r'[a-z0-9]', phrase[0]):
        return re.search(r'(?<![a-z0-9])' + re.escape(phrase), norm) is not None
    return phrase in norm


def _any(norm, phrases, whole=False):
    return any(_has(norm, p, whole) for p in phrases)


# ------------------------------------------------------------- sensitive input
_SECRET_WORDS = ['otp', 'pin', 'password', 'passcode', 'code', 'cvv', 'ওটিপি', 'পিন', 'পাসওয়ার্ড',
                 'কোড', 'গোপন নম্বর']


def is_sensitive(text, strict=False):
    """True when the text looks like it contains a secret: a secret word plus a 4+ digit
    number, or a card-length number. strict (inside a guide) also blocks any 6+ digit run."""
    norm = _norm(text)
    digits = re.findall(r'\d[\d\s-]*\d|\d', norm)
    runs = [re.sub(r'\D', '', d) for d in digits]
    if any(13 <= len(r) <= 19 for r in runs):
        return True
    if any(len(r) >= 4 for r in runs) and _any(norm, _SECRET_WORDS, whole=True):   # "pink 2026" is not a PIN
        return True
    return strict and any(len(r) >= 6 for r in runs)


SENSITIVE_REPLY = ('থামুন। কোনো পিন, ওটিপি, পাসওয়ার্ড বা কার্ড নম্বর জোরে বলবেন না, কাউকে দেবেন না। '
                   'আমি এটা সেভ করিনি। কেউ চাইলে ফোন কেটে দিন।',
                   'Stop. Never say a PIN, OTP, password or card number aloud, and never give it to anyone. '
                   'I did not save it. If someone is asking for it, hang up.')


def sensitive_payload():
    bn, en = SENSITIVE_REPLY
    return {'status': 'protected', 'code': 'sensitive_input', 'speak_bn': bn, 'speak_en': en}


# ------------------------------------------------------------------- the NLU
PROGRESS = [  # checked in this order: the first match wins
    ('stop', ['থাক', 'বাদ দাও', 'বাদ দিন', 'বন্ধ করো', 'বন্ধ কর', 'থামো', 'থামুন', 'বাতিল', 'স্টপ',
              'thak', 'bad dao', 'bad den', 'bondho koro', 'stop', 'cancel', 'quit', 'exit']),
    ('pause', ['একটু দাঁড়াও', 'একটু দাড়াও', 'অপেক্ষা', 'পরে করব', 'darao', 'dara', 'pore korbo', 'pause',
               'wait', 'hold on']),
    ('resume', ['আবার শুরু', 'চলো', 'চালিয়ে যাও', 'cholo', 'chalao', 'resume', 'continue']),
    ('back', ['আগের', 'পেছনে', 'পিছনে', 'ager', 'pichone', 'previous', 'back', 'go back']),
    ('slower', ['আস্তে', 'ধীরে', 'aste', 'dhire', 'slow']),
    ('repeat', ['আবার বলো', 'আবার বলুন', 'বুঝি নাই', 'বুঝিনি', 'বুঝি নি', 'বুঝলাম না', 'আরেকবার', 'abar bolo',
                'abar bolen', 'bujhi nai', 'bujhini', 'bujhlam na', 'repeat', 'again', 'say that again']),
    ('not_found', ['খুঁজে পাচ্ছি না', 'খুজে পাচ্ছি না', 'দেখতে পাচ্ছি না', 'পাচ্ছি না', 'পাইতেছি না', 'এটা নাই',
                   'এটা নেই', 'এইটা নাই', 'khuje pacchi na', 'khuje pachi na', 'dekhte pacchi na',
                   'pacchi na', 'pachi na', 'paitesi na', 'eita nai', 'eta nai', 'nai', "can't find",
                   'cannot find', 'cant find', 'not there', "don't see", 'dont see', 'not found']),
    ('alt', ['অন্যভাবে', 'অন্য ভাবে', 'কাজ হচ্ছে না', 'কাজ করছে না', 'হচ্ছে না', 'হইতেছে না', 'onno vabe',
             'onnovabe', 'onno bhabe', 'kaj hocche na', 'kaj korche na', 'hocche na', 'another way',
             'other way', 'not working', "doesn't work", 'does not work']),
    ('platform', ['অন্যরকম', 'অন্য রকম', 'অন্য ফোন', 'onno rokom', 'different phone', 'different device',
                  'looks different']),
    ('done', ['সমাধান হয়েছে', 'ঠিক হয়ে গেছে', 'হয়ে গেছে', 'কাজ হয়ে গেছে', 'hoye geche', 'thik hoye geche',
              'solved', 'fixed', 'all done', 'it works', 'it worked']),
    ('next', ['হয়েছে', 'হইছে', 'হইসে', 'হ্যাঁ', 'হ্যা', 'হুম', 'পরের', 'তারপর', 'ঠিক আছে', 'ওকে', 'করেছি',
              'hoyeche', 'hoise', 'hoiche', 'hoyse', 'hae', 'ha', 'haa', 'hum', 'done', 'next', 'tarpor',
              'porer', 'ok', 'okay', 'yes', 'korechi']),
]

PLATFORM_WORDS = [  # Mac first: a "macbook laptop" is a Mac
    ('macos', ['ম্যাক', 'মেক', 'mac', 'macbook', 'imac', 'apple computer']),
    ('ios', ['আইফোন', 'আই ফোন', 'আইপ্যাড', 'iphone', 'i phone', 'ipad', 'apple phone']),
    ('windows', ['উইন্ডোজ', 'কম্পিউটার', 'ল্যাপটপ', 'পিসি', 'windows', 'computer', 'laptop', 'pc', 'desktop']),
    ('android', ['অ্যান্ড্রয়েড', 'এন্ড্রয়েড', 'অ্যান্ড্রয়েড', 'স্যামসাং', 'শাওমি', 'ওয়ালটন', 'সিম্ফনি', 'android',
                 'samsung', 'xiaomi', 'redmi', 'poco', 'vivo', 'oppo', 'realme', 'symphony', 'walton', 'pixel',
                 'tecno', 'infinix', 'nokia', 'motorola', 'huawei', 'honor', 'oneplus', 'itel']),
]

_APP_WORDS = ['অ্যাপের', 'অ্যাপে', 'অ্যাপ', 'এপের', 'এপে', 'এপ', 'app', 'apps', 'appe', 'apper', 'shobdo']
_APP_RULES = [  # (action, needs any of)
    ('text_bigger', [['লেখা', 'অক্ষর', 'ফন্ট', 'lekha', 'okkhor', 'font', 'text'], ['বড়', 'বাড়া', 'boro', 'bigger', 'big', 'larger', 'increase']]),
    ('text_smaller', [['লেখা', 'অক্ষর', 'ফন্ট', 'lekha', 'okkhor', 'font', 'text'], ['ছোট', 'কমা', 'choto', 'smaller', 'small', 'decrease']]),
    ('theme_dark', [['ডার্ক', 'অন্ধকার', 'কালো', 'গাঢ়', 'dark', 'kalo', 'night']]),
    ('theme_light', [['আলো', 'হালকা', 'সাদা', 'লাইট', 'light', 'alo', 'sada', 'bright']]),
    ('speak_slower', [['আস্তে', 'ধীরে', 'aste', 'dhire', 'slow']]),
    ('speak_normal', [['স্বাভাবিক', 'নরমাল', 'shabhabik', 'normal']]),
]


def classify_progress(text):
    norm = _norm(text)
    for action, phrases in PROGRESS:
        if _any(norm, phrases, whole=True):
            return action
    return None


def detect_platform(text):
    norm = _norm(text)
    for platform, words in PLATFORM_WORDS:
        if _any(norm, words, whole=True):
            return platform
    return None


def match_restricted(text):
    norm = _norm(text)
    for rule in RESTRICTED:
        if _any(norm, rule['keywords']):
            return rule
    return None


def match_app_action(text):
    """Mode A: only when the user clearly means SHOBDO itself ("অ্যাপের লেখা বড় করো")."""
    norm = _norm(text)
    if not _any(norm, _APP_WORDS, whole=True):     # whole word: "হোয়াটসঅ্যাপ" is not "অ্যাপ"
        return None
    for action, groups in _APP_RULES:
        if all(_any(norm, words) for words in groups):
            return action
    return None


def match_topic(text):
    """Best topic by total length of matched keywords (longer = more specific), or None."""
    norm = _norm(text)
    best, best_score = None, 0
    for topic_id, topic in TOPICS.items():
        score = sum(len(k) for k in topic['keywords'] if _has(norm, k))
        if score > best_score:
            best, best_score = topic_id, score
    return best


# ----------------------------------------------------------------- the stores
class InMemoryGuideStore:
    def __init__(self):
        self.docs = {}

    def get(self, user_id):
        return self.docs.get(str(user_id))

    def put(self, user_id, doc):
        self.docs[str(user_id)] = dict(doc)

    def delete(self, user_id):
        self.docs.pop(str(user_id), None)


class MongoGuideStore:
    """One document per user in guide_sessions; a TTL index deletes stale ones."""
    def __init__(self, collection):
        self.c = collection

    def get(self, user_id):
        return self.c.find_one({'user_id': str(user_id)}, {'_id': 0})

    def put(self, user_id, doc):
        self.c.replace_one({'user_id': str(user_id)}, {**doc, 'user_id': str(user_id)}, upsert=True)

    def delete(self, user_id):
        self.c.delete_one({'user_id': str(user_id)})


# ------------------------------------------------------------- the workflows
_GENERIC = {
    'android': lambda bn, en: [
        {'bn': 'ফোনের সেটিংস অ্যাপ খুলুন।', 'en': 'Open the Settings app on your phone.'},
        {'bn': f'ওপরের সার্চ ঘরে চাপুন এবং লিখুন "{bn}"।', 'en': f'Tap the search box at the top and type "{en}".'},
        {'bn': 'যে ফল আসে সেটায় চাপুন।', 'en': 'Tap the result that appears.'}],
    'windows': lambda bn, en: [
        {'bn': 'স্টার্ট বোতামে ক্লিক করুন, অথবা কিবোর্ডের উইন্ডোজ বোতাম চাপুন।',
         'en': 'Click Start, or press the Windows key on the keyboard.'},
        {'bn': f'লিখুন "{en}"।', 'en': f'Type "{en}".'},
        {'bn': 'ওপরে যে সেটিংস আসে সেটায় ক্লিক করুন।', 'en': 'Click the Settings result at the top.'}],
    'macos': lambda bn, en: [
        {'bn': 'ওপরে বাম কোণের অ্যাপল চিহ্নে ক্লিক করুন, তারপর "সিস্টেম সেটিংস"।',
         'en': 'Click the Apple menu at the top-left corner, then "System Settings".'},
        {'bn': f'বাম পাশের ওপরের সার্চ ঘরে লিখুন "{en}"।', 'en': f'In the search field at the top of the sidebar, type "{en}".'},
        {'bn': 'যে ফল আসে সেটায় ক্লিক করুন।', 'en': 'Click the result that appears.'}],
}
_OTHER_WAY = {   # "search for it" in each system's own words ({0} = Bangla term, {1} = English)
    'android': ('অন্যভাবে চেষ্টা করি: সেটিংস খুলে ওপরের সার্চ ঘরে লিখুন "{0}"।',
                'Another way: open Settings and type "{1}" in the search box at the top.'),
    'windows': ('অন্যভাবে চেষ্টা করি: স্টার্ট বোতামে ক্লিক করে লিখুন "{1}"।',
                'Another way: click Start and type "{1}".'),
    'macos': ('অন্যভাবে চেষ্টা করি: সিস্টেম সেটিংস খুলে সার্চ ঘরে লিখুন "{1}"।',
              'Another way: open System Settings and type "{1}" in the search field.'),
}
_GENERIC_SOURCES = {'android': ['https://support.google.com/android/answer/9654714']}


def workflow(topic_id, platform):
    """The verified steps, or a search-based fallback (verified=None), or None."""
    topic = TOPICS[topic_id]
    flows = topic['platforms']
    if 'any' in flows:
        return flows['any']
    if platform in flows:
        return flows[platform]
    if 'search' in topic and platform in _GENERIC:
        bn, en = topic['search']
        return {'steps': _GENERIC[platform](bn, en), 'sources': _GENERIC_SOURCES.get(platform, []),
                'verified': None}
    return None


def topic_list():
    """For GET /api/guide/topics: no step text, just what the menu needs."""
    out = []
    for topic_id, t in TOPICS.items():
        out.append({'id': topic_id, 'module': t['module'], 'module_bn': MODULES[t['module']][0],
                    'module_en': MODULES[t['module']][1], 'title_bn': t['title'][0],
                    'title_en': t['title'][1], 'risk': t['risk'], 'mode': t.get('mode', 'guide'),
                    'platforms': [p for p in PLATFORMS if workflow(topic_id, p)],
                    'keywords': t['keywords']})
    return out


# ----------------------------------------------------------------- the engine
M = {
    'ask_platform': ('আপনার যন্ত্রটা কী? অ্যান্ড্রয়েড ফোন, আইফোন, উইন্ডোজ কম্পিউটার, না ম্যাক?',
                     'Which device are you using: Android phone, iPhone, Windows computer or Mac?'),
    'hint': ('ধাপ শেষ হলে বলুন "হয়েছে"। না বুঝলে বলুন "আবার বলো"। থামতে বলুন "থাক"।',
             'Say "done" when the step is finished, "repeat" to hear it again, or "stop" to end.'),
    'general': ('এটা সাধারণ নির্দেশনা, আপনার স্ক্রিন একটু আলাদা হতে পারে।',
                'This is general guidance; your screen may look a little different.'),
    'completed': ('চমৎকার! কাজটা শেষ হয়েছে। আর কিছু লাগলে বলুন।', 'Well done! That is finished. Ask me anything else.'),
    'stopped': ('ঠিক আছে, থামলাম। আবার দরকার হলে বলবেন।', 'All right, I stopped. Ask again whenever you need.'),
    'paused': ('ঠিক আছে, অপেক্ষা করছি। তৈরি হলে বলুন "চলো"।', 'All right, I am waiting. Say "continue" when ready.'),
    'first_step': ('এটাই প্রথম ধাপ।', 'This is the first step.'),
    'stuck': ('কোনো সমস্যা নেই, ফোনভেদে স্ক্রিন আলাদা হয়। পরিবারের কাউকে দেখাতে পারেন। পরের ধাপে যেতে বলুন "হয়েছে", '
              'থামতে বলুন "থাক"।',
              'No problem, screens differ between devices. You can show this to a family member. Say "done" '
              'to go on, or "stop" to end.'),
    'unclear': ('বুঝতে পারিনি। বলুন "হয়েছে", "আবার বলো", "খুঁজে পাচ্ছি না" বা "থাক"।',
                'I did not understand. Say "done", "repeat", "I can\'t find it" or "stop".'),
    'no_session': ('এখন কোনো গাইড চলছে না। কী শিখতে চান বলুন, যেমন "ওয়াই-ফাই চালু করব কীভাবে"।',
                   'No guide is running. Tell me what you want to learn, for example "how do I turn on Wi-Fi".'),
    'not_available': ('এই যন্ত্রের জন্য যাচাই করা ধাপ আমার কাছে নেই। ভুল পথ বলতে চাই না। পরিবারের কাউকে বা '
                      'অফিসিয়াল সাপোর্টে জিজ্ঞেস করুন।',
                      "I don't have checked steps for this device, and I won't guess. Please ask a family "
                      'member or the official support.'),
    'unknown_topic': ('এই বিষয়টা এখনো জানি না। আমি ওয়াই-ফাই, ব্লুটুথ, লেখা বড় করা, শব্দ, কল, ছবি, হোয়াটসঅ্যাপ, '
                      'ব্যাটারি আর নিরাপত্তা নিয়ে সাহায্য করতে পারি।',
                      "I don't know that topic yet. I can help with Wi-Fi, Bluetooth, text size, sound, calls, "
                      'photos, WhatsApp, battery and safety.'),
}


def _bn(n):
    return str(n).translate(_TO_BN)


class GuideEngine:
    def __init__(self, store):
        self.store = store

    # ---- session helpers
    def _load(self, user_id, now):
        doc = self.store.get(user_id)
        if not doc or doc.get('state') not in ACTIVE:
            return None
        expires = doc['expires_at']
        if (expires if expires.tzinfo else expires.replace(tzinfo=UTC)) <= now:
            self.store.delete(user_id)
            return None
        return doc

    def _save(self, user_id, doc, now):
        doc['updated_at'], doc['expires_at'] = now, now + SESSION_TTL
        self.store.put(user_id, doc)

    def active(self, user_id, now=None):
        return self._load(user_id, now or datetime.now(UTC)) is not None

    # ---- payloads
    def _payload(self, doc, pair, extra=None, state=None):
        topic = TOPICS[doc['topic']]
        flow = workflow(doc['topic'], doc.get('platform')) if doc.get('platform') or 'any' in topic['platforms'] else None
        guide = {'state': state or doc['state'], 'topic': doc['topic'], 'module': topic['module'],
                 'title_bn': topic['title'][0], 'title_en': topic['title'][1], 'risk': topic['risk'],
                 'mode': topic.get('mode', 'guide'), 'platform': doc.get('platform')}
        if flow:
            step = flow['steps'][doc['step']]
            guide.update(step=doc['step'] + 1, total=len(flow['steps']), text_bn=step['bn'],
                         text_en=step['en'], has_alt='alt_bn' in step, verified=flow['verified'],
                         sources=flow['sources'])
        bn, en = pair
        return {'status': 'guide', 'speak_bn': bn, 'speak_en': en, 'guide': guide, **(extra or {})}

    def _step_pair(self, doc, prefix=('', ''), alt=False):
        flow = workflow(doc['topic'], doc['platform'])
        step, n, total = flow['steps'][doc['step']], doc['step'] + 1, len(flow['steps'])
        bn = step['alt_bn'] if alt else step['bn']
        en = step['alt_en'] if alt else step['en']
        return (f'{prefix[0]}ধাপ {_bn(n)}, মোট {_bn(total)}টির মধ্যে। {bn}'.strip(),
                f'{prefix[1]}Step {n} of {total}. {en}'.strip())

    def _end(self, user_id, doc, state, pair):
        self.store.delete(user_id)
        return self._payload(doc, pair, state=state)

    # ---- entry points
    def start(self, user_id, topic_id, platform=None, now=None):
        now = now or datetime.now(UTC)
        if topic_id not in TOPICS:
            return {'status': 'guide', 'code': 'unknown_topic', 'speak_bn': M['unknown_topic'][0],
                    'speak_en': M['unknown_topic'][1]}
        topic = TOPICS[topic_id]
        doc = {'topic': topic_id, 'platform': platform if platform in PLATFORMS else None,
               'step': 0, 'tries': 0, 'state': 'guiding'}
        if 'any' in topic['platforms']:
            doc['platform'] = None
            return self._begin(user_id, doc, now)
        if doc['platform'] is None:
            doc['state'] = 'ask_platform'
            self._save(user_id, doc, now)
            title = topic['title']
            return self._payload(doc, (f'{title[0]}। {M["ask_platform"][0]}', f'{title[1]}. {M["ask_platform"][1]}'))
        return self._begin(user_id, doc, now)

    def _begin(self, user_id, doc, now):
        topic = TOPICS[doc['topic']]
        flow = workflow(doc['topic'], doc['platform'])
        if flow is None:
            return self._end(user_id, doc, 'failed', M['not_available'])
        doc.update(state='guiding', step=0, tries=0)
        self._save(user_id, doc, now)
        intro_bn, intro_en = topic['title'][0] + '। ', topic['title'][1] + '. '
        if 'warning' in topic:                 # risk 2: the warning comes before any step
            intro_bn += topic['warning'][0] + ' '
            intro_en += topic['warning'][1] + ' '
        if flow['verified'] is None:
            intro_bn += M['general'][0] + ' '
            intro_en += M['general'][1] + ' '
        bn, en = self._step_pair(doc, (intro_bn, intro_en))
        return self._payload(doc, (f'{bn} {M["hint"][0]}', f'{en} {M["hint"][1]}'))

    def act(self, user_id, action, platform=None, now=None):
        """Buttons and recognised voice replies. Unknown actions are refused."""
        now = now or datetime.now(UTC)
        if action not in ACTIONS or action == 'start':
            raise ValueError('unknown action')
        doc = self._load(user_id, now)
        if doc is None:
            return {'status': 'guide', 'code': 'no_session', 'speak_bn': M['no_session'][0],
                    'speak_en': M['no_session'][1], 'guide': {'state': 'idle'}}
        if action == 'stop':
            return self._end(user_id, doc, 'cancelled', M['stopped'])
        if action == 'platform':
            if platform in PLATFORMS:
                doc['platform'] = platform
                return self._begin(user_id, doc, now)
            if 'any' in TOPICS[doc['topic']]['platforms']:   # safety tips fit every device
                return self._payload(doc, self._step_pair(doc))
            doc['state'] = 'ask_platform'
            self._save(user_id, doc, now)
            return self._payload(doc, M['ask_platform'])
        if doc['state'] == 'ask_platform':
            return self._payload(doc, M['ask_platform'])
        if action == 'status':
            return self._payload(doc, self._step_pair(doc))
        if action == 'pause':
            doc['state'] = 'paused'
            self._save(user_id, doc, now)
            return self._payload(doc, M['paused'])
        doc['state'] = 'guiding'                 # any other action resumes a paused guide
        total = len(workflow(doc['topic'], doc['platform'])['steps'])
        extra = None
        if action in ('next', 'done'):
            if action == 'done' or doc['step'] + 1 >= total:
                return self._end(user_id, doc, 'completed', M['completed'])
            doc['step'] += 1
            doc['tries'] = 0
            pair = self._step_pair(doc)
        elif action == 'back':
            if doc['step'] == 0:
                pair = self._step_pair(doc, (M['first_step'][0] + ' ', M['first_step'][1] + ' '))
            else:
                doc['step'] -= 1
                doc['tries'] = 0
                pair = self._step_pair(doc)
        elif action in ('alt', 'not_found'):
            doc['tries'] += 1
            pair = self._other_way(doc)
        else:                                    # repeat, slower, resume
            pair = self._step_pair(doc)
            if action == 'slower':
                extra = {'action': 'slow_down'}
        self._save(user_id, doc, now)
        return self._payload(doc, pair, extra)

    def _other_way(self, doc):
        """First try: the step's alternative, else settings search. After that: reassure."""
        if doc['tries'] >= 3:
            return M['stuck']
        flow = workflow(doc['topic'], doc['platform'])
        step = flow['steps'][doc['step']]
        if doc['tries'] == 1 and 'alt_bn' in step:
            return self._step_pair(doc, alt=True)
        topic = TOPICS[doc['topic']]
        if 'search' in topic and doc['platform'] in _OTHER_WAY:
            bn, en = _OTHER_WAY[doc['platform']]
            return bn.format(*topic['search']), en.format(*topic['search'])
        return M['stuck']

    # ---- voice integration (called from voice_service)
    @staticmethod
    def claims(text):
        """True when the words are a guide subject, e.g. "ফোন রিস্টার্ট করব" is not a call to "রিস্টার্ট"."""
        return bool(match_restricted(text) or match_topic(text))

    def continue_from_voice(self, user_id, text, platform=None, now=None):
        """While a guide is running, its replies come first ("হয়েছে", "থাক", "আমার আইফোন").
        Returns None when the text is not a guide reply, so normal commands still work."""
        now = now or datetime.now(UTC)
        doc = self._load(user_id, now)
        if doc is None:
            return None
        if doc['state'] == 'ask_platform':
            said = detect_platform(text)
            if said:
                return self.act(user_id, 'platform', platform=said, now=now)
            progress = classify_progress(text)
            return self.act(user_id, 'stop', now=now) if progress == 'stop' else None
        progress = classify_progress(text)
        if progress == 'platform':
            said = detect_platform(text)
            return self.act(user_id, 'platform', platform=said, now=now)
        if progress is None:
            return None
        if doc['state'] == 'paused' and progress == 'next':
            progress = 'resume'
        return self.act(user_id, progress, now=now)

    def start_from_voice(self, user_id, text, platform=None, now=None):
        """A new request that the reminder/call parser did not understand. Returns None when
        it is not a guide request either."""
        now = now or datetime.now(UTC)
        rule = match_restricted(text)
        if rule:
            bn, en = rule['reply']
            return {'status': 'refused', 'code': rule['code'], 'speak_bn': bn, 'speak_en': en,
                    'guide': {'state': 'refused', 'risk': 3}}
        action = match_app_action(text)
        if action:
            bn, en = APP_ACTIONS[action]
            return {'status': 'guide', 'app_action': action, 'speak_bn': bn, 'speak_en': en,
                    'guide': {'state': 'idle', 'mode': 'app'}}
        topic_id = match_topic(text)
        if topic_id is None:
            if self._load(user_id, now):
                return self._payload(self._load(user_id, now), M['unclear'])
            return None
        return self.start(user_id, topic_id, platform=detect_platform(text) or platform, now=now)


__all__ = ['GuideEngine', 'InMemoryGuideStore', 'MongoGuideStore', 'is_sensitive', 'sensitive_payload',
           'classify_progress', 'detect_platform', 'match_topic', 'match_restricted', 'match_app_action',
           'workflow', 'topic_list', 'ACTIONS', 'VERIFIED_ON']
