// Feature 18: caregiver page. Add a person, make a one-time pairing code for their phone,
// sign that phone out, and manage the contacts (including the SOS contact) on it.
const peopleEl = document.getElementById("people");
const personForm = document.getElementById("person-form");

function el(tag, className, text) {
    const node = document.createElement(tag);
    if (className) node.className = className;
    if (text !== undefined) node.textContent = text;      // textContent: names can never become HTML
    return node;
}

function smallButton(label, onClick, danger) {
    const b = el("button", "btn action-btn" + (danger ? " action-cancel" : ""), label);
    b.type = "button";
    b.addEventListener("click", onClick);
    return b;
}

async function loadPeople() {
    const res = await shobdoAuth.send("/api/caregiver/people", "GET");
    if (res.status === 401) { window.location.href = "/login"; return; }
    peopleEl.replaceChildren();
    if (!res.ok || res.data.people.length === 0) {
        peopleEl.append(el("p", "text-center fs-5", "No one added yet."));
        return;
    }
    res.data.people.forEach((p) => peopleEl.append(personCard(p)));
}

function personCard(person) {
    const card = el("section", "neu-card mx-auto mb-4");
    card.setAttribute("aria-label", person.name);
    card.append(el("h2", "h3 mb-1", person.name));
    card.append(el("p", "fs-5 " + (person.paired ? "text-success" : "text-muted"),
        person.paired ? "✓ Phone connected" : "Phone not connected yet"));

    const codeBox = el("div", "code-box d-none");
    codeBox.setAttribute("aria-live", "polite");
    const row = el("div", "d-flex gap-2 flex-wrap mb-3");
    row.append(smallButton("Get pairing code", async () => {
        const res = await shobdoAuth.send(`/api/caregiver/people/${person.id}/pairing-code`, "POST");
        codeBox.classList.remove("d-none");
        if (!res.ok) { codeBox.textContent = res.data.error || "Could not make a code."; return; }
        codeBox.replaceChildren(
            el("div", "pair-code", res.data.code.replace(/(\d{3})(\d{3})/, "$1 $2")),
            el("p", "mb-0", "On their phone open /pair and type this code. It works once, for 10 minutes."));
    }));
    if (person.paired) {
        row.append(smallButton("Sign out this phone", async () => {
            await shobdoAuth.send(`/api/caregiver/people/${person.id}/sign-out`, "POST");
            loadPeople();
        }, true));
    }
    card.append(row, codeBox);

    // Contacts on their phone
    card.append(el("h3", "h5 mt-3", "Contacts on their phone"));
    const list = el("ul", "list-unstyled contact-list");
    card.append(list);
    const form = el("form", "d-flex gap-2 flex-wrap align-items-center mt-2");
    form.noValidate = true;
    const name = el("input", "form-control command-input");
    name.placeholder = "Name, e.g. ছেলে";
    name.maxLength = 60;
    name.setAttribute("aria-label", "Contact name");
    const phone = el("input", "form-control command-input");
    phone.placeholder = "+8801...";
    phone.inputMode = "tel";
    phone.maxLength = 20;
    phone.setAttribute("aria-label", "Phone number");
    const sosId = "sos-" + person.id;
    const sosWrap = el("div", "form-check fs-6");
    const sos = el("input", "form-check-input");
    sos.type = "checkbox";
    sos.id = sosId;
    const sosLabel = el("label", "form-check-label", "SOS contact (the red button calls them)");
    sosLabel.htmlFor = sosId;
    sosWrap.append(sos, sosLabel);
    const add = el("button", "btn action-btn send-btn", "Add contact");
    add.type = "submit";
    const err = el("p", "text-danger w-100 mb-0");
    err.setAttribute("role", "alert");
    form.append(name, phone, sosWrap, add, err);
    form.addEventListener("submit", async (event) => {
        event.preventDefault();
        err.textContent = "";
        const res = await shobdoAuth.send(`/api/caregiver/people/${person.id}/contacts`, "POST",
            { name: name.value.trim(), phone: phone.value.trim(), sos: sos.checked });
        if (!res.ok) { err.textContent = res.data.error || "Could not add the contact."; return; }
        name.value = phone.value = "";
        sos.checked = false;
        loadContacts(person, list);
    });
    card.append(form);
    loadContacts(person, list);
    return card;
}

async function loadContacts(person, list) {
    const res = await shobdoAuth.send(`/api/caregiver/people/${person.id}/contacts`, "GET");
    list.replaceChildren();
    if (!res.ok || res.data.contacts.length === 0) {
        list.append(el("li", "fs-6 text-muted", "No contacts yet. Add one for the SOS button."));
        return;
    }
    res.data.contacts.forEach((c) => {
        const li = el("li", "d-flex justify-content-between align-items-center gap-2 mb-2");
        li.append(el("span", "fs-5", `${c.name} · ${c.phone}${c.aliases.includes("sos") ? " · 🆘 SOS" : ""}`),
            smallButton("Remove", async () => {
                await shobdoAuth.send(`/api/caregiver/people/${person.id}/contacts/${c.id}`, "DELETE");
                loadContacts(person, list);
            }, true));
        list.append(li);
    });
}

personForm.addEventListener("submit", async (event) => {
    event.preventDefault();
    const input = document.getElementById("person-name");
    const name = input.value.trim();
    shobdoAuth.message("form-error", name ? "" : "Please type their name.");
    if (!name) return;
    shobdoAuth.busy(personForm, true);
    const res = await shobdoAuth.send("/api/caregiver/people", "POST", { name });
    shobdoAuth.busy(personForm, false);
    if (!res.ok) { shobdoAuth.message("form-error", res.data.error || "Could not add."); return; }
    input.value = "";
    loadPeople();
});

loadPeople();
