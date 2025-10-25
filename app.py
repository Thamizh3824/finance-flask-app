import os
import io
import base64
import logging
from logging.handlers import RotatingFileHandler
from datetime import datetime
from flask import Flask, render_template, request, redirect, url_for, flash, session
from flask_mail import Mail, Message
from itsdangerous import URLSafeTimedSerializer, SignatureExpired, BadSignature
from models import db, User, Transaction
import matplotlib
matplotlib.use('Agg')  # Non-GUI backend for web apps
import matplotlib.pyplot as plt
import pandas as pd
from dotenv import load_dotenv

load_dotenv()

# ---------------- APP SETUP ----------------
app = Flask(__name__)
app.secret_key = os.environ.get("SECRET_KEY", "supersecretkey")

# Database
app.config["SQLALCHEMY_DATABASE_URI"] = "sqlite:///finance.db"
app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False
db.init_app(app)

# ---------------- Flask-Mail Setup ----------------
MAIL_USERNAME = os.environ.get('MAIL_USERNAME')
MAIL_PASSWORD = os.environ.get('MAIL_PASSWORD')

if not MAIL_USERNAME or not MAIL_PASSWORD:
    raise RuntimeError("Set MAIL_USERNAME and MAIL_PASSWORD in .env file")

app.config.update(
    MAIL_SERVER='smtp.gmail.com',
    MAIL_PORT=587,
    MAIL_USE_TLS=True,
    MAIL_USERNAME=MAIL_USERNAME,
    MAIL_PASSWORD=MAIL_PASSWORD,
    MAIL_DEFAULT_SENDER=("Finance App", MAIL_USERNAME)
)
mail = Mail(app)
s = URLSafeTimedSerializer(app.secret_key)

# ---------------- LOGGING ----------------
if not os.path.exists("logs"):
    os.mkdir("logs")

# File Handler
file_handler = RotatingFileHandler("logs/app.log", maxBytes=10240, backupCount=5)
file_handler.setFormatter(logging.Formatter(
    '%(asctime)s %(levelname)s: %(message)s [in %(pathname)s:%(lineno)d]'
))
file_handler.setLevel(logging.INFO)

# Console Handler (for Codespaces)
console_handler = logging.StreamHandler()
console_handler.setLevel(logging.INFO)
console_handler.setFormatter(logging.Formatter('%(asctime)s %(levelname)s: %(message)s'))

# Attach both handlers
app.logger.addHandler(file_handler)
app.logger.addHandler(console_handler)
app.logger.setLevel(logging.INFO)  # 🔥 Ensure INFO and above get logged

app.logger.info("Logging system initialized successfully!")


# ---------------- DB INIT ----------------
with app.app_context():
    db.create_all()

# ---------------- HELPERS ----------------
def is_logged_in():
    return "user_id" in session

def current_user():
    if "user_id" in session:
        return db.session.get(User, session["user_id"])
    return None

# ---------------- ROUTES ----------------
@app.route("/")
def index():
    if not is_logged_in():
        return redirect(url_for("login"))
    return render_template("index.html", user=current_user())

# -------- REGISTER --------
@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        username = request.form.get("username", "").strip()
        email = request.form.get("email", "").strip()
        password = request.form.get("password", "")

        if not username or not email or not password:
            flash("All fields are required!", "error")
            return redirect(url_for("register"))

        if User.query.filter_by(email=email).first():
            flash("Email already registered!", "error")
            return redirect(url_for("register"))

        try:
            user = User(username=username, email=email)
            user.set_password(password)
            db.session.add(user)
            db.session.commit()
            flash("Registration successful! Please log in.", "success")
            return redirect(url_for("login"))
        except Exception as e:
            db.session.rollback()
            app.logger.error(f"Registration error: {e}")
            flash("Unexpected error occurred. Try again.", "error")
            return redirect(url_for("register"))

    return render_template("register.html")

# -------- LOGIN --------
@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        email = request.form.get("email")
        password = request.form.get("password")

        user = User.query.filter_by(email=email).first()
        if user and user.check_password(password):
            session["user_id"] = user.id
            flash("Login successful!", "success")
            return redirect(url_for("index"))
        else:
            flash("Invalid email or password.", "error")
    return render_template("login.html")

# -------- LOGOUT --------
@app.route("/logout")
def logout():
    session.clear()
    flash("You have logged out.", "info")
    return redirect(url_for("login"))

# -------- ADD TRANSACTION --------
@app.route("/add", methods=["GET", "POST"])
def add():
    if not is_logged_in():
        return redirect(url_for("login"))

    if request.method == "POST":
        try:
            date_str = request.form.get("date")
            amount_str = request.form.get("amount")
            category = request.form.get("category")
            description = request.form.get("description", "")

            if not amount_str or not category:
                flash("Please fill all required fields.", "error")
                return redirect(url_for("add"))

            try:
                amount = float(amount_str)
            except ValueError:
                flash("Invalid amount.", "error")
                return redirect(url_for("add"))

            date = datetime.strptime(date_str, "%Y-%m-%d").date() if date_str else datetime.utcnow().date()

            transaction = Transaction(
                date=date,
                amount=amount,
                category=category,
                description=description,
                user_id=session["user_id"]
            )
            db.session.add(transaction)
            db.session.commit()
            flash("Transaction added successfully!", "success")
        except Exception as e:
            db.session.rollback()
            app.logger.error(f"Add transaction error: {e}")
            flash("Error adding transaction.", "error")
        return redirect(url_for("index"))

    return render_template("add.html")

# -------- VIEW TRANSACTIONS --------
@app.route("/view", methods=["GET", "POST"])
def view():
    if not is_logged_in():
        return redirect(url_for("login"))

    transactions, total_income, total_expense, plot_url = [], 0, 0, None

    if request.method == "POST":
        try:
            start_date = datetime.strptime(request.form["start_date"], "%Y-%m-%d").date()
            end_date = datetime.strptime(request.form["end_date"], "%Y-%m-%d").date()

            transactions = Transaction.query.filter(
                Transaction.user_id == session["user_id"],
                Transaction.date >= start_date,
                Transaction.date <= end_date
            ).all()

            if transactions:
                df = pd.DataFrame([{
                    "date": t.date,
                    "amount": t.amount,
                    "category": t.category,
                    "description": t.description
                } for t in transactions])

                total_income = df[df["category"] == "Income"]["amount"].sum()
                total_expense = df[df["category"] == "Expense"]["amount"].sum()

                # Ensure 'date' is datetime
                df['date'] = pd.to_datetime(df['date'])
                df.set_index("date", inplace=True)
                income_df = df[df["category"] == "Income"].resample("D").sum()
                expense_df = df[df["category"] == "Expense"].resample("D").sum()

                # Plot in memory
                plt.figure(figsize=(8, 4))
                plt.plot(income_df.index, income_df["amount"], label="Income", color="g")
                plt.plot(expense_df.index, expense_df["amount"], label="Expense", color="r")
                plt.title("Income and Expense Over Time")
                plt.xlabel("Date")
                plt.ylabel("Amount")
                plt.legend()
                plt.grid(True)
                plt.tight_layout()

                img = io.BytesIO()
                plt.savefig(img, format='png')
                img.seek(0)
                plot_url = "data:image/png;base64," + base64.b64encode(img.getvalue()).decode()
                plt.close()

        except ValueError:
            flash("Invalid date format.", "error")
        except Exception as e:
            app.logger.error(f"View transaction error: {e}")
            flash("Unexpected error while fetching data.", "error")

    return render_template(
        "view.html",
        transactions=transactions,
        total_income=total_income,
        total_expense=total_expense,
        net_savings=total_income - total_expense,
        plot_url=plot_url
    )

# -------- FORGOT PASSWORD --------
@app.route("/forgot", methods=["GET", "POST"])
def forgot():
    if request.method == "POST":
        email = request.form.get("email")
        user = User.query.filter_by(email=email).first()
        if user:
            try:
                token = s.dumps(email, salt='password-reset-salt')
                reset_url = url_for('reset_password', token=token, _external=True)

                msg = Message(
                    "Password Reset Request",
                    recipients=[email],
                    sender=("Finance App", app.config['MAIL_DEFAULT_SENDER'])
                )
                msg.body = f"Click to reset your password: {reset_url}\n\nLink valid for 10 minutes."

                mail.send(msg)
                flash("Password reset link sent to your email.", "info")
                return redirect(url_for("login"))

            except Exception as e:
                app.logger.error(f"Email send error: {e}")
                flash("Failed to send email. Check your Gmail App Password and network.", "error")
        else:
            flash("No account found with that email.", "error")
    return render_template("forgot.html")

# -------- RESET PASSWORD --------
@app.route("/reset/<token>", methods=["GET", "POST"])
def reset_password(token):
    try:
        email = s.loads(token, salt='password-reset-salt', max_age=600)
    except SignatureExpired:
        flash("Reset link expired.", "error")
        return redirect(url_for("forgot"))
    except BadSignature:
        flash("Invalid reset link.", "error")
        return redirect(url_for("forgot"))

    user = User.query.filter_by(email=email).first()
    if not user:
        flash("Invalid user.", "error")
        return redirect(url_for("login"))

    if request.method == "POST":
        new_password = request.form.get("password")
        user.set_password(new_password)
        db.session.commit()
        flash("Password reset successful! Please login.", "success")
        return redirect(url_for("login"))

    return render_template("reset_password.html", email=email)

# -------- ERROR HANDLERS --------
@app.errorhandler(404)
def page_not_found(e):
    return render_template("errors/404.html"), 404

@app.errorhandler(500)
def internal_error(e):
    db.session.rollback()
    return render_template("errors/500.html"), 500

# ---------------- RUN APP ----------------
if __name__ == "__main__":
    app.run(debug=True)
