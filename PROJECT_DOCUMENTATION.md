# StudyShare – Public Online Notes Sharing Portal

## 1. Abstract
StudyShare is a web-based platform for Diploma students and teachers from different colleges to share academic notes. Users register as students or teachers, upload PDF materials and track their submissions. Uploaded notes remain pending until an administrator reviews them. Approved notes appear in the public library, where visitors can search and filter by keyword, branch and subject. Registered users can download approved PDFs. The system records download activity and provides an administrator dashboard for moderation and basic statistics.

## 2. Problem statement
Study materials are often distributed through separate class groups and personal messages. Students may struggle to find older notes, and materials are not organized consistently by branch, subject or semester. A common portal can organize contributions and make approved resources discoverable across colleges.

## 3. Objectives
- Provide one searchable notes library for multiple colleges.
- Allow students and teachers to contribute PDF notes.
- Organize resources by branch, subject and semester.
- Moderate submissions before public publication.
- Track basic download activity.

## 4. User roles
- Visitor: browse approved notes and search/filter the library.
- Student: register, log in, upload PDFs, view own submission status and download approved notes.
- Teacher: same contribution and download permissions as student.
- Administrator: review, approve, reject and delete submissions; view registered members and portal statistics.

## 5. Functional requirements
1. The system shall allow student and teacher registration with name, unique email, password, college and branch.
2. The system shall authenticate users using password hashes.
3. Logged-in users shall upload PDF files with title, subject, branch, semester and description.
4. The system shall validate file extension and PDF signature and enforce a 10 MB request limit.
5. New uploads shall have Pending status.
6. Only approved notes shall appear in the public library and be downloadable.
7. Users shall search by keyword and filter by branch and subject.
8. Users shall view the status of their own uploads.
9. Administrators shall approve, reject or delete notes.
10. The system shall record downloads and update note download counts.

## 6. Non-functional requirements
- Usability: responsive pages for desktop and mobile.
- Security: password hashing, parameterized SQL, randomized stored filenames, private upload directory, role checks and basic security headers.
- Reliability: SQLite database for a small demonstration deployment.
- Maintainability: separate Flask routes, HTML templates and CSS.

## 7. Technology stack
- Front end: HTML5 and CSS3.
- Back end: Python 3 and Flask.
- Database: SQLite.
- Password security: Werkzeug password hashing.
- Development environment: VS Code and a modern browser.

## 8. Database design
### users
| Field | Type | Description |
|---|---|---|
| id | INTEGER PK | Unique user ID |
| full_name | TEXT | User's name |
| email | TEXT UNIQUE | Login email |
| password_hash | TEXT | Hashed password |
| role | TEXT | student, teacher or admin |
| college | TEXT | College name |
| branch | TEXT | Diploma branch |
| created_at | TEXT | Registration time |

### notes
| Field | Type | Description |
|---|---|---|
| id | INTEGER PK | Unique note ID |
| title | TEXT | Notes title |
| subject | TEXT | Subject name |
| branch | TEXT | Branch |
| semester | TEXT | Semester/year |
| description | TEXT | Short details |
| stored_name | TEXT UNIQUE | Random server filename |
| original_name | TEXT | Download filename |
| uploader_id | INTEGER FK | User who uploaded |
| status | TEXT | pending, approved or rejected |
| uploaded_at | TEXT | Submission time |
| downloads | INTEGER | Download count |

### downloads
| Field | Type | Description |
|---|---|---|
| id | INTEGER PK | Download record ID |
| note_id | INTEGER FK | Downloaded note |
| user_id | INTEGER FK | User who downloaded |
| downloaded_at | TEXT | Download time |

## 9. Entity relationships
- One user can upload many notes (users.id → notes.uploader_id).
- One note can have many download records (notes.id → downloads.note_id).
- One user can have many download records (users.id → downloads.user_id).

## 10. Data flow
Visitor opens portal → searches approved notes → selects a note → logs in if required → downloads PDF → system records download.
Contributor logs in → uploads PDF and metadata → system stores it as pending → administrator reviews → approves or rejects → approved note appears in public library.

## 11. Test cases
| Test | Action | Expected result |
|---|---|---|
| TC01 | Register with valid details | Account created |
| TC02 | Register same email again | Duplicate email warning |
| TC03 | Login with correct password | User logged in |
| TC04 | Login with wrong password | Error shown |
| TC05 | Upload a valid PDF | Upload saved as Pending |
| TC06 | Upload a non-PDF file | Rejected with validation message |
| TC07 | Visitor searches approved notes | Matching notes shown |
| TC08 | User tries to download pending note | Not available |
| TC09 | Admin approves pending note | Note appears publicly |
| TC10 | Logged-in user downloads approved note | PDF downloads and counter increases |
| TC11 | Non-admin opens admin dashboard | HTTP 403 access denied |
| TC12 | Admin deletes a note | Database record and stored file deleted |

## 12. Demonstration script
1. Open the home page and explain the public notes library.
2. Register a student account with a test college and branch.
3. Register a teacher account using a different email.
4. Log in as the student and upload a small, permitted sample PDF.
5. Open My Uploads and show Pending status.
6. Log in as admin using the demo credentials from README.txt.
7. Approve the pending note from Admin Dashboard.
8. Return to the public home page and search for the subject.
9. Log in as a second user and download the approved PDF.
10. Return to admin dashboard and show download statistics.
11. Demonstrate rejection and deletion using a disposable test note.

## 13. Limitations and future scope
This package is a functional educational MVP. Before a real public internet launch, add CSRF protection, email verification, password reset, rate limiting, antivirus scanning, audit logs, backups, privacy/terms pages, pagination, monitoring and a production database/object-storage service. Deploy behind HTTPS using a production WSGI server; do not expose Flask's built-in development server. Review copyright permission for every shared resource.

## 14. Conclusion
StudyShare demonstrates a multi-college educational resource portal with user accounts, contribution workflow, administrator moderation, searchable approved notes and download tracking. It provides a practical foundation for further development and deployment.
