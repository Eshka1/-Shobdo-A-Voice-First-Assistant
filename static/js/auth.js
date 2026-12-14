// Feature 18: sign in, registration, phone pairing and sign out. Loaded on every page.
// Every request carries the CSRF token; the password never leaves this form except in
// the HTTPS request to the server, and nothing is stored in localStorage.
const shobdoAuth = (() => {
    let token = "";

    async function csrf() {
        if (!token) {
            const r = await fetch("/api/auth/csrf-token");
            token = (await r.json()).csrf_token;
        }
        return token;
    }

    async function send(path, method, body) {
        const response = await fetch(path, {
            method,
            headers: { "Content-Type": "application/json", "X-CSRFToken": await csrf() },
            body: body === undefined ? undefined : JSON.stringify(body)
        });
        let data = {};
        try { data = await response.json(); } catch (e) { /* empty body */ }
        if (data.csrf_token) token = data.csrf_token;      // signing in starts a new session
        return { ok: response.ok, status: response.status, data };
    }

    function busy(form, on) {
        const button = form.querySelector('[type="submit"]');
        button.disabled = on;
        button.querySelector(".spinner-border").classList.toggle("d-none", !on);
        form.setAttribute("aria-busy", on ? "true" : "false");
    }

    function message(id, text) {
        const el = document.getElementById(id);
        el.textContent = text || "";
        el.classList.toggle("d-none", !text);
    }

    function fieldError(id, text) {
        const input = document.getElementById(id);
        input.classList.toggle("is-invalid", Boolean(text));
        input.setAttribute("aria-invalid", text ? "true" : "false");
        document.getElementById(id + "-error").textContent = text || "";
    }

    return { send, busy, message, fieldError };
})();

const EMAIL_OK = /^[^@\s]+@[^@\s]+\.[^@\s]+$/;
const NETWORK_ERROR = "Could not reach Shobdo. Check the internet connection and try again.";

// ---------- Show / hide password ----------
document.querySelectorAll("[data-toggle-password]").forEach((btn) => {
    btn.addEventListener("click", () => {
        const input = document.getElementById(btn.dataset.togglePassword);
        const show = input.type === "password";
        input.type = show ? "text" : "password";
        btn.textContent = show ? "Hide" : "Show";
        btn.setAttribute("aria-pressed", show ? "true" : "false");
    });
});

// ---------- Sign out ----------
const logoutBtn = document.getElementById("logout-btn");
if (logoutBtn) {
    logoutBtn.addEventListener("click", async () => {
        logoutBtn.disabled = true;
        try { await shobdoAuth.send("/api/auth/logout", "POST"); } catch (e) { /* go anyway */ }
        window.location.href = "/login";
    });
}

function goAfterLogin(user) {
    window.location.href = (user.role === "caregiver" || user.role === "admin") ? "/caregiver" : "/";
}

// ---------- Sign in ----------
const loginForm = document.getElementById("login-form");
if (loginForm) {
    loginForm.addEventListener("submit", async (event) => {
        event.preventDefault();
        const email = document.getElementById("email").value.trim();
        const password = document.getElementById("password").value;
        shobdoAuth.message("form-error", "");
        shobdoAuth.fieldError("email", EMAIL_OK.test(email) ? "" : "Please enter a valid email address.");
        shobdoAuth.fieldError("password", password ? "" : "Please enter your password.");
        if (!EMAIL_OK.test(email) || !password) return;

        shobdoAuth.busy(loginForm, true);
        try {
            const res = await shobdoAuth.send("/api/auth/login", "POST", { email, password });
            if (res.ok) return goAfterLogin(res.data.user);
            shobdoAuth.message("form-error", res.status === 429
                ? "Too many attempts. Please wait one minute and try again."
                : "The email or password is not correct.");     // same message either way: no account guessing
        } catch (e) {
            shobdoAuth.message("form-error", NETWORK_ERROR);
        }
        shobdoAuth.busy(loginForm, false);
    });
}

// ---------- Create an account ----------
const registerForm = document.getElementById("register-form");
if (registerForm) {
    registerForm.addEventListener("submit", async (event) => {
        event.preventDefault();
        const name = document.getElementById("name").value.trim();
        const email = document.getElementById("email").value.trim().toLowerCase();
        const password = document.getElementById("password").value;
        const confirm = document.getElementById("confirm").value;
        const accountType = document.querySelector('input[name="account_type"]:checked').value;

        let pwProblem = "";
        if (password.length < 8) pwProblem = "Use at least 8 characters.";
        else if (!/[0-9]/.test(password) || !/[^0-9]/.test(password)) pwProblem = "Use both letters and numbers.";
        else if (password.toLowerCase() === email) pwProblem = "Do not use your email as the password.";
        const problems = {
            name: name ? "" : "Please enter your name.",
            email: EMAIL_OK.test(email) ? "" : "Please enter a valid email address.",
            password: pwProblem,
            confirm: confirm === password ? "" : "The two passwords are not the same."
        };
        Object.entries(problems).forEach(([id, text]) => shobdoAuth.fieldError(id, text));
        shobdoAuth.message("form-error", "");
        if (Object.values(problems).some(Boolean)) return;

        shobdoAuth.busy(registerForm, true);
        try {
            const res = await shobdoAuth.send("/api/auth/register", "POST",
                { name, email, password, account_type: accountType });
            if (res.ok) {
                shobdoAuth.message("form-success", "Account created. Signing you in...");
                const login = await shobdoAuth.send("/api/auth/login", "POST", { email, password });
                if (login.ok) return goAfterLogin(login.data.user);
                window.location.href = "/login";
                return;
            }
            shobdoAuth.message("form-error", res.status === 409
                ? "We could not create an account with these details. If you already have one, please sign in."
                : res.status === 429 ? "Too many attempts. Please wait one minute and try again."
                    : (res.data.error || "Please check the form and try again."));
        } catch (e) {
            shobdoAuth.message("form-error", NETWORK_ERROR);
        }
        shobdoAuth.busy(registerForm, false);
    });
}

// ---------- Connect an elderly person's phone with a one-time code ----------
const pairForm = document.getElementById("pair-form");
if (pairForm) {
    const HELP = "পরিবারের কাছ থেকে পাওয়া ছয় সংখ্যার কোডটি লিখুন, তারপর চালু করুন বোতাম চাপুন।";
    document.getElementById("speak-help").addEventListener("click", () => {
        if (!("speechSynthesis" in window)) return;
        window.speechSynthesis.cancel();
        const u = new SpeechSynthesisUtterance(HELP);
        u.lang = "bn-BD";
        u.rate = 0.8;
        window.speechSynthesis.speak(u);
    });

    pairForm.addEventListener("submit", async (event) => {
        event.preventDefault();
        const code = document.getElementById("code").value.replace(/\s/g, "");
        shobdoAuth.message("form-error", "");
        if (!/^[0-9০-৯]{6}$/.test(code)) {
            shobdoAuth.message("form-error", "কোডে ৬টি সংখ্যা আছে। The code has 6 digits.");
            return;
        }
        shobdoAuth.busy(pairForm, true);
        try {
            const res = await shobdoAuth.send("/api/auth/pair", "POST", { code });
            if (res.ok) { window.location.href = "/"; return; }
            shobdoAuth.message("form-error", res.status === 429
                ? "অনেকবার চেষ্টা হয়েছে। এক মিনিট পরে আবার চেষ্টা করুন। Please wait one minute."
                : "কোডটি ভুল বা পুরনো। পরিবারের কাছে নতুন কোড চান। The code is wrong or expired.");
        } catch (e) {
            shobdoAuth.message("form-error", NETWORK_ERROR);
        }
        shobdoAuth.busy(pairForm, false);
    });
}
