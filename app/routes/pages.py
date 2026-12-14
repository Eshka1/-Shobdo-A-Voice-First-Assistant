from flask import Blueprint, redirect, render_template, url_for
from flask_login import current_user
from app.extensions import limiter

pages_bp = Blueprint("pages", __name__, template_folder="../../templates")

# Temporary sample data, replaced by real reminders from the database later
SAMPLE_REMINDERS = [
    {"task_en": "Take medicine", "task_bn": "ওষুধ খান",
     "time_en": "9:00 PM", "time_bn": "রাত ৯:০০"},
    {"task_en": "Call my son", "task_bn": "ছেলেকে ফোন করুন",
     "time_en": "6:00 PM", "time_bn": "সন্ধ্যা ৬:০০"},
    {"task_en": "Drink water", "task_bn": "পানি পান করুন",
     "time_en": "11:00 AM", "time_bn": "সকাল ১১:০০"},
]


@pages_bp.route("/")
@limiter.exempt
def home():
    # Protected page: signed-out visitors go to the login page. (In demo mode the
    # before_app_request hook in auth.py has already signed the visitor in by now.)
    if not current_user.is_authenticated:
        return redirect(url_for("pages.login_page"))
    return render_template("index.html", reminders=SAMPLE_REMINDERS)


@pages_bp.route("/login")
@limiter.exempt
def login_page():
    if current_user.is_authenticated:
        return redirect(url_for("pages.home"))
    return render_template("login.html")


@pages_bp.route("/register")
@limiter.exempt
def register_page():
    if current_user.is_authenticated:
        return redirect(url_for("pages.home"))
    return render_template("register.html")


@pages_bp.route("/pair")
@limiter.exempt
def pair_page():
    return render_template("pair.html")


@pages_bp.route("/caregiver")
@limiter.exempt
def caregiver_page():
    if not current_user.is_authenticated:
        return redirect(url_for("pages.login_page"))
    if not current_user.is_caregiver:
        return redirect(url_for("pages.home"))
    return render_template("caregiver.html")
