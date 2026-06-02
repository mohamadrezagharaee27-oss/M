import os
import sqlite3
from flask import Flask, render_template, request, redirect, session, jsonify
from flask_socketio import SocketIO, emit, join_room
from datetime import datetime

app = Flask(__name__)
app.secret_key = "MG_SECRET"

socketio = SocketIO(app, cors_allowed_origins="*")

DB = "mg.db"

UPLOAD_FOLDER = "uploads"
os.makedirs(UPLOAD_FOLDER, exist_ok=True)


# ---------------- DATABASE ----------------
def init_db():
    conn = sqlite3.connect(DB)
    c = conn.cursor()

    c.execute("""
    CREATE TABLE IF NOT EXISTS users (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        username TEXT UNIQUE
    )
    """)

    c.execute("""
    CREATE TABLE IF NOT EXISTS messages (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user TEXT,
        text TEXT,
        room TEXT,
        time TEXT
    )
    """)

    conn.commit()
    conn.close()

init_db()


# ---------------- HELPERS ----------------
def room_name(u1, u2):
    return "_".join(sorted([u1, u2]))


# ---------------- ROUTES ----------------
@app.route("/")
def home():
    if "username" in session:
        return redirect("/chat")
    return render_template("login.html")


@app.route("/login", methods=["POST"])
def login():
    username = request.form.get("username")

    if not username:
        return redirect("/")

    session["username"] = username

    conn = sqlite3.connect(DB)
    c = conn.cursor()

    try:
        c.execute("INSERT INTO users (username) VALUES (?)", (username,))
        conn.commit()
    except:
        pass

    conn.close()

    return redirect("/chat")


@app.route("/chat")
def chat():
    if "username" not in session:
        return redirect("/")
    return render_template("chat.html", username=session["username"])


@app.route("/users")
def users():
    conn = sqlite3.connect(DB)
    c = conn.cursor()
    c.execute("SELECT username FROM users")
    data = [r[0] for r in c.fetchall()]
    conn.close()
    return jsonify(data)


@app.route("/history/<room>")
def history(room):
    conn = sqlite3.connect(DB)
    c = conn.cursor()

    c.execute("SELECT user, text, time FROM messages WHERE room=? ORDER BY id", (room,))
    data = [{"user": r[0], "text": r[1], "time": r[2]} for r in c.fetchall()]

    conn.close()
    return jsonify(data)


# ---------------- SOCKET ----------------
@socketio.on("join")
def join(data):
    join_room(data["room"])


@socketio.on("send_message")
def send_message(data):

    msg = {
        "user": data["user"],
        "text": data["text"],
        "room": data["room"],
        "time": datetime.now().strftime("%H:%M")
    }

    conn = sqlite3.connect(DB)
    c = conn.cursor()

    c.execute("""
        INSERT INTO messages (user, text, room, time)
        VALUES (?, ?, ?, ?)
    """, (msg["user"], msg["text"], msg["room"], msg["time"]))

    conn.commit()
    conn.close()

    emit("receive_message", msg, room=msg["room"])


# ---------------- RUN ----------------
if __name__ == "__main__":
    socketio.run(app, host="0.0.0.0", port=port, debug=True)