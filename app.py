import os
import sqlite3

from flask import (
    Flask,
    flash,
    redirect,
    render_template,
    request,
    session,
    url_for,
)

from database.db import (
    authenticate_user,
    create_user,
    get_user_by_email,
    init_db,
    seed_db,
)

app = Flask(__name__)
app.secret_key = os.environ.get("SECRET_KEY", "dev-only-change-me")

DUPLICATE_EMAIL_ERROR = "An account with that email already exists."
LOGIN_ERROR = "Invalid email or password."

# Static profile data for Step 4 — replaced by DB queries in Step 5.
PROFILE_USER = {
    "name": "Demo User",
    "email": "demo@spendly.com",
    "member_since": "January 2026",
}

PROFILE_TRANSACTIONS = [
    {"date": "2026-11-22", "description": "Lunch out", "category": "Food", "amount": 280.00},
    {"date": "2026-11-18", "description": None, "category": "Other", "amount": 200.00},
    {"date": "2026-11-14", "description": "New shoes", "category": "Shopping", "amount": 2499.00},
    {"date": "2026-11-11", "description": "Movie tickets", "category": "Entertainment", "amount": 350.00},
    {"date": "2026-11-08", "description": "Pharmacy", "category": "Health", "amount": 600.00},
    {"date": "2026-11-05", "description": "Electricity bill", "category": "Bills", "amount": 1850.00},
    {"date": "2026-11-03", "description": "Auto fare", "category": "Transport", "amount": 120.00},
    {"date": "2026-11-01", "description": "Groceries", "category": "Food", "amount": 450.00},
]

with app.app_context():
    init_db()
    seed_db()


# ------------------------------------------------------------------ #
# Helpers                                                             #
# ------------------------------------------------------------------ #

def validate_registration(name, email, password):
    """Return the first validation error message, or None if valid."""
    if not name:
        return "Please enter your name."

    local, at, domain = email.rpartition("@")
    if (
        not at
        or not local
        or "." not in domain
        or domain.startswith(".")
        or domain.endswith(".")
    ):
        return "Please enter a valid email address."

    if len(password) < 8:
        return "Password must be at least 8 characters."

    return None


def get_initials(name):
    """Return up to two uppercase initials from a display name."""
    return "".join(part[0] for part in name.split()[:2]).upper()


def build_category_breakdown(transactions, total):
    """Sum amounts per category, sorted highest first, with % of total."""
    totals = {}
    for txn in transactions:
        totals[txn["category"]] = totals.get(txn["category"], 0) + txn["amount"]
    return [
        {
            "name": name,
            "amount": amount,
            "pct": round(amount / total * 100) if total else 0,
        }
        for name, amount in sorted(
            totals.items(), key=lambda item: item[1], reverse=True
        )
    ]


# ------------------------------------------------------------------ #
# Routes                                                            #
# ------------------------------------------------------------------ #

@app.route("/")
def landing():
    return render_template("landing.html")


@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "GET":
        return render_template("register.html")

    name = request.form.get("name", "").strip()
    email = request.form.get("email", "").strip().lower()
    password = request.form.get("password", "")

    error = validate_registration(name, email, password)
    if error is None and get_user_by_email(email) is not None:
        error = DUPLICATE_EMAIL_ERROR

    if error is None:
        try:
            create_user(name, email, password)
        except sqlite3.IntegrityError:
            error = DUPLICATE_EMAIL_ERROR

    if error is not None:
        return render_template(
            "register.html", error=error, name=name, email=email
        )

    flash("Account created! Please sign in.", "success")
    return redirect(url_for("login"))


@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "GET":
        if session.get("user_id") is not None:
            return redirect(url_for("profile"))
        return render_template("login.html")

    email = request.form.get("email", "").strip().lower()
    password = request.form.get("password", "")

    user = authenticate_user(email, password)
    if user is None:
        return render_template("login.html", error=LOGIN_ERROR, email=email)

    session.clear()
    session["user_id"] = user["id"]
    session["user_name"] = user["name"]
    return redirect(url_for("profile"))


@app.route("/logout")
def logout():
    session.clear()
    flash("You have been signed out.", "success")
    return redirect(url_for("landing"))


@app.route("/terms")
def terms():
    return render_template("terms.html")


@app.route("/privacy")
def privacy():
    return render_template("privacy.html")


@app.route("/profile")
def profile():
    if not session.get("user_id"):
        return redirect(url_for("login"))

    total = sum(txn["amount"] for txn in PROFILE_TRANSACTIONS)
    breakdown = build_category_breakdown(PROFILE_TRANSACTIONS, total)
    return render_template(
        "profile.html",
        user={**PROFILE_USER, "initials": get_initials(PROFILE_USER["name"])},
        stats={
            "total": total,
            "count": len(PROFILE_TRANSACTIONS),
            "top_category": breakdown[0]["name"] if breakdown else "—",
        },
        transactions=PROFILE_TRANSACTIONS,
        breakdown=breakdown,
    )


# ------------------------------------------------------------------ #
# Placeholder routes — students will implement these                  #
# ------------------------------------------------------------------ #


@app.route("/expenses/add")
def add_expense():
    return "Add expense — coming in Step 7"


@app.route("/expenses/<int:id>/edit")
def edit_expense(id):
    return "Edit expense — coming in Step 8"


@app.route("/expenses/<int:id>/delete")
def delete_expense(id):
    return "Delete expense — coming in Step 9"


if __name__ == "__main__":
    app.run(debug=True, port=5001)
