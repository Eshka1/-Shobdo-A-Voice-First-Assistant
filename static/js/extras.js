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
    box.replaceChildren(
        button("🆘 " + say2("জরুরি সাহায্য", "Emergency help"), emergency, true),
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
    confirmExtra("জরুরি সাহায্য। ছেলেকে ফোন করার বোতাম দেখাব?", "Emergency. Show the button to call your son?", async () => {
        const res = await api("/api/contacts");
        const son = res.ok && res.data.contacts.find((c) => c.name === N("ছেলে"));
        if (!son) return tell(say2("নম্বর পাওয়া যায়নি।", "No number found."));
        tell(say2("কল করতে নিচের বোতাম চাপুন।", "Press the button below to call."));
        showCallLink("tel:" + son.phone, son.name);
    });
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
    const clean = words(text.replace(/,/g, " | ")).filter((w) => !SKIP.has(w) && !/^(বাজার|লিস্ট|তালিকা|ফর্দ)/.test(w)).join(" ");
    let items = clean.split(/\s*\|\s*| আর | এবং | and /).filter(Boolean);
    if (items.length === 1) items = items[0].split(" ");
    if (!items.length) {
        extra = { ask: "items" };
        return tell(say2("লিস্টে কী কী যোগ করব?", "What should I add to the list?"));
    }
    confirmExtra(items.join(", ") + " বাজার লিস্টে যোগ করব?", "Add " + items.join(", ") + " to the list?", () => {
        setItems(getItems().concat(items));
        tell(say2("যোগ করা হয়েছে।", "Added."));
    });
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

    if (!reminder && w.length <= 5 && has(/বাঁচাও|সাহায্য|জরুরি|ইমার্জেন্সি|emergency|help me/)) { emergency(); return true; }
    if (pendingId || pendingTask || awaiting) return false;      // Shobdo is waiting for an answer

    if (has(/দেখাও|দেখান|show|go to/)) {
        const target = has(/বাজার|bazar|shopping/) ? box : has(/রিমাইন্ডার|reminder/) ? listEl
            : has(/মেসেজ|message/) ? messageListEl : null;
        if (target) { target.scrollIntoView({ behavior: "smooth" }); tell(say2("এই যে।", "Here it is.")); return true; }
    }
    if (has(/^(হোম|হোমে যাও|উপরে যাও|go home|home)$/)) { window.scrollTo({ top: 0, behavior: "smooth" }); tell(say2("হোমে আছেন।", "You are home.")); return true; }
    // Chrome often drops "বাজার", so "লিস্টে ..." or "... যোগ করো" is enough
    if (!reminder && (has(/যোগ কর/) || (has(/বাজার|লিস্ট|ফর্দ|bazar|bazaar|shopping|list/) && has(/লিস্ট|তালিকা|ফর্দ|যোগ|list|add/)))) {
        if (has(/পড়|পড়|শোনা|read/)) readList();
        else if (has(/মুছ|clear|delete/)) clearList();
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