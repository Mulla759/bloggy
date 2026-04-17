import os
import sqlite3
import uuid
from datetime import datetime
from functools import wraps

from dotenv import load_dotenv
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
from werkzeug.security import check_password_hash, generate_password_hash
from werkzeug.utils import secure_filename

load_dotenv()

BASE_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
DB_DIR = os.path.join(BASE_DIR, "db")
UPLOAD_DIR_DEFAULT = os.path.join(BASE_DIR, "uploads")

DATABASE_PATH_RAW = os.getenv("DATABASE_PATH", os.path.join(DB_DIR, "bloggy.sqlite3"))
UPLOAD_FOLDER_RAW = os.getenv("UPLOAD_FOLDER", UPLOAD_DIR_DEFAULT)
SECRET_KEY = os.getenv("SECRET_KEY") or os.urandom(32).hex()
MAX_CONTENT_MB = int(os.getenv("MAX_CONTENT_MB", "20"))
ALLOWED_EXTENSIONS = set(
    ext.strip().lower()
    for ext in os.getenv(
        "ALLOWED_EXTENSIONS",
        "png,jpg,jpeg,gif,webp,mp4,webm,mov",
    ).split(",")
    if ext.strip()
)

os.makedirs(DB_DIR, exist_ok=True)


def _resolve_path(path_value: str) -> str:
    if os.path.isabs(path_value):
        return path_value
    return os.path.abspath(os.path.join(BASE_DIR, path_value))


DATABASE_PATH = _resolve_path(DATABASE_PATH_RAW)
UPLOAD_FOLDER = _resolve_path(UPLOAD_FOLDER_RAW)
os.makedirs(os.path.dirname(DATABASE_PATH), exist_ok=True)
os.makedirs(UPLOAD_FOLDER, exist_ok=True)

app = Flask(__name__, template_folder=os.path.join(BASE_DIR, "templates"), static_folder=os.path.join(BASE_DIR, "static"))
app.config["SECRET_KEY"] = SECRET_KEY
app.config["MAX_CONTENT_LENGTH"] = MAX_CONTENT_MB * 1024 * 1024


# SQLite is enough here and keeps memory/CPU use low.
def get_db() -> sqlite3.Connection:
    if "db" not in g:
        g.db = sqlite3.connect(DATABASE_PATH)
        g.db.row_factory = sqlite3.Row
    return g.db


@app.teardown_appcontext
def close_db(_error: Exception | None) -> None:
    db = g.pop("db", None)
    if db is not None:
        db.close()


def init_db() -> None:
    db = sqlite3.connect(DATABASE_PATH)
    try:
        db.executescript(
            """
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                username TEXT UNIQUE NOT NULL,
                password_hash TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS posts (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                title TEXT,
                content TEXT NOT NULL,
                media_path TEXT,
                created_at TEXT NOT NULL
            );
            """
        )
        db.commit()
    finally:
        db.close()


def login_required(view_func):
    @wraps(view_func)
    def wrapped(*args, **kwargs):
        if "user_id" not in session:
            return redirect(url_for("login"))
        return view_func(*args, **kwargs)

    return wrapped


def is_allowed_file(filename: str, mimetype: str) -> bool:
    if "." not in filename:
        return False
    ext = filename.rsplit(".", 1)[1].lower()
    if ext not in ALLOWED_EXTENSIONS:
        return False
    return mimetype.startswith("image/") or mimetype.startswith("video/")


def media_kind(media_path: str | None) -> str | None:
    if not media_path:
        return None
    ext = media_path.rsplit(".", 1)[-1].lower()
    image_exts = {"png", "jpg", "jpeg", "gif", "webp"}
    video_exts = {"mp4", "webm", "mov"}
    if ext in image_exts:
        return "image"
    if ext in video_exts:
        return "video"
    return None


def create_admin_user(username: str, password: str) -> None:
    db = sqlite3.connect(DATABASE_PATH)
    try:
        db.execute(
            "INSERT INTO users (username, password_hash) VALUES (?, ?)",
            (username, generate_password_hash(password)),
        )
        db.commit()
    finally:
        db.close()


@app.cli.command("init-db")
def init_db_command() -> None:
    init_db()
    print("Database initialized.")


@app.cli.command("create-admin")
def create_admin_command() -> None:
    init_db()
    username = os.getenv("ADMIN_USERNAME")
    password = os.getenv("ADMIN_PASSWORD")

    if not username or not password:
        print("Set ADMIN_USERNAME and ADMIN_PASSWORD in .env before running create-admin.")
        return

    db = sqlite3.connect(DATABASE_PATH)
    try:
        existing = db.execute(
            "SELECT id FROM users WHERE username = ?", (username,)
        ).fetchone()
        if existing:
            print("Admin user already exists.")
            return
    finally:
        db.close()

    create_admin_user(username, password)
    print("Admin user created.")


@app.route("/")
def home():
    db = get_db()
    rows = db.execute(
        "SELECT id, title, content, media_path, created_at FROM posts ORDER BY datetime(created_at) DESC"
    ).fetchall()

    posts = []
    for row in rows:
        posts.append(
            {
                "id": row["id"],
                "title": row["title"],
                "content": row["content"],
                "media_path": row["media_path"],
                "media_type": media_kind(row["media_path"]),
                "created_at": datetime.fromisoformat(row["created_at"]),
            }
        )

    return render_template("home.html", posts=posts)


@app.route("/uploads/<path:filename>")
def uploaded_file(filename: str):
    return send_from_directory(UPLOAD_FOLDER, filename)


@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "")

        db = get_db()
        user = db.execute(
            "SELECT id, username, password_hash FROM users WHERE username = ?", (username,)
        ).fetchone()

        if user and check_password_hash(user["password_hash"], password):
            session.clear()
            session["user_id"] = user["id"]
            session["username"] = user["username"]
            return redirect(url_for("admin"))

        flash("Invalid username or password.")

    return render_template("login.html")


@app.route("/logout", methods=["POST"])
def logout():
    session.clear()
    return redirect(url_for("home"))


@app.route("/admin", methods=["GET", "POST"])
@login_required
def admin():
    if request.method == "POST":
        title = request.form.get("title", "").strip()
        content = request.form.get("content", "").strip()
        media = request.files.get("media")
        media_path = None

        if not content:
            flash("Content is required.")
            return redirect(url_for("admin"))

        if media and media.filename:
            if not is_allowed_file(media.filename, media.mimetype):
                flash("Only image/video files are allowed.")
                return redirect(url_for("admin"))

            safe_name = secure_filename(media.filename)
            ext = safe_name.rsplit(".", 1)[1].lower()
            unique_name = f"{uuid.uuid4().hex}.{ext}"
            dest = os.path.join(UPLOAD_FOLDER, unique_name)
            media.save(dest)
            media_path = unique_name

        db = get_db()
        db.execute(
            "INSERT INTO posts (title, content, media_path, created_at) VALUES (?, ?, ?, ?)",
            (
                title or None,
                content,
                media_path,
                datetime.utcnow().isoformat(timespec="seconds"),
            ),
        )
        db.commit()

        flash("Post published.")
        return redirect(url_for("home"))

    return render_template("admin.html")


init_db()

if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5000)
