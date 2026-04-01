import os
from pathlib import Path
import sqlite3

from flask import Flask, render_template, request, redirect, url_for, session

app = Flask(__name__)
app.secret_key = os.environ.get("SECRET_KEY", "change-this-secret-key")

BASE_DIR = Path(__file__).resolve().parent
DATABASE_PATH = BASE_DIR / "database.db"
ADMIN_USERNAME = os.environ.get("ADMIN_USERNAME", "admin")
ADMIN_PASSWORD = os.environ.get("ADMIN_PASSWORD", "church123")


def get_db_connection():
    conn = sqlite3.connect(DATABASE_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def is_admin_logged_in():
    return bool(session.get("admin_logged_in"))


def init_db():
    with get_db_connection() as conn:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS bookings (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                phone TEXT NOT NULL,
                visitor_type TEXT,
                payment_method TEXT,
                paid INTEGER NOT NULL DEFAULT 0,
                arrived INTEGER NOT NULL DEFAULT 0
            )
            """
        )

        existing_columns = {
            row["name"] for row in conn.execute("PRAGMA table_info(bookings)").fetchall()
        }

        if "visitor_type" not in existing_columns:
            conn.execute("ALTER TABLE bookings ADD COLUMN visitor_type TEXT")

        if "payment_method" not in existing_columns:
            conn.execute("ALTER TABLE bookings ADD COLUMN payment_method TEXT")

        conn.commit()


init_db()


# Home page
@app.route("/")
def home():
    return render_template("index.html")


# Booking form page
@app.route("/booking")
def booking():
    return render_template("bookings.html")


# Admin login page
@app.route("/admin/login", methods=["GET", "POST"])
def admin_login():
    if is_admin_logged_in():
        return redirect(url_for("admin"))

    error = None
    if request.method == "POST":
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "")

        if username == ADMIN_USERNAME and password == ADMIN_PASSWORD:
            session["admin_logged_in"] = True
            session["admin_user"] = username
            return redirect(url_for("admin"))

        error = "Invalid username or password."

    return render_template("admin_login.html", error=error)


# Handle form submission
@app.route("/book", methods=["POST"])
def book():
    name = request.form.get("name", "").strip()
    phone = request.form.get("phone", "").strip()
    visitor_type = request.form.get("visitor_type", "").strip()
    payment_method = request.form.get("payment_method", "").strip()

    if not name or not phone:
        return "Name and phone are required.", 400

    allowed_visitor_types = {"", "first_time", "returning"}
    allowed_payment_methods = {"", "cash", "card"}

    if visitor_type not in allowed_visitor_types:
        return "Invalid visitor type selected.", 400

    if payment_method not in allowed_payment_methods:
        return "Invalid payment method selected.", 400

    with get_db_connection() as conn:
        conn.execute(
            """
            INSERT INTO bookings (name, phone, visitor_type, payment_method, paid, arrived)
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            (name, phone, visitor_type or None, payment_method or None, 0, 0),
        )
        conn.commit()

    return redirect(url_for("success"))


# Success page
@app.route("/success")
def success():
    return "Booking successful! Your information has been saved."


# Admin page
@app.route("/admin")
def admin():
    if not is_admin_logged_in():
        return redirect(url_for("admin_login"))

    with get_db_connection() as conn:
        bookings = conn.execute(
            """
            SELECT id, name, phone, visitor_type, payment_method, paid, arrived
            FROM bookings
            ORDER BY id DESC
            """
        ).fetchall()

    present_count = sum(1 for booking in bookings if booking["arrived"])
    totals = {
        "total": len(bookings),
        "present": present_count,
        "absent": len(bookings) - present_count,
    }

    return render_template(
        "admin.html",
        bookings=bookings,
        totals=totals,
        admin_user=session.get("admin_user", ADMIN_USERNAME),
    )


@app.route("/admin/update/<int:booking_id>", methods=["POST"])
def update_booking(booking_id):
    if not is_admin_logged_in():
        return redirect(url_for("admin_login"))

    arrived = 1 if request.form.get("arrived") == "on" else 0
    paid = 1 if request.form.get("paid") == "on" else 0

    with get_db_connection() as conn:
        conn.execute(
            "UPDATE bookings SET arrived = ?, paid = ? WHERE id = ?",
            (arrived, paid, booking_id),
        )
        conn.commit()

    return redirect(url_for("admin"))


@app.route("/admin/logout", methods=["POST"])
def admin_logout():
    session.clear()
    return redirect(url_for("admin_login"))


if __name__ == "__main__":
    app.run(debug=True)