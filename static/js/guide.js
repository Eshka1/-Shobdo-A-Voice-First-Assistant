// SHOBDO Digital Guide (প্রযুক্তি সহায়ক) - Eleen. Loaded after app.js and extras.js.
// The server decides every step; this file only shows it, speaks it and sends button presses.
// It never changes the user's device. The only things it changes are SHOBDO's own page
// (text size, colours, speech speed), and only from the allowlist in APP_ACTIONS below.
(function () {
    const L = (bn, en) => (currentLang === "bn" ? bn : en);
    const ACTIVE = ["ask_platform", "guiding", "paused"];
    const PLATFORMS = [["android", "অ্যান্ড্রয়েড ফোন", "Android phone"], ["ios", "আইফোন", "iPhone"],
        ["windows", "উইন্ডোজ কম্পিউটার", "Windows computer"], ["macos", "ম্যাক", "Mac"]];
    const EMERGENCY = /বাঁচাও|জরুরি|ইমার্জেন্সি|emergency|ambulance|অ্যাম্বুলেন্স|৯৯৯|999/i;
    let topics = [], keywords = [], state = "idle", openModule = null;

    // ---------------------------------------------------------------- the panel
    function el(tag, cls, bn, en) {
        const e = document.createElement(tag);
        if (cls) e.className = cls;
        if (en !== undefined) { e.dataset.textBn = bn; e.dataset.textEn = en; e.textContent = L(bn, en); }
        return e;
    }
    function btn(bn, en, onClick, cls) {
        const b = el("button", "btn action-btn guide-btn" + (cls ? " " + cls : ""), bn, en);
        b.type = "button";
        b.addEventListener("click", onClick);
        return b;
    }

    const panel = el("section", "container mb-5 guide-panel");
    panel.setAttribute("aria-labelledby", "guide-heading");
    const card = el("div", "neu-card mx-auto guide-card");
    const heading = el("h2", "h3 text-center", "প্রযুক্তি সহায়ক", "Digital Guide");
    heading.id = "guide-heading";
    const intro = el("p", "fs-5 text-center", "ফোন বা কম্পিউটারের কোনো কাজ শিখতে নিচে চাপুন, অথবা বলুন যেমন \"ওয়াই-ফাই চালু করব কীভাবে\"।",
        "Tap a topic below, or say something like \"how do I turn on Wi-Fi\".");
    const note = el("p", "guide-note text-center", "আমি শুধু ধাপ বলে দিই। আপনার ফোনে কিছু নিজে থেকে বদলাই না।",
        "I only tell you the steps. I never change anything on your device by myself.");
    const menu = el("div", "guide-menu");
    const platformBox = el("div", "guide-platforms d-none");
    const stepBox = el("div", "guide-step d-none");
    stepBox.setAttribute("aria-live", "polite");
    stepBox.tabIndex = -1;
    const stepTitle = el("h3", "h4 guide-title");
    const stepCount = el("p", "guide-count");
    const stepText = el("p", "guide-text");
    const stepMeta = el("p", "guide-meta");
    const sources = el("details", "guide-sources d-none");
    stepBox.append(stepTitle, stepCount, stepText, stepMeta, sources);
    const controls = el("div", "guide-controls d-none");
    card.append(heading, intro, note, menu, platformBox, stepBox, controls);
    panel.append(card);
    (document.querySelector("main") || document.body).append(panel);

    // ----------------------------------------------------------------- actions
    async function act(action, extra) {
        const res = await api("/api/guide", "POST", { action: action, ...(extra || {}) });
        const d = res.data || {};
        const reply = L(d.message_bn || d.speak_bn || "", d.message_en || d.speak_en || "");
        if (!res.ok) { statusEl.textContent = L("গাইড এখন চালানো যাচ্ছে না।", "The guide is not available right now."); return; }
        statusEl.textContent = reply;
        speak(reply);
    }
    function start(topicId) { act("start", savedPlatform() ? { topic: topicId, platform: savedPlatform() } : { topic: topicId }); }

    const pauseBtn = btn("একটু থামুন", "Pause", () => act(state === "paused" ? "resume" : "pause"));
    controls.append(
        btn("হয়েছে, পরের ধাপ", "Done, next step", () => act("next"), "guide-primary"),
        btn("আবার বলুন", "Repeat", () => act("repeat")),
        btn("আগের ধাপ", "Previous step", () => act("back")),
        btn("আস্তে বলুন", "Say it slower", () => act("slower")),
        btn("খুঁজে পাচ্ছি না", "I can't find it", () => act("not_found")),
        btn("অন্যভাবে বলুন", "Another way", () => act("alt")),
        btn("আমার যন্ত্র আলাদা", "My device is different", () => showPlatforms(true)),
        pauseBtn,
        btn("সমস্যা মিটে গেছে", "Problem solved", () => act("done")),
        btn("থামুন", "Stop guide", () => act("stop"), "action-cancel"));

    function showPlatforms(show) {
        platformBox.classList.toggle("d-none", !show);
        if (show) platformBox.querySelector("button").focus();
    }
    platformBox.append(el("p", "fs-5", "আপনার যন্ত্র কোনটা?", "Which device are you using?"));
    PLATFORMS.forEach(([id, bn, en]) => platformBox.append(btn(bn, en, () => {
        try { localStorage.setItem("shobdo-guide-platform", id); } catch (e) { /* private mode */ }
        showPlatforms(false);
        act("platform", { platform: id });
    })));

    // -------------------------------------------------------------- the topics
    function renderMenu() {
        menu.replaceChildren();
        const modules = [];
        topics.forEach((t) => { if (!modules.some((m) => m.id === t.module)) modules.push({ id: t.module, bn: t.module_bn, en: t.module_en }); });
        modules.forEach((m) => {
            const b = btn(m.bn, m.en, () => { openModule = openModule === m.id ? null : m.id; renderMenu(); },
                topics.some((t) => t.module === m.id && t.mode === "safety") ? "guide-safety" : "");
            b.setAttribute("aria-expanded", openModule === m.id ? "true" : "false");
            menu.append(b);
            if (openModule === m.id) {
                const list = el("div", "guide-topics");
                topics.filter((t) => t.module === m.id).forEach((t) => list.append(btn(t.title_bn, t.title_en, () => start(t.id))));
                menu.append(list);
            }
        });
    }

    // ------------------------------------------------------------- the replies
    function render(d) {
        const g = d.guide;
        state = g.state || "idle";
        const running = ACTIVE.includes(state);
        controls.classList.toggle("d-none", !(state === "guiding" || state === "paused"));
        showPlatforms(state === "ask_platform");
        stepBox.classList.toggle("d-none", state === "idle");      // nothing running: nothing to show
        stepBox.classList.toggle("guide-refused", state === "refused" || g.mode === "safety");
        pauseBtn.dataset.textBn = state === "paused" ? "আবার শুরু" : "একটু থামুন";
        pauseBtn.dataset.textEn = state === "paused" ? "Continue" : "Pause";
        pauseBtn.textContent = L(pauseBtn.dataset.textBn, pauseBtn.dataset.textEn);

        stepTitle.dataset.textBn = g.title_bn || ""; stepTitle.dataset.textEn = g.title_en || "";
        stepTitle.textContent = L(g.title_bn || "", g.title_en || "");
        if (g.step && running) {
            stepCount.dataset.textBn = "ধাপ " + toBn(g.step) + " / " + toBn(g.total);
            stepCount.dataset.textEn = "Step " + g.step + " of " + g.total;
            stepText.dataset.textBn = g.text_bn; stepText.dataset.textEn = g.text_en;
            stepMeta.dataset.textBn = g.verified ? "অফিসিয়াল সাহায্য পাতা দেখে যাচাই: " + g.verified : "সাধারণ নির্দেশনা: আপনার স্ক্রিন আলাদা হতে পারে।";
            stepMeta.dataset.textEn = g.verified ? "Checked against official help pages on " + g.verified : "General guidance: your screen may look different.";
        } else {
            stepCount.dataset.textBn = stepCount.dataset.textEn = "";
            stepText.dataset.textBn = d.speak_bn; stepText.dataset.textEn = d.speak_en;
            stepMeta.dataset.textBn = stepMeta.dataset.textEn = "";
        }
        [stepCount, stepText, stepMeta].forEach((e) => { e.textContent = L(e.dataset.textBn, e.dataset.textEn); });

        sources.replaceChildren();
        const urls = running && g.sources ? g.sources : [];
        sources.classList.toggle("d-none", urls.length === 0);
        if (urls.length) {
            sources.append(el("summary", "", "উৎস", "Sources"));
            const ul = document.createElement("ul");
            urls.forEach((u) => {
                const a = document.createElement("a");
                a.href = u; a.textContent = new URL(u).hostname; a.target = "_blank"; a.rel = "noopener noreferrer";
                const li = document.createElement("li"); li.append(a); ul.append(li);
            });
            sources.append(ul);
        }
        if (d.action === "slow_down" && !slow) { slow = true; updateSlowButton(); }
    }
    function toBn(n) { return String(n).replace(/\d/g, (c) => "০১২৩৪৫৬৭৮৯"[c]); }

    // Mode A: SHOBDO's own page only. Anything not listed here is ignored.
    const APP_ACTIONS = {
        text_bigger: () => setScale(Math.min(scale() + 0.25, 1.75)),
        text_smaller: () => setScale(Math.max(scale() - 0.25, 1)),
        theme_dark: () => setTheme(true),
        theme_light: () => setTheme(false),
        speak_slower: () => { slow = true; updateSlowButton(); },
        speak_normal: () => { slow = false; updateSlowButton(); },
    };
    function scale() { return parseFloat(store("shobdo-text-scale")) || 1; }
    function setScale(v) { document.documentElement.style.fontSize = (v * 100) + "%"; store("shobdo-text-scale", String(v)); }
    function setTheme(dark) { document.body.classList.toggle("shobdo-dark", dark); store("shobdo-theme", dark ? "dark" : "light"); }
    function store(key, value) {
        try { if (value === undefined) return localStorage.getItem(key); localStorage.setItem(key, value); } catch (e) { return null; }
    }
    if (scale() !== 1) setScale(scale());
    if (store("shobdo-theme") === "dark") setTheme(true);

    // -------------------------------------------------- hooks into app.js / extras.js
    function savedPlatform() {
        const saved = store("shobdo-guide-platform");
        if (saved) return saved;
        const ua = navigator.userAgent || "";
        if (/iPhone|iPad|iPod/.test(ua) || (/Macintosh/.test(ua) && navigator.maxTouchPoints > 1)) return "ios";
        if (/Android/.test(ua)) return "android";
        if (/Macintosh/.test(ua)) return "macos";
        if (/Windows/.test(ua)) return "windows";
        return null;
    }

    const coreApi = api;     // every reply that carries a guide is shown here, whoever asked
    api = async function (path, method, body) {
        if (path === "/api/voice-command" && body && !body.platform && savedPlatform()) body = { ...body, platform: savedPlatform() };
        const res = await coreApi(path, method, body);
        const d = res && res.data;
        if (d && d.guide) render(d);
        if (d && d.app_action && APP_ACTIONS[d.app_action]) APP_ACTIONS[d.app_action]();
        return res;
    };

    // Which words skip the AI router (assistant.js) and the extras.js shortcuts:
    // - while a guide runs, or when the words are a guide topic: the guide has checked steps,
    //   an AI answer could invent menu names;
    // - anything that looks like a PIN / OTP / card number: it must never leave the server or be
    //   saved in the conversation history. /api/voice-command blocks it and stores nothing.
    // Real emergency words still go the normal way (extras.js points to the SOS button).
    const SECRET = /otp|pin|password|passcode|code|cvv|ওটিপি|পিন|পাসওয়ার্ড|কোড/i;
    function looksSecret(line) {
        const runs = (line.replace(/[০-৯]/g, (c) => "০১২৩৪৫৬৭৮৯".indexOf(c)).match(/\d[\d\s-]*\d|\d/g) || [])
            .map((r) => r.replace(/\D/g, "").length);
        return runs.some((n) => n >= 13 && n <= 19) || (SECRET.test(line) && runs.some((n) => n >= 4));
    }
    const direct = typeof coreSend === "function" ? coreSend : sendCommand;   // app.js itself
    const normal = sendCommand;                                             // assistant.js / extras.js
    sendCommand = async function (text) {
        const line = text.normalize("NFC").toLowerCase();
        const secret = looksSecret(line);       // always direct, even mid-question; the server blocks it
        const busy = pendingId || pendingTask || awaiting || (typeof extra !== "undefined" && extra);
        const mine = ACTIVE.includes(state) || keywords.some((k) => line.includes(k));
        if (!secret && (!mine || busy || EMERGENCY.test(line))) return normal(text);
        if (typeof bubble === "function") bubble("you", secret ? "••••" : text);   // chat log (assistant.js)
        return direct(text);
    };

    document.querySelectorAll('input[name="language"]').forEach((r) => r.addEventListener("change", () => {
        if (state === "ask_platform") showPlatforms(true);
    }));

    api("/api/guide/topics").then((res) => {
        if (!res.ok) { panel.remove(); return; }           // not signed in: no guide panel
        topics = res.data.topics;
        keywords = topics.flatMap((t) => t.keywords.map((k) => k.normalize("NFC").toLowerCase()));
        renderMenu();
        return api("/api/guide", "POST", { action: "status" });   // a guide left running continues after a reload
    }).catch(() => panel.remove());
})();
