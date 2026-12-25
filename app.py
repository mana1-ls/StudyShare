import os, sqlite3, uuid
from datetime import datetime, timezone
from functools import wraps
from flask import Flask, render_template, request, redirect, url_for, flash, session, abort, send_from_directory
from werkzeug.security import generate_password_hash, check_password_hash
from werkzeug.utils import secure_filename

ROOT = os.path.abspath(os.path.dirname(__file__))
DB = os.path.join(ROOT, "studyshare.db")
UPLOAD_DIR = os.path.join(ROOT, "private_uploads")
MAX_BYTES = 10 * 1024 * 1024
os.makedirs(UPLOAD_DIR, exist_ok=True)

app = Flask(__name__)
app.config.update(
    SECRET_KEY=os.environ.get("SECRET_KEY", "development-only-change-me"),
    MAX_CONTENT_LENGTH=MAX_BYTES,
    SESSION_COOKIE_HTTPONLY=True,
    SESSION_COOKIE_SAMESITE="Lax",
    # Enable this only when deployed behind HTTPS:
    SESSION_COOKIE_SECURE=os.environ.get("COOKIE_SECURE", "0") == "1",
)

def db_conn():
    conn = sqlite3.connect(DB)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys=ON")
    return conn

def now_text():
    return datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")

def init_db():
    with db_conn() as db:
        db.executescript("""
        CREATE TABLE IF NOT EXISTS users(
          id INTEGER PRIMARY KEY AUTOINCREMENT,
          full_name TEXT NOT NULL,
          email TEXT NOT NULL UNIQUE COLLATE NOCASE,
          password_hash TEXT NOT NULL,
          role TEXT NOT NULL CHECK(role IN ('student','teacher','admin')),
          college TEXT NOT NULL,
          branch TEXT NOT NULL,
          created_at TEXT NOT NULL
        );
        CREATE TABLE IF NOT EXISTS notes(
          id INTEGER PRIMARY KEY AUTOINCREMENT,
          title TEXT NOT NULL,
          subject TEXT NOT NULL,
          branch TEXT NOT NULL,
          semester TEXT NOT NULL,
          description TEXT,
          stored_name TEXT NOT NULL UNIQUE,
          original_name TEXT NOT NULL,
          uploader_id INTEGER NOT NULL REFERENCES users(id),
          status TEXT NOT NULL DEFAULT 'pending' CHECK(status IN ('pending','approved','rejected')),
          uploaded_at TEXT NOT NULL,
          downloads INTEGER NOT NULL DEFAULT 0
        );
        CREATE TABLE IF NOT EXISTS downloads(
          id INTEGER PRIMARY KEY AUTOINCREMENT,
          note_id INTEGER NOT NULL REFERENCES notes(id) ON DELETE CASCADE,
          user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
          downloaded_at TEXT NOT NULL
        );
        CREATE INDEX IF NOT EXISTS idx_notes_status ON notes(status);
        CREATE INDEX IF NOT EXISTS idx_notes_subject ON notes(subject);
        """)
        admin_email = os.environ.get("ADMIN_EMAIL", "admin@studyshare.local").strip().lower()
        admin_password = os.environ.get("ADMIN_PASSWORD", "ChangeMe@123")
        exists = db.execute("SELECT id FROM users WHERE email=?", (admin_email,)).fetchone()
        if not exists:
            db.execute("""INSERT INTO users(full_name,email,password_hash,role,college,branch,created_at)
                          VALUES(?,?,?,?,?,?,?)""",
                       ("StudyShare Administrator", admin_email,
                        generate_password_hash(admin_password), "admin", "Portal Administration", "All", now_text()))

def login_required(fn):
    @wraps(fn)
    def inner(*args, **kwargs):
        if not session.get("user_id"):
            flash("Please log in to continue.", "warning")
            return redirect(url_for("login", next=request.path))
        return fn(*args, **kwargs)
    return inner

def admin_required(fn):
    @wraps(fn)
    @login_required
    def inner(*args, **kwargs):
        if session.get("role") != "admin":
            abort(403)
        return fn(*args, **kwargs)
    return inner

def valid_pdf(file):
    # Check extension AND PDF signature. This is a basic validation, not antivirus scanning.
    return (file and file.filename and
            secure_filename(file.filename).lower().endswith(".pdf") and
            file.stream.read(5) == b"%PDF-")

@app.after_request
def security_headers(response):
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"] = "DENY"
    response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
    response.headers["Content-Security-Policy"] = "default-src 'self'; style-src 'self' 'unsafe-inline'; img-src 'self' data:; form-action 'self'; frame-ancestors 'none'"
    return response

@app.route("/")
def home():
    q = request.args.get("q", "").strip()
    branch = request.args.get("branch", "").strip()
    subject = request.args.get("subject", "").strip()
    sql = """SELECT n.*, u.full_name AS uploader, u.college AS college
             FROM notes n JOIN users u ON u.id=n.uploader_id WHERE n.status='approved'"""
    args = []
    if q:
        sql += " AND (n.title LIKE ? OR n.subject LIKE ? OR n.description LIKE ? OR u.college LIKE ?)"
        like = f"%{q}%"; args += [like, like, like, like]
    if branch:
        sql += " AND n.branch=?"; args.append(branch)
    if subject:
        sql += " AND n.subject LIKE ?"; args.append(f"%{subject}%")
    sql += " ORDER BY n.uploaded_at DESC"
    with db_conn() as db:
        notes = db.execute(sql, args).fetchall()
        branches = db.execute("SELECT DISTINCT branch FROM notes WHERE status='approved' ORDER BY branch").fetchall()
        subjects = db.execute("SELECT DISTINCT subject FROM notes WHERE status='approved' ORDER BY subject").fetchall()
    return render_template("home.html", notes=notes, q=q, branch=branch, subject=subject,
                           branches=branches, subjects=subjects)

@app.route("/register", methods=["GET","POST"])
def register():
    if request.method == "POST":
        name=request.form.get("full_name","").strip()
        email=request.form.get("email","").strip().lower()
        password=request.form.get("password","")
        role=request.form.get("role","student")
        college=request.form.get("college","").strip()
        branch=request.form.get("branch","").strip()
        if not all([name,email,password,college,branch]) or len(password)<8 or role not in ("student","teacher"):
            flash("Complete every field. Password must contain at least 8 characters.", "danger")
            return render_template("register.html")
        try:
            with db_conn() as db:
                db.execute("""INSERT INTO users(full_name,email,password_hash,role,college,branch,created_at)
                              VALUES(?,?,?,?,?,?,?)""",
                           (name,email,generate_password_hash(password),role,college,branch,now_text()))
            flash("Account created. You can now log in.", "success")
            return redirect(url_for("login"))
        except sqlite3.IntegrityError:
            flash("That email is already registered.", "danger")
    return render_template("register.html")

@app.route("/login", methods=["GET","POST"])
def login():
    if request.method=="POST":
        email=request.form.get("email","").strip().lower()
        password=request.form.get("password","")
        with db_conn() as db:
            user=db.execute("SELECT * FROM users WHERE email=?", (email,)).fetchone()
        if user and check_password_hash(user["password_hash"],password):
            session.clear()
            session["user_id"]=user["id"]; session["name"]=user["full_name"]; session["role"]=user["role"]
            flash(f"Welcome, {user['full_name']}!", "success")
            return redirect(url_for("dashboard") if user["role"]=="admin" else url_for("my_notes"))
        flash("Incorrect email or password.", "danger")
    return render_template("login.html")

@app.route("/logout")
def logout():
    session.clear()
    flash("You have logged out.", "info")
    return redirect(url_for("home"))

@app.route("/upload", methods=["GET","POST"])
@login_required
def upload():
    if request.method=="POST":
        title=request.form.get("title","").strip()
        subject=request.form.get("subject","").strip()
        branch=request.form.get("branch","").strip()
        semester=request.form.get("semester","").strip()
        description=request.form.get("description","").strip()
        file=request.files.get("pdf")
        if not all([title,subject,branch,semester,file]) or not file.filename:
            flash("Please complete all required fields and choose a PDF.", "danger")
            return render_template("upload.html")
        if not valid_pdf(file):
            flash("Only valid PDF files are accepted.", "danger")
            return render_template("upload.html")
        file.stream.seek(0)
        original=secure_filename(file.filename)[:180] or "notes.pdf"
        stored=uuid.uuid4().hex + ".pdf"
        file.save(os.path.join(UPLOAD_DIR,stored))
        with db_conn() as db:
            db.execute("""INSERT INTO notes(title,subject,branch,semester,description,stored_name,
                          original_name,uploader_id,status,uploaded_at)
                          VALUES(?,?,?,?,?,?,?,?,?,?)""",
                       (title,subject,branch,semester,description,stored,original,
                        session["user_id"],"pending",now_text()))
        flash("Notes submitted. They will appear publicly after admin approval.", "success")
        return redirect(url_for("my_notes"))
    return render_template("upload.html")

@app.route("/my-notes")
@login_required
def my_notes():
    with db_conn() as db:
        notes=db.execute("SELECT * FROM notes WHERE uploader_id=? ORDER BY id DESC",
                         (session["user_id"],)).fetchall()
    return render_template("my_notes.html",notes=notes)

@app.route("/download/<int:note_id>")
@login_required
def download(note_id):
    with db_conn() as db:
        note=db.execute("SELECT * FROM notes WHERE id=? AND status='approved'",(note_id,)).fetchone()
        if not note: abort(404)
        db.execute("INSERT INTO downloads(note_id,user_id,downloaded_at) VALUES(?,?,?)",
                   (note_id,session["user_id"],now_text()))
        db.execute("UPDATE notes SET downloads=downloads+1 WHERE id=?",(note_id,))
    return send_from_directory(UPLOAD_DIR,note["stored_name"],as_attachment=True,
                               download_name=note["original_name"],mimetype="application/pdf")

@app.route("/dashboard")
@admin_required
def dashboard():
    with db_conn() as db:
        counts={
          "users":db.execute("SELECT COUNT(*) FROM users WHERE role!='admin'").fetchone()[0],
          "pending":db.execute("SELECT COUNT(*) FROM notes WHERE status='pending'").fetchone()[0],
          "approved":db.execute("SELECT COUNT(*) FROM notes WHERE status='approved'").fetchone()[0],
          "downloads":db.execute("SELECT COUNT(*) FROM downloads").fetchone()[0]
        }
        notes=db.execute("""SELECT n.*,u.full_name uploader,u.college FROM notes n
                            JOIN users u ON u.id=n.uploader_id ORDER BY n.id DESC""").fetchall()
        users=db.execute("SELECT full_name,email,role,college,branch,created_at FROM users ORDER BY id DESC").fetchall()
    return render_template("admin.html",counts=counts,notes=notes,users=users)

@app.route("/admin/review/<int:note_id>/<decision>",methods=["POST"])
@admin_required
def review(note_id,decision):
    if decision not in ("approved","rejected"): abort(400)
    with db_conn() as db:
        note=db.execute("SELECT id FROM notes WHERE id=?",(note_id,)).fetchone()
        if not note: abort(404)
        db.execute("UPDATE notes SET status=? WHERE id=?",(decision,note_id))
    flash(f"Note {decision}.", "success")
    return redirect(url_for("dashboard"))

@app.route("/admin/delete/<int:note_id>",methods=["POST"])
@admin_required
def delete_note(note_id):
    with db_conn() as db:
        note=db.execute("SELECT stored_name FROM notes WHERE id=?",(note_id,)).fetchone()
        if note:
            path=os.path.join(UPLOAD_DIR,note["stored_name"])
            if os.path.exists(path): os.remove(path)
            db.execute("DELETE FROM notes WHERE id=?",(note_id,))
    flash("Note deleted.", "info")
    return redirect(url_for("dashboard"))

@app.errorhandler(403)
def forbidden(e): return render_template("error.html",code=403,message="Admin access only."),403
@app.errorhandler(404)
def missing(e): return render_template("error.html",code=404,message="The requested page or approved note was not found."),404
@app.errorhandler(413)
def too_large(e): return render_template("error.html",code=413,message="File is too large. Maximum upload size is 10 MB."),413

init_db()
if __name__=="__main__":
    # Local demonstration only. For public deployment use a production WSGI server.
    app.run(host="127.0.0.1",port=5000,debug=False)

-