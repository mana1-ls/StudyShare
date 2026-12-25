STUDYSHARE - PUBLIC ONLINE NOTES SHARING PORTAL
Classroom-ready practical MVP | Python + Flask + SQLite

WHAT IT DOES
- Public home page: anyone can search and view approved notes.
- Student and teacher registration from different colleges.
- Logged-in users can upload PDF notes.
- Every new upload is PENDING until an administrator approves it.
- Logged-in users can download approved PDFs.
- Admin dashboard: review, approve, reject, delete notes; see users and download totals.
- Search by keywords, branch and subject.
- Download history and download counters.

WINDOWS LOCAL SETUP
1. Extract this ZIP.
2. Open the folder in VS Code.
3. Terminal > New Terminal.
4. Run:
   python -m venv venv
   venv\Scripts\activate
   python -m pip install -r requirements.txt
   python app.py
5. Open Chrome: http://127.0.0.1:5000

FIRST ADMIN ACCOUNT (DEMO ONLY)
Email: admin@studyshare.local
Password: ChangeMe@123

IMPORTANT ADMIN SETUP
Before public deployment, set a strong SECRET_KEY, ADMIN_EMAIL and ADMIN_PASSWORD
as environment variables BEFORE the first run. The default admin is only for local
demonstration. If the database has already been created, changing ADMIN_PASSWORD
does not change the existing account password. Change it through a proper password
reset/admin process or recreate the demo database.

PROJECT STRUCTURE
app.py                  Flask routes, authentication, database and upload logic
studyshare.db           SQLite database (auto-created)
private_uploads/        Uploaded PDFs (not directly public)
templates/              HTML pages
static/style.css        Responsive design
requirements.txt        Python dependency list

DATABASE TABLES
users: id, full_name, email, password_hash, role, college, branch, created_at
notes: id, title, subject, branch, semester, description, stored_name,
       original_name, uploader_id, status, uploaded_at, downloads
downloads: id, note_id, user_id, downloaded_at

SECURITY INCLUDED
- Password hashes (Werkzeug)
- Parameterized SQL queries
- Random server-side file names
- PDF extension and PDF signature check
- 10 MB upload limit
- Uploads stored outside static/public web folder
- Admin-only moderation routes
- Session cookie HttpOnly and SameSite
- Basic security response headers
- Download requires login and approved status

LIMITATIONS / BEFORE REAL INTERNET LAUNCH
This is a functional educational MVP, not a fully hardened commercial service.
Before exposing it to the public internet:
- Deploy behind HTTPS using a production WSGI server (not Flask's development server).
- Set a long random SECRET_KEY and COOKIE_SECURE=1.
- Add CSRF protection (e.g. Flask-WTF), email verification and password reset.
- Add antivirus/malware scanning and stronger PDF content inspection.
- Add rate limiting, logging, backups, monitoring and privacy/terms pages.
- Restrict admin account creation; never share admin credentials.
- Review copyright permissions before sharing notes.
- Use managed PostgreSQL/object storage for larger multi-college traffic.
- Add pagination and moderation audit logs for scale.

DEMO FLOW
1. Register Student A with college and branch.
2. Register Teacher B using a different email.
3. Log in as Student A and upload a PDF.
4. Open My Uploads: status should show Pending.
5. Log out and log in as admin.
6. Open Admin dashboard and approve the pending note.
7. Open the public home page: approved note is visible.
8. Log in as another account and download it.
9. Admin dashboard download count should increase.

To stop local server: press CTRL+C in terminal.
