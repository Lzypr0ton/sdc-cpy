from flask import Flask, render_template, request, redirect, url_for, session
import sqlite3
from datetime import datetime, date, timedelta

app = Flask(__name__)
import os

DB_NAME = os.path.join(app.instance_path, "liveboard.db")
os.makedirs(app.instance_path, exist_ok=True)


app.secret_key = "tata_motors_secure_key"


# ----------------------------
# DATABASE CONNECTION
# ----------------------------
def get_db():
    conn = sqlite3.connect(DB_NAME)
    conn.row_factory = sqlite3.Row
    return conn


# ----------------------------
# CREATE USERS TABLE
# ----------------------------
with get_db() as conn:
    conn.execute("""
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE,
            password TEXT,
            role TEXT
        )
    """)

    conn.execute("""
        INSERT OR IGNORE INTO users (username, password, role)
        VALUES
            ('admin', 'admin123', 'ADMIN'),
            ('viewer', 'viewer123', 'VIEW')
    """)


# ----------------------------
# INIT SCHEDULE DATABASE
# ----------------------------
def init_db():
    with get_db() as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS schedules (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                schedule_date TEXT NOT NULL,
                start_time TEXT NOT NULL,
                end_time TEXT NOT NULL,
                program_name TEXT NOT NULL,
                room_no TEXT NOT NULL,
                faculty_name TEXT NOT NULL
            )
        """)


# ----------------------------
# TEMPLATE FILTER
# ----------------------------
@app.template_filter("datetimeformat")
def datetimeformat(value, format="%A"):
    return datetime.strptime(value, "%Y-%m-%d").strftime(format)


# ----------------------------
# LIVE BOARD
# ----------------------------
@app.route("/")
@app.route("/live-board")
def liveboard():
    selected_date = request.args.get("date") or date.today().strftime("%Y-%m-%d")

    with get_db() as conn:
        rows = conn.execute("""
            SELECT *
            FROM schedules
            WHERE schedule_date = ?
            ORDER BY start_time
        """, (selected_date,)).fetchall()

    schedules = [
        {
            "id": r["id"],
            "schedule_date": r["schedule_date"],
            "start_time": datetime.strptime(r["start_time"], "%H:%M").time(),
            "end_time": datetime.strptime(r["end_time"], "%H:%M").time(),
            "program_name": r["program_name"],
            "room_no": r["room_no"],
            "faculty_name": r["faculty_name"]
        }
        for r in rows
    ]

    return render_template(
        "liveboard.html",
        schedules=schedules,
        selected_date=selected_date
    )


# ----------------------------
# ADMIN PAGE
# ----------------------------
def login_required(role=None):
    def wrapper(func):
        def inner(*args, **kwargs):
            if "user" not in session:
                return redirect(url_for("login"))

            if role and session.get("role") != role:
                return "Access Denied", 403

            return func(*args, **kwargs)
        inner.__name__ = func.__name__
        return inner
    return wrapper

@app.route("/admin", methods=["GET", "POST"])
@login_required(role="ADMIN")

def admin():

    if request.method == "POST":
        data = (
            request.form["schedule_date"],
            request.form["start_time"],
            request.form["end_time"],
            request.form["program_name"],
            request.form["room_no"],
            request.form["faculty_name"]
        )

        with get_db() as conn:
            conn.execute("""
                INSERT INTO schedules
                (schedule_date, start_time, end_time, program_name, room_no, faculty_name)
                VALUES (?, ?, ?, ?, ?, ?)
            """, data)

        return redirect(url_for("liveboard"))

    return render_template("admin.html")




# ----------------------------
# WEEKLY VIEW
# ----------------------------
from collections import defaultdict

@app.route("/weekly")
def weekly_view():
    today = date.today()
    start_week = today - timedelta(days=today.weekday())

    with get_db() as conn:
        rows = conn.execute("""
            SELECT *
            FROM schedules
            WHERE schedule_date BETWEEN ? AND ?
        """, (
            start_week.isoformat(),
            (start_week + timedelta(days=6)).isoformat()
        )).fetchall()

    timetable = {}

    for r in rows:
        day = datetime.strptime(r["schedule_date"], "%Y-%m-%d").strftime("%A")
        time_slot = f'{r["start_time"]}-{r["end_time"]}'
        timetable.setdefault(time_slot, {})[day] = r

    return render_template(
        "weekly.html",
        timetable=timetable
    )


# ----------------------------
# LOGIN
# ----------------------------
@app.route("/login", methods=["GET", "POST"])
def login():
    error = None

    if request.method == "POST":
        username = request.form["username"]
        password = request.form["password"]

        with get_db() as conn:
            user = conn.execute(
                "SELECT * FROM users WHERE username=? AND password=?",
                (username, password)
            ).fetchone()

        if user:
            session["user"] = user["username"]
            session["role"] = user["role"]
            return redirect("/admin")

        error = "Invalid username or password"

    return render_template("login.html", error=error)

# ----------------------------
# MAIN
# ----------------------------
if __name__ == "__main__":
    init_db()
    app.run(
        debug=True,
        host="0.0.0.0",
        port=int(os.environ.get("PORT", "9003"))
    )
