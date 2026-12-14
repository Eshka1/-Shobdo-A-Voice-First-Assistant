// Features 17 + 19: talk about anything. Loaded after app.js and extras.js.
//
// Every message first goes to /api/assistant (the AI router, server-side):
//   chat       -> show + speak the answer
//   sensitive  -> show + speak the answer and highlight the red SOS button (nothing runs)
//   action     -> run the plain command it returns through the OLD pipeline, which still
//                 reads the details back and waits for "yes"
//   local / fallback / error -> the old keyword pipeline handles the original words
const legacySend = sendCommand;          // extras.js + app.js (keyword commands)
const coreSpeak = speak;
const chatLog = document.getElementById("chat-log");
let lastBubble = "";

function bubble(who, text) {
    if (!text) return;
    if (who === "shobdo" && text === lastBubble) return;      // Repeat / Slower say it again
    lastBubble = who === "shobdo" ? text : "";
    const empty = chatLog.querySelector(".chat-empty");
    if (empty) empty.remove();
    const item = document.createElement("div");
    item.className = "chat-bubble " + (who === "you" ? "chat-you" : "chat-shobdo");
    const name = document.createElement("span");
    name.className = "chat-who";
    name.textContent = who === "you" ? say2("আপনি", "You") : say2("শব্দ", "Shobdo");
    const body = document.createElement("p");
    body.className = "mb-0";
    body.textContent = text;                                   // never innerHTML: text stays text
    item.append(name, body);
    chatLog.append(item);
    chatLog.scrollTop = chatLog.scrollHeight;
}

function showEmpty() {
    chatLog.replaceChildren();
    const p = document.createElement("p");
    p.className = "chat-empty mb-0";
    p.textContent = t("chatEmpty");
    chatLog.append(p);
}

// Everything Shobdo says also appears in the conversation.
speak = function (text, lang) {
    bubble("shobdo", text);
    coreSpeak(text, lang);
};

sendCommand = async function (text) {
    bubble("you", text);
    // Shobdo is waiting for an answer (yes/no, a time, a name): the old pipeline owns it.
    if (extra || pendingId || pendingTask || awaiting) return legacySend(text);

    statusEl.textContent = t("thinking");
    chatLog.setAttribute("aria-busy", "true");
    let res;
    try {
        res = await api("/api/assistant", "POST", { text: text, lang: currentLang });
    } catch (e) {
        res = { ok: false, status: 0, data: {} };
    }
    chatLog.setAttribute("aria-busy", "false");

    if (res.status === 401) { window.location.href = "/login"; return; }
    const d = res.data || {};
    if (!res.ok || d.state === "local" || d.state === "fallback") return legacySend(text);
    if (d.state === "action") return legacySend(d.command);

    statusEl.textContent = d.reply;
    speak(d.reply, d.reply_lang);
    if (d.state === "sensitive") highlightSos();
};

document.getElementById("new-chat-btn").addEventListener("click", async () => {
    stopBtn.click();                          // stop speaking and cancel any open question
    await api("/api/assistant/history", "DELETE");
    lastBubble = "";
    showEmpty();
    statusEl.textContent = "";
});

async function loadConversation() {
    const res = await api("/api/assistant/history");
    if (res.status === 401) { window.location.href = "/login"; return; }
    showEmpty();
    if (!res.ok) return;
    res.data.turns.forEach((turn) => {
        bubble("you", turn.user_text);
        bubble("shobdo", turn.reply);
    });
}

document.querySelectorAll('input[name="language"]').forEach((r) =>
    r.addEventListener("change", () => { if (chatLog.querySelector(".chat-empty")) showEmpty(); }));
loadConversation();
