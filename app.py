import os
import random
import sqlite3
from datetime import datetime, timedelta
from pathlib import Path

from flask import (
    Flask,
    flash,
    g,
    redirect,
    render_template,
    request,
    send_from_directory,
    session,
    url_for,
)
from flask_mail import Mail, Message
from werkzeug.security import check_password_hash, generate_password_hash


BASE_DIR = Path(__file__).resolve().parent
DATABASE_PATH = BASE_DIR / "clothing_company.db"
STOCK_IMAGES_DIR = BASE_DIR / "stock images"
HOME_IMAGES_DIR = BASE_DIR / "home image"

app = Flask(__name__)
app.config["SECRET_KEY"] = "my_super_secret_key"  # Change this to a secure random value in production
app.config["MAIL_SERVER"] = os.getenv("MAIL_SERVER", "smtp.gmail.com")
app.config["MAIL_PORT"] = int(os.getenv("MAIL_PORT", "587"))
app.config["MAIL_USE_TLS"] = os.getenv("MAIL_USE_TLS", "true").lower() == "true"
app.config["MAIL_USE_SSL"] = os.getenv("MAIL_USE_SSL", "false").lower() == "true"
app.config["MAIL_USERNAME"] = "yzzaygutsire@gmail.com"
app.config["MAIL_PASSWORD"] = "biei jmug emiu wvoj"
app.config["MAIL_DEFAULT_SENDER"] = os.getenv("MAIL_DEFAULT_SENDER", app.config["MAIL_USERNAME"])
app.config["MAIL_SUPPRESS_SEND"] = os.getenv("MAIL_SUPPRESS_SEND", "false").lower() == "true"

mail = Mail(app)


def get_db() -> sqlite3.Connection:
    if "db" not in g:
        g.db = sqlite3.connect(DATABASE_PATH)
        g.db.row_factory = sqlite3.Row
    return g.db


@app.teardown_appcontext
def close_db(exception) -> None:
    db = g.pop("db", None)
    if db is not None:
        db.close()


def init_db() -> None:
    db = sqlite3.connect(DATABASE_PATH)
    cursor = db.cursor()
    cursor.execute(
        """
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            full_name TEXT NOT NULL,
            email TEXT NOT NULL UNIQUE,
            password_hash TEXT NOT NULL,
            created_at TEXT NOT NULL
        )
        """
    )
    cursor.execute(
        """
        CREATE TABLE IF NOT EXISTS verification_codes (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            email TEXT NOT NULL,
            purpose TEXT NOT NULL,
            code TEXT NOT NULL,
            expires_at TEXT NOT NULL,
            created_at TEXT NOT NULL
        )
        """
    )
    db.commit()
    db.close()


def generate_code(length: int = 6) -> str:
    return "".join(str(random.randint(0, 9)) for _ in range(length))


def save_verification_code(email: str, purpose: str, code: str) -> None:
    db = get_db()
    db.execute(
        "DELETE FROM verification_codes WHERE email = ? AND purpose = ?",
        (email.lower(), purpose),
    )
    expires_at = (datetime.utcnow() + timedelta(minutes=10)).isoformat()
    db.execute(
        """
        INSERT INTO verification_codes (email, purpose, code, expires_at, created_at)
        VALUES (?, ?, ?, ?, ?)
        """,
        (email.lower(), purpose, code, expires_at, datetime.utcnow().isoformat()),
    )
    db.commit()


def send_verification_email(email: str, code: str, purpose: str) -> bool:
    title = "Registration Verification" if purpose == "register" else "Login Verification"
    msg = Message(
        subject=f"Atelier Vogue - {title} Code",
        recipients=[email],
    )
    msg.body = (
        f"Your Atelier Vogue verification code is: {code}\n\n"
        "This code expires in 10 minutes."
    )
    try:
        mail.send(msg)
        return True
    except Exception:
        return False


def validate_code(email: str, purpose: str, code: str) -> bool:
    db = get_db()
    row = db.execute(
        """
        SELECT id, code, expires_at FROM verification_codes
        WHERE email = ? AND purpose = ?
        ORDER BY id DESC LIMIT 1
        """,
        (email.lower(), purpose),
    ).fetchone()

    if not row:
        return False

    if datetime.utcnow() > datetime.fromisoformat(row["expires_at"]):
        db.execute("DELETE FROM verification_codes WHERE id = ?", (row["id"],))
        db.commit()
        return False

    if row["code"] != code:
        return False

    db.execute("DELETE FROM verification_codes WHERE id = ?", (row["id"],))
    db.commit()
    return True


@app.route("/")
def index():
    if session.get("user_id"):
        return redirect(url_for("dashboard"))
    home_image_url = url_for(
        "home_image", filename="4d50d02a44a6a72b71692e324679238a.jpg"
    )
    return render_template("index.html", home_image_url=home_image_url)


@app.get("/register-page")
def register_page():
    return render_template("register.html")


@app.get("/login-page")
def login_page():
    return render_template("login.html")


@app.post("/register")
def register_start():
    full_name = request.form.get("full_name", "").strip()
    email = request.form.get("email", "").strip().lower()
    password = request.form.get("password", "")

    if not full_name or not email or not password:
        flash("Please complete all registration fields.", "error")
        return redirect(url_for("register_page"))

    if len(password) < 8:
        flash("Password must be at least 8 characters.", "error")
        return redirect(url_for("register_page"))

    db = get_db()
    existing_user = db.execute(
        "SELECT id FROM users WHERE email = ?", (email,)
    ).fetchone()
    if existing_user:
        flash("An account with this email already exists.", "error")
        return redirect(url_for("register_page"))

    code = generate_code()
    save_verification_code(email, "register", code)

    if not send_verification_email(email, code, "register"):
        flash("Unable to send verification email. Please check your mail settings.", "error")
        return redirect(url_for("register_page"))

    session["pending_register"] = {
        "full_name": full_name,
        "email": email,
        "password_hash": generate_password_hash(password),
    }
    flash("Verification code sent to your email.", "success")
    return redirect(url_for("verify_register"))


@app.route("/verify-register", methods=["GET", "POST"])
def verify_register():
    pending = session.get("pending_register")
    if not pending:
        flash("No registration verification in progress.", "error")
        return redirect(url_for("index"))

    if request.method == "POST":
        code = request.form.get("code", "").strip()
        if not validate_code(pending["email"], "register", code):
            flash("Invalid or expired verification code.", "error")
            return render_template("verify.html", mode="register", email=pending["email"])

        db = get_db()
        cursor = db.execute(
            """
            INSERT INTO users (full_name, email, password_hash, created_at)
            VALUES (?, ?, ?, ?)
            """,
            (
                pending["full_name"],
                pending["email"],
                pending["password_hash"],
                datetime.utcnow().isoformat(),
            ),
        )
        db.commit()

        session.pop("pending_register", None)
        session["user_id"] = cursor.lastrowid
        session.pop("pending_login", None)
        flash("Registration complete. You are now signed in.", "success")
        return redirect(url_for("dashboard"))

    return render_template("verify.html", mode="register", email=pending["email"])


@app.post("/login")
def login_start():
    email = request.form.get("email", "").strip().lower()
    password = request.form.get("password", "")

    if not email or not password:
        flash("Please provide email and password.", "error")
        return redirect(url_for("login_page"))

    db = get_db()
    user = db.execute(
        "SELECT id, full_name, email, password_hash FROM users WHERE email = ?",
        (email,),
    ).fetchone()

    if not user or not check_password_hash(user["password_hash"], password):
        flash("Invalid login credentials.", "error")
        return redirect(url_for("login_page"))

    code = generate_code()
    save_verification_code(email, "login", code)

    if not send_verification_email(email, code, "login"):
        flash("Unable to send login code. Please check your mail settings.", "error")
        return redirect(url_for("login_page"))

    session["pending_login"] = {"user_id": user["id"], "email": email}
    flash("A login verification code has been sent to your email.", "success")
    return redirect(url_for("verify_login"))


@app.route("/verify-login", methods=["GET", "POST"])
def verify_login():
    pending = session.get("pending_login")
    if not pending:
        flash("No login verification in progress.", "error")
        return redirect(url_for("index"))

    if request.method == "POST":
        code = request.form.get("code", "").strip()
        if not validate_code(pending["email"], "login", code):
            flash("Invalid or expired verification code.", "error")
            return render_template("verify.html", mode="login", email=pending["email"])

        session["user_id"] = pending["user_id"]
        session.pop("pending_login", None)
        flash("Login successful.", "success")
        return redirect(url_for("dashboard"))

    return render_template("verify.html", mode="login", email=pending["email"])


@app.get("/resend-code/<mode>")
def resend_code(mode: str):
    if mode not in {"register", "login"}:
        flash("Unknown verification mode.", "error")
        return redirect(url_for("index"))

    pending_key = "pending_register" if mode == "register" else "pending_login"
    pending = session.get(pending_key)
    if not pending:
        flash("No verification flow in progress.", "error")
        return redirect(url_for("index"))

    email = pending["email"]
    code = generate_code()
    save_verification_code(email, mode, code)

    if not send_verification_email(email, code, mode):
        flash("Unable to resend verification code.", "error")
    else:
        flash("Verification code resent.", "success")

    return redirect(url_for("verify_register" if mode == "register" else "verify_login"))


@app.get("/dashboard")
def dashboard():
    user_id = session.get("user_id")
    if not user_id:
        flash("Please sign in first.", "error")
        return redirect(url_for("index"))

    db = get_db()
    user = db.execute(
        "SELECT id, full_name, email, created_at FROM users WHERE id = ?",
        (user_id,),
    ).fetchone()
    if not user:
        session.pop("user_id", None)
        flash("Session expired. Please log in again.", "error")
        return redirect(url_for("index"))

    sale_items = [
        {
            "name": "Black Suede Street Sneakers",
            "category": "Footwear",
            "price": "$138",
            "old_price": "$179",
            "accent": "linear-gradient(135deg, #2b4e49, #132825)",
            "image_url": url_for("stock_image", filename="0a6faf6aef815c9c36bf9b8ced5884f3.jpg"),
            "source": "Local stock",
        },
        {
            "name": "Blue Court Low Sneakers",
            "category": "Footwear",
            "price": "$152",
            "old_price": "$210",
            "accent": "linear-gradient(135deg, #7c5a3a, #34261b)",
            "image_url": url_for("stock_image", filename="0ac46252-3bd2-4514-bffc-2d3ebdb4812b.jpeg"),
            "source": "Local stock",
        },
        {
            "name": "Chunky Sole Chelsea Boots",
            "category": "Footwear",
            "price": "$184",
            "old_price": "$249",
            "accent": "linear-gradient(135deg, #4d5658, #1f2425)",
            "image_url": url_for("stock_image", filename="45c00af982ab7d373d9262575034fd21.jpg"),
            "source": "Local stock",
        },
        {
            "name": "Green Wave Runner Sneakers",
            "category": "Footwear",
            "price": "$168",
            "old_price": "$229",
            "accent": "linear-gradient(135deg, #8c9f97, #2f3f39)",
            "image_url": url_for("stock_image", filename="45d74ea93803840a57c5aa3b453d2a73.jpg"),
            "source": "Local stock",
        },
        {
            "name": "Patchwork Desert Dunk Sneakers",
            "category": "Footwear",
            "price": "$229",
            "old_price": "$289",
            "accent": "linear-gradient(135deg, #5d4635, #261a11)",
            "image_url": url_for("stock_image", filename="5c775248e573ae7e6d97d2c3dda6afc8.jpg"),
            "source": "Local stock",
        },
        {
            "name": "Platform Chelsea Ankle Boots",
            "category": "Footwear",
            "price": "$176",
            "old_price": "$238",
            "accent": "linear-gradient(135deg, #3f3f46, #17171a)",
            "image_url": url_for("stock_image", filename="5ca7862de192f61589e17a41db41cc30.jpg"),
            "source": "Local stock",
        },
        {
            "name": "Belted Pleated Wide-Leg Trousers",
            "category": "Bottoms",
            "price": "$96",
            "old_price": "$148",
            "accent": "linear-gradient(135deg, #6a4d39, #2c1f16)",
            "image_url": url_for("stock_image", filename="66e92dd7b2ee256f55a7d469924b07b8.jpg"),
            "source": "Local stock",
        },
        {
            "name": "Black Contrast Stitch Derby Shoes",
            "category": "Footwear",
            "price": "$144",
            "old_price": "$199",
            "accent": "linear-gradient(135deg, #3f4348, #1f2327)",
            "image_url": url_for("stock_image", filename="7f57cabb77b9695dd5f0a69f61388a89.jpg"),
            "source": "Local stock",
        },
        {
            "name": "Mixed Metal Logo Ring Set",
            "category": "Accessories",
            "price": "$118",
            "old_price": "$169",
            "accent": "linear-gradient(135deg, #6f5a4c, #2d231d)",
            "image_url": url_for("stock_image", filename="8ab21e3f-c50d-4c26-833e-d97a3ee92fc0.jfif"),
            "source": "Local stock",
        },
        {
            "name": "Neon Lime Skate Sneakers",
            "category": "Footwear",
            "price": "$159",
            "old_price": "$219",
            "accent": "linear-gradient(135deg, #4b6672, #22313a)",
            "image_url": url_for("stock_image", filename="8cde6518d29f4902ee1e260af519048d.jpg"),
            "source": "Local stock",
        },
        {
            "name": "Strap Platform Combat Boots",
            "category": "Footwear",
            "price": "$212",
            "old_price": "$278",
            "accent": "linear-gradient(135deg, #7e6f5d, #3a3229)",
            "image_url": url_for("stock_image", filename="9c47c3b2d2bb2ca11bf43686a43c11c6.jpg"),
            "source": "Local stock",
        },
        {
            "name": "Sand Parachute Cargo Pants",
            "category": "Bottoms",
            "price": "$102",
            "old_price": "$156",
            "accent": "linear-gradient(135deg, #5f6868, #2a3131)",
            "image_url": url_for("stock_image", filename="ae46856b361b749f6d487afc02b6a9b6.jpg"),
            "source": "Local stock",
        },
        {
            "name": "Asymmetrical Oversized Black Blouse",
            "category": "Tops",
            "price": "$92",
            "old_price": "$136",
            "accent": "linear-gradient(135deg, #85695a, #3a2b21)",
            "image_url": url_for("stock_image", filename="Asymmetrical Oversized Collared Blouse With Long Sleeve - Etsy.jfif"),
            "source": "Local stock",
        },
        {
            "name": "Layered Vest and Wide-Leg Set",
            "category": "Sets",
            "price": "$188",
            "old_price": "$252",
            "accent": "linear-gradient(135deg, #665560, #2b2228)",
            "image_url": url_for("stock_image", filename="b2154da7b70d6cee563d8d408b156221.jpg"),
            "source": "Local stock",
        },
        {
            "name": "Utility Cargo Jogger Pants",
            "category": "Bottoms",
            "price": "$84",
            "old_price": "$128",
            "accent": "linear-gradient(135deg, #5a4634, #281d14)",
            "image_url": url_for("stock_image", filename="bfd55bb2e165c13f23215b4872b956a2.jpg"),
            "source": "Local stock",
        },
        {
            "name": "Elastic Hem Cargo Pants",
            "category": "Bottoms",
            "price": "$78",
            "old_price": "$119",
            "accent": "linear-gradient(135deg, #454b54, #1c2026)",
            "image_url": url_for("stock_image", filename="e3da44d7a2c2681831de0119d4f39272.jpg"),
            "source": "Local stock",
        },
    ]

    return render_template("dashboard.html", user=user, sale_items=sale_items)


@app.get("/logout")
def logout():
    session.clear()
    flash("You have been logged out.", "success")
    return redirect(url_for("index"))


@app.post("/auto-logout")
def auto_logout():
    session.clear()
    return ("", 204)


@app.get("/stock-image/<path:filename>")
def stock_image(filename: str):
    return send_from_directory(STOCK_IMAGES_DIR, filename)


@app.get("/home-image/<path:filename>")
def home_image(filename: str):
    return send_from_directory(HOME_IMAGES_DIR, filename)


with app.app_context():
    init_db()


if __name__ == "__main__":
    app.run(debug=True)