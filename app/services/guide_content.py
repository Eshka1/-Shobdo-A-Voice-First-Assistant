"""SHOBDO Digital Guide (প্রযুক্তি সহায়ক): the step-by-step content.

Plain data, no logic. Rules this file follows:
- Every phone workflow marked verified was checked against the official help page listed in
  its sources on VERIFIED_ON. Menu names are copied from those pages, never guessed.
- Where no page was checked (most Windows / Mac topics), the guide does NOT invent a menu path.
  It uses search-based navigation instead (Start search, Settings search, System Settings search)
  and the workflow is marked verified=None so the screen and the docs say "general guidance".
- Phone makers rename menus. Each step that is known to differ has an alternative (alt_bn/alt_en).
- User text is never inserted into these strings. Replies are built only from this file.
"""

VERIFIED_ON = '2026-12-14'

PLATFORMS = ('android', 'ios', 'windows', 'macos')
MODULES = {
    'wifi': ('ওয়াই-ফাই', 'Wi-Fi'),
    'bluetooth': ('ব্লুটুথ', 'Bluetooth'),
    'display': ('স্ক্রিন ও সহজ ব্যবহার', 'Display & accessibility'),
    'audio': ('শব্দ ও কল', 'Sound & calls'),
    'camera': ('ক্যামেরা ও ছবি', 'Camera & photos'),
    'whatsapp': ('হোয়াটসঅ্যাপ', 'WhatsApp'),
    'battery': ('ব্যাটারি ও স্টোরেজ', 'Battery & storage'),
    'basics': ('ফোনের সাধারণ কাজ', 'Basic device use'),
    'safety': ('ডিজিটাল নিরাপত্তা', 'Digital safety'),
}

# Risk levels: 0 = information only, 1 = a setting the user can easily undo,
# 2 = can delete data or connect to another device (a warning is spoken first),
# 3 = restricted: SHOBDO refuses (see RESTRICTED below).


def S(bn, en, alt_bn=None, alt_en=None):
    """One step. alt_* is what to say when the user cannot find this on their screen."""
    step = {'bn': bn, 'en': en}
    if alt_bn:
        step['alt_bn'], step['alt_en'] = alt_bn, alt_en
    return step


def W(steps, sources, verified=True):
    return {'steps': steps, 'sources': sources, 'verified': VERIFIED_ON if verified else None}


OPEN_SETTINGS = S('ফোনের সেটিংস অ্যাপ খুলুন। এটা দেখতে চাকার মতো।',
                  'Open the Settings app on your phone. Its icon looks like a gear.')
OPEN_SETTINGS_IOS = S('আইফোনের সেটিংস অ্যাপ খুলুন। এটা ধূসর চাকার মতো।',
                      'Open the Settings app on your iPhone. Its icon is a grey gear.')
G = 'https://support.google.com'
A = 'https://support.apple.com'
WA = 'https://faq.whatsapp.com'

TOPICS = {
    # ------------------------------------------------------------------ Wi-Fi
    'wifi_connect': {
        'module': 'wifi', 'risk': 1,
        'title': ('ওয়াই-ফাই চালু করে যুক্ত হওয়া', 'Turn on and connect to Wi-Fi'),
        'search': ('ওয়াই-ফাই', 'Wi-Fi'),
        'keywords': ['ওয়াইফাই', 'ওয়াই-ফাই', 'ওয়াই ফাই', 'ওয়াইফাই', 'ইন্টারনেট', 'নেট নাই', 'নেট নেই',
                     'wifi', 'wi-fi', 'wi fi', 'waifai', 'internet', 'net nai', 'net nei', 'router'],
        'platforms': {
            'android': W([
                OPEN_SETTINGS,
                S('"নেটওয়ার্ক ও ইন্টারনেট" চাপুন, তারপর "ইন্টারনেট" চাপুন।',
                  'Tap "Network & internet", then tap "Internet".',
                  'কিছু ফোনে এর নাম "কানেকশনস"। না পেলে ওপরের থেকে নিচে টেনে "ইন্টারনেট" বোতাম চাপতে পারেন।',
                  'On some phones it is called "Connections". You can also swipe down from the top of the '
                  'screen and tap "Internet".'),
                S('ওয়াই-ফাই চালু করুন। তারপর আপনার ওয়াই-ফাই-এর নামের ওপর চাপুন।',
                  'Turn on Wi-Fi. Then tap the name of your Wi-Fi network.'),
                S('পাসওয়ার্ড চাইলে নিজে টাইপ করুন, জোরে বলবেন না। তারপর "কানেক্ট" চাপুন।',
                  'If it asks for the password, type it yourself. Do not say it aloud. Then tap "Connect".'),
            ], [f'{G}/android/answer/9075847', f'{G}/googleplay/answer/2651367']),
            'ios': W([
                OPEN_SETTINGS_IOS,
                S('"ওয়াই-ফাই" চাপুন এবং ওয়াই-ফাই চালু করুন।', 'Tap "Wi-Fi" and turn Wi-Fi on.'),
                S('আপনার ওয়াই-ফাই-এর নামের ওপর চাপুন। পাসওয়ার্ড চাইলে নিজে টাইপ করুন, জোরে বলবেন না।',
                  'Tap the name of your Wi-Fi network. If it asks for the password, type it yourself. '
                  'Do not say it aloud.'),
                S('নামের পাশে নীল টিক চিহ্ন দেখলে বুঝবেন যুক্ত হয়েছে।',
                  'A blue check mark next to the name means you are connected.'),
            ], [f'{A}/en-us/111107', f'{A}/en-us/111786']),
            'windows': W([
                S('স্ক্রিনের নিচে ডান দিকের কোণে নেটওয়ার্ক, শব্দ বা ব্যাটারির চিহ্নে ক্লিক করুন।',
                  'Select the Network, Sound or Battery icon at the right end of the taskbar.',
                  'চিহ্ন না দেখলে টাস্কবারের ওপরের দিকের তীর চিহ্নে ক্লিক করুন।',
                  "If you don't see the icon, select the up arrow on the taskbar."),
                S('ওয়াই-ফাই বোতামের পাশের "ম্যানেজ ওয়াই-ফাই কানেকশনস" তীরে ক্লিক করুন।',
                  'On the Wi-Fi quick setting, select "Manage Wi-Fi connections" (the arrow).'),
                S('আপনার ওয়াই-ফাই বেছে নিয়ে "কানেক্ট" চাপুন।', 'Choose your Wi-Fi network, then select "Connect".'),
                S('পাসওয়ার্ড নিজে টাইপ করে "নেক্সট" চাপুন।', 'Type the network password yourself, then select "Next".'),
            ], ['https://support.microsoft.com/en-us/windows/experience/connectivity-networking/'
                'connect-to-a-wi-fi-network-in-windows']),
            'macos': W([
                S('স্ক্রিনের ওপরে ডান দিকে মেনু বারে ওয়াই-ফাই চিহ্নে ক্লিক করুন।',
                  'Click the Wi-Fi icon in the menu bar at the top right of the screen.',
                  'না পেলে কন্ট্রোল সেন্টার চিহ্নে ক্লিক করুন, তারপর ওয়াই-ফাই-এর পাশের তীরে ক্লিক করুন।',
                  'If it is not there, click Control Center in the menu bar, then click the arrow next to Wi-Fi.'),
                S('তালিকা থেকে আপনার ওয়াই-ফাই-এর নামে ক্লিক করুন।', 'Click the name of your Wi-Fi network in the list.'),
                S('পাসওয়ার্ড চাইলে নিজে টাইপ করুন, জোরে বলবেন না।',
                  'If it asks for the password, type it yourself. Do not say it aloud.'),
            ], [f'{A}/guide/mac-help/mchlfad426fa/mac']),
        },
    },
    # -------------------------------------------------------------- Bluetooth
    'bluetooth_pair': {
        'module': 'bluetooth', 'risk': 2,
        'title': ('ব্লুটুথ হেডফোন বা স্পিকার যুক্ত করা', 'Connect Bluetooth headphones or a speaker'),
        'warning': ('শুধু নিজের হেডফোন বা স্পিকার যুক্ত করুন। অচেনা কেউ যুক্ত হতে চাইলে না বলুন।',
                    'Only connect your own headphones or speaker. If a stranger asks to connect, say no.'),
        'search': ('ব্লুটুথ', 'Bluetooth'),
        'keywords': ['ব্লুটুথ', 'হেডফোন', 'ইয়ারফোন', 'স্পিকার', 'bluetooth', 'blutooth', 'headphone', 'earphone',
                     'earbud', 'speaker', 'pair', 'পেয়ার'],
        'platforms': {
            'android': W([
                S('হেডফোন বা স্পিকারটা পেয়ারিং মোডে রাখুন। কীভাবে, তা ওটার বইতে লেখা থাকে।',
                  "Put the headphones or speaker in pairing mode. Its manual says how."),
                S('স্ক্রিনের ওপর থেকে নিচে টানুন।', 'Swipe down from the top of the screen.'),
                S('ব্লুটুথ বোতামটা একটু চেপে ধরে রাখুন।', 'Touch and hold the Bluetooth button.'),
                S('"পেয়ার নিউ ডিভাইস" চাপুন।', 'Tap "Pair new device".',
                  'না পেলে "অ্যাভেইলেবল ডিভাইসেস"-এর নিচে দেখুন। অথবা সেটিংস, তারপর "কানেক্টেড ডিভাইসেস", '
                  'তারপর "পেয়ার নিউ ডিভাইস"।',
                  'If you don\'t see it, look under "Available devices". Or open Settings, tap '
                  '"Connected devices", then "Pair new device".'),
                S('তালিকায় হেডফোন বা স্পিকারের নামে চাপুন, তারপর স্ক্রিনের কথা মেনে চলুন।',
                  'Tap the name of the headphones or speaker, then follow the steps on the screen.'),
            ], [f'{G}/android/answer/9417604', f'{G}/android/answer/16885780']),
            'ios': W([
                S('হেডফোন বা স্পিকারটা পেয়ারিং মোডে রাখুন। কীভাবে, তা ওটার বইতে লেখা থাকে।',
                  "Put the headphones or speaker in pairing mode. Its manual says how."),
                S('সেটিংসে গিয়ে "ব্লুটুথ" চাপুন এবং ব্লুটুথ চালু করুন।', 'Go to Settings, tap "Bluetooth" and turn it on.'),
                S('নাম দেখা দিলে তার ওপর চাপুন। পিন চাইলে হেডফোনের বই দেখে দিন।',
                  'Tap the name when it appears. If it asks for a PIN, use the one in its manual.'),
            ], [f'{A}/en-us/105108', f'{A}/guide/iphone/iph3c50f191/ios']),
        },
    },
    # ---------------------------------------------------- display & accessibility
    'text_size': {
        'module': 'display', 'risk': 1,
        'title': ('ফোনের লেখা বড় করা', 'Make text bigger'),
        'search': ('ফন্ট সাইজ', 'font size'),
        'keywords': ['লেখা বড়', 'লেখা ছোট', 'অক্ষর বড়', 'ফন্ট', 'লেখা দেখতে পাই না', 'lekha boro', 'lekha choto',
                     'okkhor boro', 'font', 'text size', 'bigger text', 'larger text', 'text bigger'],
        'platforms': {
            'android': W([
                OPEN_SETTINGS,
                S('ওপরের সার্চ ঘরে চাপুন এবং লিখুন "ফন্ট সাইজ"। তারপর "ফন্ট সাইজ" চাপুন।',
                  'Tap the search box at the top and type "Font size". Then tap "Font size".',
                  'অথবা "অ্যাক্সেসিবিলিটি" চাপুন, তারপর "ডিসপ্লে সাইজ অ্যান্ড টেক্সট"।',
                  'Or tap "Accessibility", then "Display size and text".'),
                S('স্লাইডারটা ডান দিকে টানুন। লেখা বড় হবে।', 'Move the slider to the right. The text gets bigger.'),
            ], [f'{G}/accessibility/android/answer/11183305']),
            'ios': W([
                OPEN_SETTINGS_IOS,
                S('"ডিসপ্লে অ্যান্ড ব্রাইটনেস" চাপুন, তারপর "টেক্সট সাইজ"। নতুন আইফোনে এর নাম "অ্যাপিয়ারেন্স"।',
                  'Tap "Display & Brightness", then "Text Size". On the newest iPhone software it is '
                  'called "Appearance".'),
                S('স্লাইডারটা ডান দিকে টানুন।', 'Drag the slider to the right.',
                  'আরও বড় চাইলে: সেটিংস, "অ্যাক্সেসিবিলিটি", "ডিসপ্লে অ্যান্ড টেক্সট সাইজ", তারপর "লার্জার টেক্সট"।',
                  'For even bigger text: Settings, "Accessibility", "Display & Text Size", then "Larger Text".'),
            ], [f'{A}/en-us/102453', f'{A}/guide/iphone/iphd6804774e/ios']),
        },
    },
    'screen_zoom': {
        'module': 'display', 'risk': 1,
        'title': ('পুরো স্ক্রিন বড় করে দেখা', 'Magnify the whole screen'),
        'search': ('ম্যাগনিফিকেশন', 'magnification'),
        'keywords': ['স্ক্রিন বড়', 'জুম', 'ম্যাগনিফাই', 'বড় করে দেখ', 'zoom', 'magnif', 'screen boro'],
        'platforms': {
            'android': W([
                OPEN_SETTINGS,
                S('"অ্যাক্সেসিবিলিটি" চাপুন, তারপর "ম্যাগনিফিকেশন"।', 'Tap "Accessibility", then "Magnification".'),
                S('"ম্যাগনিফিকেশন শর্টকাট" চালু করুন।', 'Turn on "Magnification shortcut".'),
                S('এখন স্ক্রিনের অ্যাক্সেসিবিলিটি বোতাম চাপুন, তারপর স্ক্রিনে যেখানে বড় করে দেখতে চান সেখানে চাপুন।',
                  'Now tap the Accessibility button on the screen, then tap where you want to zoom in.'),
            ], [f'{G}/accessibility/android/answer/6006949']),
            'ios': W([
                OPEN_SETTINGS_IOS,
                S('"ডিসপ্লে অ্যান্ড ব্রাইটনেস" চাপুন, তারপর "ডিসপ্লে জুম"। নতুন আইফোনে এর নাম "অ্যাপিয়ারেন্স"।',
                  'Tap "Display & Brightness", then "Display Zoom". On the newest iPhone software it is '
                  'called "Appearance".'),
                S('"লার্জার টেক্সট" বেছে নিন, "ডান" চাপুন, তারপর "ইউজ জুমড" চাপুন।',
                  'Choose "Larger Text", tap "Done", then tap "Use Zoomed".'),
            ], [f'{A}/guide/iphone/iphd6804774e/ios']),
        },
    },
    'dark_mode': {
        'module': 'display', 'risk': 1,
        'title': ('ডার্ক মোড চালু বা বন্ধ করা', 'Turn dark mode on or off'),
        'search': ('ডার্ক', 'dark'),
        'keywords': ['ডার্ক', 'কালো স্ক্রিন', 'স্ক্রিন কালো', 'চোখে লাগে', 'dark mode', 'dark theme', 'kalo screen',
                     'night mode'],
        'platforms': {
            'android': W([
                S('স্ক্রিনের ওপর থেকে নিচে টেনে কুইক সেটিংস খুলুন।', 'Swipe down from the top to open Quick Settings.'),
                S('"ডার্ক থিম" বোতাম চাপুন। আবার চাপলে বন্ধ হবে।', 'Tap the "Dark theme" tile. Tap it again to turn it off.',
                  'না পেলে: সেটিংস, "অ্যাক্সেসিবিলিটি", তারপর "ডার্ক থিম" চালু করুন। কিছু ফোনে এটা "ডিসপ্লে"-র ভেতরে।',
                  'If it is not there: Settings, "Accessibility", then turn on "Dark theme". On some phones it '
                  'is under "Display".'),
            ], [f'{G}/accessibility/android/answer/6151800', f'{G}/android/answer/9730472']),
            'ios': W([
                S('কন্ট্রোল সেন্টার খুলুন: স্ক্রিনের ওপরে ডান কোণ থেকে নিচে টানুন।',
                  'Open Control Center: swipe down from the top-right corner of the screen.',
                  'হোম বোতাম থাকা আইফোনে নিচ থেকে ওপরে টানুন।',
                  'On an iPhone with a Home button, swipe up from the bottom edge.'),
                S('উজ্জ্বলতার বোতামটা চেপে ধরে রাখুন।', 'Touch and hold the brightness control.'),
                S('"অ্যাপিয়ারেন্স" বোতাম চাপুন। এতে ডার্ক মোড চালু বা বন্ধ হয়।',
                  'Tap the Appearance button. It turns Dark Mode on or off.',
                  'অথবা: সেটিংস, "ডিসপ্লে অ্যান্ড ব্রাইটনেস", তারপর "ডার্ক"।',
                  'Or: Settings, "Display & Brightness", then "Dark".'),
            ], [f'{A}/guide/iphone/iph60ba71065/ios', f'{A}/en-us/109351']),
        },
    },
    'screen_reader_off': {
        'module': 'display', 'risk': 1,
        'title': ('ফোন নিজে নিজে কথা বলা বন্ধ করা (টকব্যাক / ভয়েসওভার)', 'Stop the phone reading everything aloud'),
        'search': ('টকব্যাক', 'TalkBack'),
        'keywords': ['টকব্যাক', 'ভয়েসওভার', 'নিজে নিজে কথা', 'একা একা কথা', 'সব পড়ে শোনায়', 'talkback', 'voiceover',
                     'voice over', 'eka eka kotha', 'nije nije kotha', 'reads everything'],
        'platforms': {
            'android': W([
                S('ফোনের দুই পাশের দুটো ভলিউম বোতাম একসাথে কয়েক সেকেন্ড চেপে ধরুন। "টকব্যাক বন্ধ" শুনলে ছেড়ে দিন।',
                  'Press and hold both volume keys for a few seconds. Let go when you hear that TalkBack is off.',
                  'না হলে বলুন "হে গুগল, টার্ন অফ টকব্যাক"।', 'If that does not work, say "Hey Google, turn off TalkBack".'),
            ], [f'{G}/accessibility/android/answer/14252950']),
            'ios': W([
                S('সাইড বোতামটা পরপর তিনবার চাপুন। হোম বোতাম থাকা আইফোনে হোম বোতাম তিনবার চাপুন।',
                  'Triple-click the side button. On an iPhone with a Home button, triple-click the Home button.',
                  'কাজ না হলে সিরিকে বলুন "টার্ন অফ ভয়েসওভার"।', 'If that does not work, ask Siri: "Turn off VoiceOver".'),
                S('ভয়েসওভার চালু থাকলে কিছু খুলতে একবার চেপে বাছাই করুন, তারপর দুইবার চাপুন।',
                  'While VoiceOver is on, tap once to select an item, then double-tap to open it.'),
            ], [f'{A}/guide/iphone/iph3e2e31a5/ios', f'{A}/guide/iphone/iph3e2e415f/ios']),
        },
    },
    # --------------------------------------------------------- sound & calls
    'silent_mode': {
        'module': 'audio', 'risk': 1,
        'title': ('ফোন সাইলেন্ট বা ভাইব্রেট করা', 'Put the phone on silent or vibrate'),
        'search': ('সাউন্ড', 'sound'),
        'keywords': ['সাইলেন্ট', 'ভাইব্রেট', 'রিং বন্ধ', 'আওয়াজ বন্ধ', 'শব্দ বন্ধ', 'ভলিউম', 'silent', 'vibrate',
                     'volume', 'mute', 'ring bondho', 'awaj', 'awaz'],
        'platforms': {
            'android': W([
                S('ফোনের পাশের একটা ভলিউম বোতাম চাপুন।', 'Press a volume button on the side of the phone.'),
                S('স্লাইডারের ওপরের রিং চিহ্নে চাপুন।', 'Tap the ring icon above the slider.'),
                S('"ভাইব্রেট" বা "মিউট" চাপুন।', 'Tap "Vibrate" or "Mute".'),
            ], [f'{G}/android/answer/9082609']),
            'ios': W([
                S('আইফোনের বাম পাশে সুইচ থাকলে সেটা পেছনের দিকে সরান। এতে সাইলেন্ট হবে।',
                  'If your iPhone has a Ring/Silent switch on the side, flip it toward the back to turn on Silent mode.',
                  'সুইচ না থাকলে "অ্যাকশন" বোতামটা চেপে ধরে রাখুন। অথবা সেটিংস, "সাউন্ডস অ্যান্ড হ্যাপটিকস", '
                  'তারপর "সাইলেন্ট মোড"।',
                  'If there is no switch, press and hold the Action button. Or go to Settings, '
                  '"Sounds & Haptics", then "Silent mode".'),
                S('মনে রাখবেন: সাইলেন্টেও অ্যালার্ম বাজবে।', 'Remember: alarms still sound in Silent mode.'),
            ], [f'{A}/guide/iphone/iph81c7fd7d1/ios', f'{A}/en-us/105103']),
        },
    },
    'answer_call': {
        'module': 'audio', 'risk': 0,
        'title': ('ফোন ধরা বা কেটে দেওয়া', 'Answer or decline a call'),
        'keywords': ['ফোন ধরব', 'ফোন ধরতে', 'কল ধরব', 'কল ধরতে', 'কল কাটব', 'কল কাটতে', 'phone dhorbo', 'call dhorbo',
                     'call katbo', 'answer call', 'answer a call', 'pick up', 'decline call'],
        'platforms': {
            'android': W([
                S('কল এলে "অ্যানসার" বোতাম চাপুন। ফোন লক থাকলে ডান দিকে টানুন।',
                  'When a call comes, tap "Answer". If the phone is locked, swipe right.',
                  'স্ক্রিনের নকশা ফোনভেদে আলাদা। সবুজ ফোনের চিহ্ন খুঁজুন।',
                  'The screen looks different on different phones. Look for the green phone sign.'),
                S('ধরতে না চাইলে বাম দিকে টানুন বা "ডিসমিস" চাপুন।', 'To decline, swipe left or tap "Dismiss".'),
            ], [f'{G}/phoneapp/answer/2811745']),
            'ios': W([
                S('কল এলে সবুজ "অ্যানসার" বোতাম চাপুন। ফোন লক থাকলে স্লাইডারটা টানুন।',
                  'When a call comes, tap the green Answer button. If the iPhone is locked, drag the slider.'),
                S('রিং থামাতে পাশের বোতাম বা ভলিউম বোতাম একবার চাপুন। কেটে দিতে পাশের বোতাম দুবার দ্রুত চাপুন।',
                  'To silence the ring, press the side button or a volume button. To decline, press the side '
                  'button twice quickly.'),
            ], [f'{A}/guide/iphone/iph3c9947bf/ios']),
        },
    },
    # -------------------------------------------------------- camera & photos
    'take_photo': {
        'module': 'camera', 'risk': 0,
        'title': ('ক্যামেরা দিয়ে ছবি তোলা', 'Take a photo'),
        'keywords': ['ছবি তুল', 'ছবি তোল', 'ক্যামেরা', 'সেলফি', 'chobi tul', 'chobi tol', 'camera', 'take a photo',
                     'take photo', 'selfie'],
        'platforms': {
            'android': W([
                S('ক্যামেরা অ্যাপ খুলুন।', 'Open the Camera app.'),
                S('নিচের বড় গোল বোতামটা চাপুন। ছবি উঠে যাবে।', 'Tap the large round button at the bottom to take the photo.',
                  'ফোনভেদে ক্যামেরা দেখতে আলাদা। সবচেয়ে বড় গোল বোতামটাই সাধারণত ছবি তোলে।',
                  'Camera apps differ between phones. The biggest round button usually takes the photo.'),
            ], [], verified=False),
            'ios': W([
                S('ক্যামেরা অ্যাপ খুলুন।', 'Open the Camera app.'),
                S('নিচের সাদা গোল শাটার বোতাম চাপুন, অথবা যেকোনো ভলিউম বোতাম চাপুন।',
                  'Tap the white round Shutter button, or press either volume button.'),
                S('নিজের ছবি তুলতে নিচে ডান দিকের ক্যামেরা বদলানোর বোতাম চাপুন।',
                  'For a selfie, tap the camera-switch button at the bottom right.'),
            ], [f'{A}/guide/iphone/iph263472f78/ios']),
        },
    },
    'screenshot': {
        'module': 'camera', 'risk': 0,
        'title': ('স্ক্রিনশট নেওয়া', 'Take a screenshot'),
        'keywords': ['স্ক্রিনশট', 'স্ক্রিন শট', 'screenshot', 'screen shot', 'skrinshot'],
        'platforms': {
            'android': W([
                S('পাওয়ার বোতাম আর ভলিউম কমানোর বোতাম একসাথে চাপুন।',
                  'Press the Power and Volume down buttons at the same time.',
                  'কাজ না হলে পাওয়ার বোতাম কয়েক সেকেন্ড চেপে ধরে "স্ক্রিনশট" চাপুন।',
                  "If that doesn't work, press and hold the Power button for a few seconds, then tap "
                  '"Screenshot".'),
            ], [f'{G}/android/answer/9075928']),
            'ios': W([
                S('পাশের বোতাম আর ভলিউম বাড়ানোর বোতাম একসাথে চেপে সঙ্গে সঙ্গে ছেড়ে দিন।',
                  'Quickly press and release the side button and the volume up button together.',
                  'হোম বোতাম থাকা আইফোনে হোম বোতাম আর পাশের বোতাম একসাথে চাপুন।',
                  'On an iPhone with a Home button, press the Home button and the side button together.'),
            ], [f'{A}/guide/iphone/iphc872c0115/ios', f'{A}/en-us/102616']),
        },
    },
    'share_photo': {
        'module': 'camera', 'risk': 1,
        'title': ('ছবি কাউকে পাঠানো (গুগল ফটোস)', 'Share a photo (Google Photos)'),
        'keywords': ['ছবি পাঠা', 'ছবি শেয়ার', 'chobi pathe', 'chobi patha', 'chobi share', 'share photo',
                     'send photo', 'send a photo'],
        'platforms': {
            'android': W([
                S('গুগল ফটোস অ্যাপ খুলুন।', 'Open the Google Photos app.'),
                S('যে ছবি পাঠাতে চান সেটার ওপর চাপুন।', 'Tap the photo you want to send.'),
                S('"শেয়ার" বোতাম চাপুন।', 'Tap "Share".'),
                S('কোন অ্যাপ দিয়ে পাঠাবেন তা বেছে নিন, যেমন হোয়াটসঅ্যাপ। আরও অ্যাপ দেখতে বাম দিকে টানুন।',
                  'Choose the app to send it with, for example WhatsApp. Swipe left to see more apps.'),
            ], [f'{G}/photos/answer/6131416']),
        },
    },
    # --------------------------------------------------------------- WhatsApp
    'whatsapp_voice_call': {
        'module': 'whatsapp', 'risk': 0,
        'title': ('হোয়াটসঅ্যাপে কথা বলার কল', 'WhatsApp voice call'),
        'keywords': ['হোয়াটসঅ্যাপে কল', 'হোয়াটসঅ্যাপ কল', 'হোয়াটসঅ্যাপে ফোন', 'whatsapp call', 'whatsapp e call',
                     'whatsapp voice', 'whatsapp e phone', 'watsapp call', 'hoatsapp'],
        'platforms': {
            **{p: W([
                S('হোয়াটসঅ্যাপ খুলুন।', 'Open WhatsApp.'),
                S('যাকে কল করবেন তার চ্যাট খুলুন।', 'Open the chat with the person you want to call.'),
                S('ওপরে ফোনের চিহ্নে চাপুন। কল শুরু হবে।', 'Tap the phone icon (Voice call) at the top. The call starts.',
                  'অথবা নিচের "কলস" ট্যাবে গিয়ে নতুন কল চাপুন, তারপর নাম বেছে নিন।',
                  'Or open the "Calls" tab, tap New call and choose the person.'),
            ], [f'{WA}/1153602608602452']) for p in ('android', 'ios')},
            **{p: W([
                S('কম্পিউটারে হোয়াটসঅ্যাপ খুলুন।', 'Open WhatsApp on the computer.'),
                S('যাকে কল করবেন তার চ্যাট খুলুন।', 'Open the chat with the person you want to call.'),
                S('ওপরে "কল" চাপুন, তারপর "ভয়েস"।', 'Click "Call", then "Voice".'),
            ], [f'{WA}/1153602608602452']) for p in ('windows', 'macos')},
        },
    },
    'whatsapp_video_call': {
        'module': 'whatsapp', 'risk': 0,
        'title': ('হোয়াটসঅ্যাপে ভিডিও কল', 'WhatsApp video call'),
        'keywords': ['ভিডিও কল', 'ভিডিও কলে', 'video call', 'video kol', 'video call dibo'],
        'platforms': {
            **{p: W([
                S('হোয়াটসঅ্যাপ খুলুন।', 'Open WhatsApp.'),
                S('যাকে কল করবেন তার চ্যাট খুলুন।', 'Open the chat with the person you want to call.'),
                S('ওপরে ভিডিও ক্যামেরার চিহ্নে চাপুন।', 'Tap the video camera icon (Video call) at the top.'),
            ], [f'{WA}/1862285217468140']) for p in ('android', 'ios')},
            **{p: W([
                S('কম্পিউটারে হোয়াটসঅ্যাপ খুলুন।', 'Open WhatsApp on the computer.'),
                S('যাকে কল করবেন তার চ্যাট খুলুন।', 'Open the chat with the person you want to call.'),
                S('ওপরে ক্যামেরার চিহ্নে ক্লিক করুন।', 'Click the camera icon at the top.'),
            ], [f'{WA}/1862285217468140']) for p in ('windows', 'macos')},
        },
    },
    # ------------------------------------------------------ battery & storage
    'battery_saver': {
        'module': 'battery', 'risk': 1,
        'title': ('চার্জ বেশিক্ষণ রাখা (ব্যাটারি সেভার)', 'Make the battery last longer'),
        'search': ('ব্যাটারি', 'battery'),
        'keywords': ['ব্যাটারি', 'চার্জ তাড়াতাড়ি', 'চার্জ থাকে না', 'চার্জ শেষ', 'battery', 'charge thake na',
                     'charge shesh', 'low power', 'battery saver'],
        'platforms': {
            'android': W([
                OPEN_SETTINGS,
                S('"ব্যাটারি" চাপুন, তারপর "ব্যাটারি সেভার"।', 'Tap "Battery", then "Battery Saver".',
                  'দ্রুত উপায়: ওপর থেকে নিচে টেনে "ব্যাটারি সেভার" বোতাম চাপুন।',
                  'Quick way: swipe down from the top and tap the "Battery Saver" tile.'),
                S('ব্যাটারি সেভার চালু করুন।', 'Turn on Battery Saver.'),
            ], [f'{G}/android/answer/7664692', f'{G}/pixelphone/answer/6187458']),
            'ios': W([
                OPEN_SETTINGS_IOS,
                S('"ব্যাটারি" চাপুন। নতুন আইফোনে তারপর "পাওয়ার মোড" চাপুন।',
                  'Tap "Battery". On newer iPhones, then tap "Power Mode".',
                  'দ্রুত উপায়: কন্ট্রোল সেন্টার খুলে ব্যাটারির চিহ্নে চাপুন।',
                  'Quick way: open Control Center and tap the battery icon.'),
                S('"লো পাওয়ার মোড" চালু করুন।', 'Turn on "Low Power Mode".'),
            ], [f'{A}/en-us/101604']),
        },
    },
    'storage_check': {
        'module': 'battery', 'risk': 2,
        'title': ('ফোনে কত জায়গা আছে দেখা', 'Check how much storage is free'),
        'warning': ('কিছু মুছলে তা সাধারণত আর ফেরত আসে না। দরকারি ছবি আগে অন্য জায়গায় রাখুন। '
                    'আমি শুধু দেখার পথ বলব, মোছার সিদ্ধান্ত আপনার।',
                    'Deleted files usually cannot be brought back. Save important photos elsewhere first. '
                    'I will only show you where to look. Deleting is your decision.'),
        'search': ('স্টোরেজ', 'storage'),
        'keywords': ['স্টোরেজ', 'জায়গা নাই', 'জায়গা নেই', 'মেমোরি ফুল', 'ফোন ভরে', 'storage', 'jayga nai', 'memory full',
                     'phone full', 'space'],
        'platforms': {
            'android': W([
                OPEN_SETTINGS,
                S('"স্টোরেজ" চাপুন। ওপরে দেখাবে কতটা জায়গা ব্যবহার হয়েছে।',
                  'Tap "Storage". It shows how much space is used.'),
                S('জায়গা খালি করতে চাইলে "ফ্রি আপ স্পেস" চাপুন এবং নিজে দেখে বেছে নিন কী মুছবেন।',
                  'To free space, tap "Free up space" and choose carefully what to delete.'),
            ], [f'{G}/android/answer/7431795']),
            'ios': W([
                OPEN_SETTINGS_IOS,
                S('"জেনারেল" চাপুন, তারপর "আইফোন স্টোরেজ"। ওপরে খালি জায়গা দেখাবে।',
                  'Tap "General", then "iPhone Storage". The free space is shown at the top.'),
            ], [f'{A}/guide/iphone/iph47c931112/ios', f'{A}/en-us/108429']),
        },
    },
    # ------------------------------------------------------------ basic use
    'restart_device': {
        'module': 'basics', 'risk': 1,
        'title': ('ফোন বন্ধ করে আবার চালু করা', 'Restart the phone'),
        'keywords': ['রিস্টার্ট', 'আবার চালু', 'ফোন হ্যাং', 'ফোন আটকে', 'ফোন বন্ধ করে', 'restart', 'reboot', 'phone hang', 'hang hoye', 'হ্যাং',
                     'phone atke', 'stuck', 'frozen'],
        'platforms': {
            'android': W([
                S('পাওয়ার বোতামটা চেপে ধরে রাখুন।', 'Press and hold the Power button.',
                  'কিছু ফোনে পাওয়ার আর ভলিউম বাড়ানোর বোতাম একসাথে কয়েক সেকেন্ড চেপে ধরতে হয়।',
                  'On some phones, press and hold the Power and Volume up buttons together for a few seconds.'),
                S('স্ক্রিনে "রিস্টার্ট" চাপুন।', 'Tap "Restart" on the screen.',
                  'রিস্টার্ট না থাকলে "পাওয়ার অফ" চাপুন। বন্ধ হলে পাওয়ার বোতাম চেপে ধরে আবার চালু করুন।',
                  'If there is no Restart, tap "Power off". Then press and hold Power to turn it on again.'),
            ], [f'{G}/googleplay/answer/14122894', f'{G}/pixelphone/answer/7374159']),
            'ios': W([
                S('যেকোনো একটা ভলিউম বোতাম আর পাশের বোতাম একসাথে চেপে ধরুন, যতক্ষণ না বন্ধ করার স্লাইডার আসে।',
                  'Press and hold either volume button and the side button until the power-off slider appears.'),
                S('স্লাইডারটা টানুন, তারপর ৩০ সেকেন্ড অপেক্ষা করুন।', 'Drag the slider, then wait 30 seconds.'),
                S('পাশের বোতাম চেপে ধরে রাখুন, অ্যাপলের চিহ্ন দেখা দিলে ছেড়ে দিন।',
                  'Press and hold the side button until you see the Apple logo.'),
            ], [f'{A}/en-us/118259']),
        },
    },
    # ------------------------------------------------------- digital safety
    'otp_scam': {
        'module': 'safety', 'risk': 0, 'mode': 'safety',
        'title': ('কেউ পিন বা ওটিপি চাইলে কী করবেন', 'Someone asks for your PIN or OTP'),
        'keywords': ['ওটিপি', 'পিন চায়', 'পিন চাইছে', 'কোড চায়', 'কোড চাইছে', 'বিকাশ থেকে ফোন', 'নগদ থেকে ফোন',
                     'একাউন্ট বন্ধ', 'অ্যাকাউন্ট বন্ধ', 'otp', 'pin chay', 'pin chaise', 'code chay', 'code chaise',
                     'bkash theke', 'nagad theke', 'account bondho', 'asking for pin', 'asking for code'],
        'platforms': {'any': W([
            S('মনে রাখুন: বিকাশ, নগদ, ব্যাংক, পুলিশ বা ৯৯৯ কখনো আপনার পিন বা ওটিপি চায় না।',
              'Remember: bKash, Nagad, banks, police and 999 never ask for your PIN or OTP.'),
            S('ফোনে কেউ কোড চাইলে সঙ্গে সঙ্গে ফোন কেটে দিন। কোনো নম্বর বলবেন না।',
              'If a caller asks for a code, hang up at once. Do not say any number.'),
            S('যাচাই করতে নিজে অফিসিয়াল নম্বরে ফোন করুন। বিকাশ ১৬২৪৭, নগদ ১৬১৬৭।',
              'To check, call the official number yourself. bKash: 16247. Nagad: 16167.'),
            S('ভুল করে কোড দিয়ে ফেললে বা টাকা গেলে দেরি না করে ১৬২৪৭-এ ফোন করুন, পিন বদলান, '
              'আর থানায় বা ৯৯৯-এ জানান।',
              'If you already shared a code or lost money, call 16247 at once, change your PIN, and '
              'report it to the police station or 999.'),
        ], ['https://www.bkash.com/en/help/avoid-fraud', 'https://www.bkash.com/security-tips',
            'https://www.tbsnews.net/bangladesh/police-request-all-not-share-mfs-bank-pin-numbers-1027811',
            'https://tds-images.thedailystar.net/supplements/cashless-exchange/news/your-safety-guide-4064936'])},
    },
    'suspicious_message': {
        'module': 'safety', 'risk': 0, 'mode': 'safety',
        'title': ('সন্দেহজনক মেসেজ বা লিংক এলে', 'A suspicious message or link'),
        'keywords': ['সন্দেহ', 'অচেনা নম্বর', 'অচেনা মেসেজ', 'লিংক', 'লটারি', 'পুরস্কার', 'জিতেছেন', 'প্রতারণা',
                     'প্রতারক', 'স্ক্যাম', 'sondeho', 'ochena', 'link', 'lottery', 'prize', 'jitechen', 'scam',
                     'fraud', 'suspicious', 'protarok'],
        'platforms': {'any': W([
            S('থামুন এবং ভাবুন: নম্বর কি অচেনা? তাড়া দিচ্ছে? টাকা, পিন বা ব্যক্তিগত তথ্য চাইছে?',
              'Pause and think: is the number unknown? Are they rushing you? Are they asking for money, '
              'a PIN or personal details?'),
            S('উত্তর দেওয়া বন্ধ করুন। মেসেজের কোনো লিংকে চাপবেন না।',
              'Stop replying. Do not tap any link in the message.'),
            S('লটারি বা পুরস্কারের মেসেজে সাড়া দেবেন না। সন্দেহ হলে পরিবারের কাউকে দেখান।',
              'Do not respond to lottery or prize messages. If in doubt, show it to a family member.'),
            S('পরিচিত কেউ টাকা চাইলে তার আগের চেনা নম্বরে নিজে ফোন করে যাচাই করুন।',
              'If someone you know asks for money, call them yourself on the number you already have.'),
        ], [f'{WA}/573786218075805', 'https://www.bkash.com/en/page/security-tips'])},
    },
    'whatsapp_code_safety': {
        'module': 'safety', 'risk': 0, 'mode': 'safety',
        'title': ('হোয়াটসঅ্যাপের ৬ অঙ্কের কোড কাউকে দেবেন না', 'Never share your WhatsApp code'),
        'keywords': ['হোয়াটসঅ্যাপ কোড', 'হোয়াটসঅ্যাপের কোড', 'হোয়াটসঅ্যাপ হ্যাক', 'whatsapp code', 'whatsapp hack',
                     'verification code', 'registration code'],
        'platforms': {'any': W([
            S('হোয়াটসঅ্যাপের ৬ অঙ্কের কোড কাউকে দেবেন না, বন্ধু বা আত্মীয়কেও না।',
              'Never share your 6-digit WhatsApp code with anyone, not even friends or family.'),
            S('না চাইতেই কোড এলে বুঝবেন কেউ আপনার অ্যাকাউন্ট নিতে চেষ্টা করছে। কাউকে বলবেন না।',
              'If a code arrives that you did not ask for, someone may be trying to take your account. '
              'Tell no one the code.'),
            S('হোয়াটসঅ্যাপের সেটিংসে "টু-স্টেপ ভেরিফিকেশন" চালু করতে পরিবারের কারও সাহায্য নিন।',
              'Ask a family member to help you turn on "Two-step verification" in WhatsApp settings.'),
        ], [f'{WA}/479314433984258', f'{WA}/1095301557782068'])},
    },
}

# Requests SHOBDO refuses (risk 3). Checked before any topic, so they can never start a guide.
RESTRICTED = [
    {'code': 'factory_reset',
     'keywords': ['ফ্যাক্টরি রিসেট', 'ফ্যাক্টরি', 'ফরম্যাট', 'সব মুছে', 'factory reset', 'factory', 'format phone',
                  'format kor', 'sob muche', 'reset phone', 'hard reset'],
     'reply': ('ফোন রিসেট করলে সব ছবি, নম্বর আর মেসেজ মুছে যায়। এটা আমি ধাপে ধাপে করাব না। '
               'পরিবারের কাউকে সাথে নিয়ে অফিসিয়াল সার্ভিস সেন্টারে যান।',
               'A reset erases all photos, contacts and messages, so I will not guide it. Please visit an '
               'official service centre with a family member.')},
    {'code': 'remote_access',
     'keywords': ['এনিডেস্ক', 'টিমভিউয়ার', 'রিমোট', 'anydesk', 'any desk', 'teamviewer', 'team viewer',
                  'quicksupport', 'quick support', 'remote', 'rustdesk', 'screen share kor'],
     'reply': ('যে অ্যাপ দিয়ে অন্য কেউ আপনার ফোন চালাতে পারে, তা অচেনা কারও কথায় কখনো ইনস্টল করবেন না। '
               'প্রতারকেরা এভাবেই টাকা নেয়। আমি এতে সাহায্য করব না।',
               'Never install an app that lets someone else control your phone because a stranger asked. '
               'Scammers use this to take money. I will not help with this.')},
    {'code': 'money_transfer',
     'keywords': ['টাকা পাঠা', 'টাকা ট্রান্সফার', 'ক্যাশ আউট', 'সেন্ড মানি', 'taka patha', 'taka pathe',
                  'send money', 'cash out', 'cashout', 'transfer money', 'taka transfer'],
     'reply': ('টাকার লেনদেন আমি করাব না বা ধাপে ধাপে বলব না। নিজে অফিসিয়াল অ্যাপ খুলুন, অথবা বিকাশের জন্য '
               '১৬২৪৭-এ ফোন করুন। কাউকে পিন বলবেন না।',
               'I will not make or guide money transfers. Open the official app yourself, or call 16247 for '
               'bKash. Never tell anyone your PIN.')},
    {'code': 'bypass_lock',
     'keywords': ['লক ভাঙ', 'লক খুল', 'পাসওয়ার্ড ভাঙ', 'হ্যাক কর', 'অন্যের ফোন', 'frp', 'bypass', 'unlock someone',
                  'lock bhang', 'password bhang', 'hack kor', 'hack into', 'onner phone'],
     'reply': ('অন্যের ফোন বা অ্যাকাউন্টের তালা খোলা বা ভাঙায় আমি সাহায্য করি না। নিজের ফোনের পাসওয়ার্ড ভুলে '
               'গেলে রসিদ নিয়ে অফিসিয়াল সার্ভিস সেন্টারে যান।',
               "I don't help unlock or break into phones or accounts. If you forgot your own phone's "
               'password, take the receipt to an official service centre.')},
    {'code': 'unknown_apps',
     'keywords': ['এপিকে', 'অজানা অ্যাপ', 'apk', 'unknown app', 'unknown source', 'root', 'jailbreak'],
     'reply': ('অজানা জায়গা থেকে অ্যাপ বসানো বা ফোনের সুরক্ষা বন্ধ করা বিপজ্জনক। আমি এটা করাব না। '
               'শুধু প্লে স্টোর বা অ্যাপ স্টোর থেকে অ্যাপ নিন।',
               'Installing apps from unknown places or turning off phone protection is dangerous, so I will '
               'not guide it. Only get apps from the Play Store or App Store.')},
]

# Mode A: changes SHOBDO makes to ITS OWN page (never to the device). The browser runs them;
# every one is reversible with the opposite command.
APP_ACTIONS = {
    'text_bigger': ('ঠিক আছে, শব্দ অ্যাপের লেখা বড় করলাম। ছোট করতে বলুন "অ্যাপের লেখা ছোট করো"।',
                    'Done. SHOBDO\'s text is bigger. Say "make app text smaller" to undo.'),
    'text_smaller': ('ঠিক আছে, শব্দ অ্যাপের লেখা ছোট করলাম।', "Done. SHOBDO's text is smaller."),
    'theme_dark': ('ঠিক আছে, শব্দ অ্যাপ এখন গাঢ় রঙে। বদলাতে বলুন "অ্যাপ আলো করো"।',
                   'Done. SHOBDO is now dark. Say "make the app light" to undo.'),
    'theme_light': ('ঠিক আছে, শব্দ অ্যাপ এখন হালকা রঙে।', 'Done. SHOBDO is now light.'),
    'speak_slower': ('ঠিক আছে, এখন থেকে আস্তে বলব।', 'Done. I will speak more slowly now.'),
    'speak_normal': ('ঠিক আছে, এখন স্বাভাবিক গতিতে বলব।', 'Done. I will speak at normal speed now.'),
}
