// Extra features. Loaded after app.js. Delete its <script> line in base.html to switch them off.
const coreSend = sendCommand;
const N = (s) => s.normalize("NFC");
const say2 = (bn, en) => (currentLang === "bn" ? bn : en);
const words = (s) => N(s).toLowerCase().replace(/[।,.!?]/g, " ").split(/\s+/).filter(Boolean);
let extra = null;       // { ask: "confirm" | "items" | "reply", run }
let replyTo = "";

function tell(text) { statusEl.textContent = text; speak(text); }

function confirmExtra(bn, en, run) {
    extra = { ask: "confirm", run, bn, en };
    confirmRow.classList.remove("d-none");
    tell(say2(bn, en));
}

function endExtra() { extra = null; confirmRow.classList.add("d-none"); }

function button(label, onClick, danger) {
    const b = document.createElement("button");
    b.type = "button";
    b.className = "btn action-btn w-100 mb-3" + (danger ? " action-cancel" : "");
    b.textContent = label;
    b.addEventListener("click", onClick);
    return b;
}

// ---------- Page parts ----------
const main = document.querySelector("main");
const box = document.createElement("section");
box.className = "container mb-5";
box.style.maxWidth = "520px";
main.append(box);
const bazarHead = document.createElement("h2");
bazarHead.className = "text-center h3 mb-4";
const bazarList = document.createElement("div");

const getItems = () => { try { return JSON.parse(localStorage.getItem("shobdo-bazar")) || []; } catch (e) { return []; } };
const setItems = (list) => { localStorage.setItem("shobdo-bazar", JSON.stringify(list)); render(); };

function render() {
    bazarHead.textContent = say2("বাজার লিস্ট", "Shopping list");
    bazarList.replaceChildren();
    getItems().forEach((item) => {
        const row = document.createElement("div");
        row.className = "fs-4 text-center";
        row.textContent = "• " + item;
        bazarList.append(row);
    });
    const sosBtn = button("🆘 SOS · " + say2("জরুরি সাহায্য", "Emergency help"), emergency, true);
    sosBtn.id = "sos-btn";
    box.replaceChildren(
        sosBtn,
        button("🔈 " + say2("বোতামের কাজ শুনুন", "What do the buttons do?"), help),
        bazarHead, bazarList,
        button("🔊 " + say2("লিস্ট শুনুন", "Read the list"), readList),
        button(say2("লিস্ট মুছুন", "Clear the list"), clearList, true));
}

// ---------- Features ----------
function help() {
    tell(say2("বড় বোতাম চেপে কথা বলুন। আবার বলুন, আগের কথা শোনায়। ধীরে বলুন, গতি কমায়। থামুন, সব থামায়। লাল জরুরি বোতাম সাহায্য ডাকে।",
        "Press the big button and speak. Repeat says it again. Slower reduces speed. Stop stops everything. The red emergency button gets help."));
}

function emergency() {
    pendingId = pendingTask = awaiting = null;
    confirmExtra("জরুরি সাহায্য। আপনার জরুরি নম্বরে ফোন করার বোতাম দেখাব?", "Emergency. Show the button to call your emergency contact?", async () => {
        const res = await api("/api/contacts");
        // The caregiver marks one contact as SOS; older demo data uses "ছেলে" (son).
        const son = res.ok && (res.data.contacts.find((c) => c.aliases.includes("sos"))
            || res.data.contacts.find((c) => c.name === N("ছেলে")));
        if (!son) return tell(say2("জরুরি নম্বর পাওয়া যায়নি। ৯৯৯ নম্বরে ফোন করুন।", "No emergency contact found. Call 999."));
        tell(say2("কল করতে নিচের বোতাম চাপুন।", "Press the button below to call."));
        showCallLink("tel:" + son.phone, son.name);
    });
}

function highlightSos() {
    const sos = document.getElementById("sos-btn");
    if (!sos) return;
    sos.classList.add("sos-highlight");
    sos.scrollIntoView({ behavior: "smooth", block: "center" });
    sos.focus({ preventScroll: true });
    setTimeout(() => sos.classList.remove("sos-highlight"), 10000);
}

function readList() {
    const list = getItems();
    tell(list.length ? say2("বাজার লিস্টে আছে: ", "Your list: ") + list.join(", ")
        : say2("বাজার লিস্ট খালি।", "The list is empty."));
}

function clearList() {
    confirmExtra("পুরো বাজার লিস্ট মুছে ফেলব?", "Clear the whole shopping list?", () => {
        setItems([]);
        tell(say2("লিস্ট মুছে ফেলা হয়েছে।", "List cleared."));
    });
}

const SKIP = new Set(N("আরে যোগ করো করুন করে কর দাও দিন দিয়ো লিখে লিখো রাখো বানাও তৈরি একটা আমার আমাকে প্লিজ add to my the a prepare make create please in on bazar bazaar shopping list").split(" "));

function addItems(text) {
    const items = extractItems(text);
    if (!items.length) {
        extra = { ask: "items" };
        return tell(say2("লিস্টে কী কী যোগ করব?", "What should I add to the list?"));
    }
    confirmExtra(items.join(", ") + " বাজার লিস্টে যোগ করব?", "Add " + items.join(", ") + " to the list?", () => {
        setItems(getItems().concat(items));
        tell(say2("যোগ করা হয়েছে।", "Added."));
    });
}

// ---------- Natural-language understanding for the shopping list ----------
// Rule-based on purpose: predictable, free, works offline. Every change still asks "yes / no" first.
const BN_DIGITS = { "০": "0", "১": "1", "২": "2", "৩": "3", "৪": "4", "৫": "5", "৬": "6", "৭": "7", "৮": "8", "৯": "9" };
const SUFFIXES = ["গুলোতে", "গুলো", "গুলি", "টাতে", "টাকে", "টায়", "খানা", "টা", "টি", "তে", "কে", "ের", "য়ে", "য়", "এ", "ে", "র"].map(N);
const LEX = {   // stems; a spoken word counts if it starts with one (or is one letter away, for speech-recognition slips)
    list: "লিস্ট তালিকা ফর্দ বাজার শপিং কেনাকাটা সদাই list shopping grocery groceries bazar bazaar",
    read: "পড় শোন শুন বল জানা জোর read say tell speak loud repeat",
    buy: "কিন কেনা আন লাগবে লাগব buy need get bring",
    add: "যোগ লিখ রাখ ঢোকা add put include write",
    clear: "মুছ খালি ফেল বাদ clear delete empty erase remove",
    other: "মনে রিমাইন্ডার মেসেজ ফোন কল যোগাযোগ remind reminder message call phone contact",
};
const STEMS = Object.fromEntries(Object.entries(LEX).map(([k, v]) => [k, N(v).split(" ")]));
const ASK = new Set(N("কী কি কোন কোনটা কোনগুলো what which").split(" "));   // whole words only: "কি" must not match "কিনতে"
const FILLER = new Set(N("আরে আমার আমাকে আমি একটু কিছু প্লিজ দয়া করে করো করুন কর দাও দিন দিয়ো দিও তো হবে হয়ে আছে আছেও সব আজ আজকে কাল my me i the a an to of some please do can could would you is are on in for and also that this").split(" "));
const CONJ = new Set(N("আর এবং ও and").split(" "));
const QTY = /^\d|^(এক|দুই|দু|তিন|চার|পাঁচ|ছয়|আধা|হালি|ডজন|কেজি|গ্রাম|লিটার|প্যাকেট|পিস|kg|g|litre|liter|dozen|pack|packet|piece)/;

function stem(w) {
    for (const s of SUFFIXES) if (w.length > s.length + 1 && w.endsWith(s)) return w.slice(0, -s.length);
    return w;
}
function near(a, b) {   // true when a and b differ by at most one letter (insert, delete or change)
    if (Math.abs(a.length - b.length) > 1) return false;
    let i = 0, j = 0, edits = 0;
    while (i < a.length && j < b.length) {
        if (a[i] === b[j]) { i++; j++; continue; }
        if (++edits > 1) return false;
        if (a.length > b.length) i++; else if (b.length > a.length) j++; else { i++; j++; }
    }
    return edits + (a.length - i) + (b.length - j) <= 1;
}
function tokens(text) {
    return N(text).toLowerCase().replace(/[০-৯]/g, (d) => BN_DIGITS[d])
        .replace(/[।,.!?;:'"()\-]/g, " , ").split(/\s+/).filter(Boolean)
        .map((w) => ({ w, s: stem(w) }));
}
function is(tok, kind) {
    return STEMS[kind].some((st) => tok.w.startsWith(st) || tok.s.startsWith(st) || (st.length >= 4 && near(tok.s, st)));
}

// Returns { action: "read" | "add" | "clear" } or null when the sentence is not about the list.
function listIntent(text) {
    const t = tokens(text).filter((x) => x.w !== ",");
    const any = (kind) => t.some((x) => is(x, kind));
    if (!t.length || any("other")) return null;            // reminders, messages and calls stay with the server
    const list = any("list"), buy = any("buy"), add = any("add");
    if (!list && !buy && !add) return null;
    if (list && any("clear")) return { action: "clear" };
    if (any("read") || t.some((x) => ASK.has(x.w))) return { action: "read" };   // "what do I need to buy?", "লিস্টে কী আছে"
    return { action: "add" };
}

// "দুই কেজি চাল আর ডিম লাগবে" -> ["দুই কেজি চাল", "ডিম"];  "চাল ডাল তেল" -> ["চাল", "ডাল", "তেল"]
function extractItems(text) {
    const groups = [[]];
    for (const x of tokens(text)) {
        if (x.w === "," || CONJ.has(x.w)) { groups.push([]); continue; }
        if (FILLER.has(x.w) || ASK.has(x.w) || ["list", "read", "buy", "add", "clear"].some((k) => is(x, k))) continue;
        groups[groups.length - 1].push(x.w);
    }
    const items = [];
    for (const g of groups.filter((g) => g.length)) {
        if (g.length === 1 || g.some((w) => QTY.test(w))) items.push(g.join(" "));
        else items.push(...g);                              // "চাল ডাল তেল" said without "আর"
    }
    return items;
}

// ---------- Voice commands ----------
async function handle(text) {
    const w = words(text), line = w.join(" ");
    const has = (re) => re.test(line);
    const reminder = has(/মনে|remind me/);

    if (extra && extra.ask === "confirm") {
        if (["হ্যাঁ", "হ্যা", "yes", "ঠিক আছে"].map(N).includes(line)) { const run = extra.run; endExtra(); await run(); }
        else if (["না", "no", "বাতিল", "cancel", "থামুন", "stop"].includes(line)) { endExtra(); tell(say2("বাতিল করা হয়েছে।", "Cancelled.")); }
        else tell(say2("হ্যাঁ নাকি না? " + extra.bn, "Yes or no? " + extra.en));
        return true;
    }
    if (extra && ["থামুন", "বাতিল", "না", "stop", "cancel", "no"].includes(line)) { endExtra(); tell(say2("বাতিল করা হয়েছে।", "Cancelled.")); return true; }
    if (extra && extra.ask === "items") { endExtra(); addItems(text); return true; }
    if (extra && extra.ask === "reply") {
        const name = replyTo;
        confirmExtra(name + "-কে এই উত্তর দেব: " + text + "। ঠিক আছে?", "Reply to " + name + ": " + text + ". Is that correct?",
            () => tell(say2("ডেমো: উত্তর তৈরি হয়েছে। আসল মেসেজ পাঠানো হয়নি।", "Demo: reply ready. No real message was sent.")));
        return true;
    }

    // Feature 17/20: words alone never start the emergency call flow. Only the red SOS
    // button does. Here Shobdo only points to the button.
    if (!reminder && w.length <= 5 && has(/বাঁচাও|সাহায্য|জরুরি|ইমার্জেন্সি|emergency|help me/)) {
        tell(say2("জরুরি সাহায্য লাগলে লাল SOS বোতাম চাপুন। জাতীয় জরুরি নম্বর ৯৯৯।",
            "If you need help now, press the red SOS button. The national emergency number is 999."));
        highlightSos();
        return true;
    }
    if (pendingId || pendingTask || awaiting) return false;      // Shobdo is waiting for an answer

    if (has(/দেখাও|দেখান|show|go to/)) {
        const target = has(/বাজার|bazar|shopping/) ? box : has(/রিমাইন্ডার|reminder/) ? listEl
            : has(/মেসেজ|message/) ? messageListEl : null;
        if (target) { target.scrollIntoView({ behavior: "smooth" }); tell(say2("এই যে।", "Here it is.")); return true; }
    }
    if (has(/^(হোম|হোমে যাও|উপরে যাও|go home|home)$/)) { window.scrollTo({ top: 0, behavior: "smooth" }); tell(say2("হোমে আছেন।", "You are home.")); return true; }
    const li = reminder ? null : listIntent(text);   // natural phrasing: "কী কী কিনতে হবে", "ডিম আর দুধ লাগবে", "read my list"
    if (li) {
        if (li.action === "read") readList();
        else if (li.action === "clear") clearList();
        else addItems(text);
        return true;
    }
    if (!reminder && has(/উত্তর|রিপ্লাই|reply/)) {
        if (!replyTo) tell(say2("আগে নিচ থেকে একটা মেসেজ বেছে নিন।", "First choose a message below."));
        else { extra = { ask: "reply" }; tell(say2("কী উত্তর দেবেন?", "What is your reply?")); }
        return true;
    }
    if (!reminder && has(/বিল|pay.*bill/)) {
        confirmExtra("ডেমো: বিদ্যুৎ বিল ৫০০ টাকা। দিতে চান?", "Demo: electricity bill, 500 taka. Pay it?",
            () => tell(say2("ডেমো সম্পন্ন। কোনো টাকা কাটা হয়নি।", "Demo complete. No money was taken.")));
        return true;
    }
    return false;
}

sendCommand = async function (text) { if (!(await handle(text))) await coreSend(text); };
stopBtn.addEventListener("click", () => { if (extra) { endExtra(); statusEl.textContent = say2("বাতিল করা হয়েছে।", "Cancelled."); } });
messageListEl.addEventListener("click", (e) => { const b = e.target.closest("button"); if (b) replyTo = b.textContent.replace("🔊 ", ""); });
document.querySelectorAll('input[name="language"]').forEach((r) => r.addEventListener("change", () => { endExtra(); render(); }));
render();