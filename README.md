# TaskFlow – Smart Task Management System

TaskFlow is a responsive, secure, full-stack task management web application built with **Python**, **Flask**, **SQLite**, **HTML5**, **CSS3**, and **JavaScript**.

Each registered user gets a strictly private workspace to create, edit, filter, prioritize, and track their tasks with real-time progress analytics and deadline reminders.

---

## Features

- **User Authentication**: Registration, login, logout, duplicate email prevention, Werkzeug password hashing, Flask session management, and CSRF protection.
- **Dashboard**: Statistic cards (Total, Pending, In Progress, Completed, Overdue), task completion progress bar, offline-ready HTML5 Canvas charts (status donut & priority bar chart), deadline reminders (overdue + due within 3 days), and recent tasks.
- **Task Management (CRUD)**: Create via dedicated page or Quick Add modal, view individual task details, edit existing tasks, quick inline status updates, and safe delete with confirmation modal.
- **Search, Filter, Sort & Pagination**: Search by title, filter by status/priority/category/overdue, sort by due date/priority/newest/title, switch between Table View and Card View, and paginate results cleanly.
- **Profile Management**: View account summary & completion rate, update username/email, and change password securely.
- **Modern UI & Dark Mode**: Responsive desktop sidebar & mobile slide-out drawer, persistent Light/Dark mode (`localStorage`), inline SVG icons, and friendly empty states.

---

## Project Structure

```text
taskflow/
├── app.py                  # Main Flask app, routes, auth, CSRF & validation
├── config.py               # Development & testing configuration
├── database.py             # SQLite connection & schema initialization
├── models.py               # Parameterized SQL queries scoped by user_id
├── test_app.py             # Automated unittest suite
├── requirements.txt        # Python dependencies
├── Procfile                # Production startup command (Gunicorn)
├── .gitignore              # Ignored files (venv, db, caches, secrets)
├── instance/
│   └── taskflow.db         # Created automatically on first run
├── static/
│   ├── css/style.css       # Responsive light/dark SaaS stylesheet
│   ├── js/script.js        # Theme toggle, modals, view switcher & Canvas charts
│   └── images/logo.svg     # TaskFlow brand icon
├── templates/
│   ├── base.html           # Shared sidebar/topbar layout & modals
│   ├── index.html          # Public landing page
│   ├── login.html          # Login page
│   ├── register.html       # Registration page
│   ├── dashboard.html      # Analytics dashboard
│   ├── tasks.html          # Task list, filters, card/table views & pagination
│   ├── add_task.html       # Full Add Task form
│   ├── edit_task.html      # Edit Task form
│   ├── task_detail.html    # Individual task detail view
│   ├── profile.html        # Profile & password settings
│   └── error.html          # Styled 400/403/404/500 error page
└── README.md
```

---

## Database Schema

### `users`
| Column | Type | Notes |
| --- | --- | --- |
| `id` | INTEGER | Primary key, autoincrement |
| `username` | TEXT | Required |
| `email` | TEXT | Required, `UNIQUE` |
| `password_hash` | TEXT | Hashed via `werkzeug.security` |
| `created_at` | TEXT | Default current timestamp |

### `tasks`
| Column | Type | Notes |
| --- | --- | --- |
| `id` | INTEGER | Primary key, autoincrement |
| `user_id` | INTEGER | Foreign key → `users.id` (`ON DELETE CASCADE`) |
| `title` | TEXT | Required |
| `description` | TEXT | Optional |
| `category` | TEXT | Default `'General'` |
| `priority` | TEXT | `'Low'`, `'Medium'`, or `'High'` |
| `status` | TEXT | `'Pending'`, `'In Progress'`, or `'Completed'` |
| `start_date` | TEXT | Optional (`YYYY-MM-DD`) |
| `due_date` | TEXT | Required (`YYYY-MM-DD`) |
| `created_at` | TEXT | Default current timestamp |
| `updated_at` | TEXT | Updated on edit/status change |

---

## Quick Start (Local Setup)

### 1. Navigate to the project folder
```powershell
cd taskflow
```

### 2. Create and activate a virtual environment
**Windows (PowerShell):**
```powershell
python -m venv venv
.\venv\Scripts\Activate.ps1
```
*(If your Windows `python` points to the Microsoft Store alias, run `C:\Users\LOQ\AppData\Local\Python\bin\python.exe -m venv venv` instead.)*

**macOS / Linux:**
```bash
python3 -m venv venv
source venv/bin/activate
```

### 3. Install dependencies
```powershell
pip install -r requirements.txt
```

### 4. Run the application
```powershell
python app.py
```
Open **http://127.0.0.1:5000** in your browser. The SQLite database (`instance/taskflow.db`) is created automatically on startup.

---

## Running Automated Tests

```powershell
python test_app.py
```
This runs an isolated temporary SQLite database and verifies authentication, password hashing, CSRF protection, task CRUD, date validation, filtering, overdue logic, pagination, profile updates, and strict cross-user isolation.

---

## Main Routes

| Route | Methods | Auth | Purpose |
| --- | --- | --- | --- |
| `/` | GET | Public | Landing page |
| `/register` | GET, POST | Public | Create user account |
| `/login` | GET, POST | Public | Sign in |
| `/logout` | GET, POST | Auth | Sign out & clear session |
| `/dashboard` | GET | Auth | Stats, charts, progress & reminders |
| `/tasks` | GET | Auth | Search, filter, sort, paginate tasks |
| `/tasks/add` | GET, POST | Auth | Create a new task |
| `/tasks/<id>` | GET | Auth | View single task details |
| `/tasks/edit/<id>` | GET, POST | Auth | Update an existing task |
| `/tasks/<id>/status` | POST | Auth | Quick status update |
| `/tasks/delete/<id>` | POST | Auth | Delete a task |
| `/profile` | GET, POST | Auth | Update profile info or password |

---

## Git & GitHub Workflow

```powershell
git init
git add .
git commit -m "Initial commit: complete TaskFlow full-stack app"
git branch -M main
git remote add origin https://github.com/<your-username>/taskflow.git
git push -u origin main
```

---

## Deployment Notes (Render / Railway / Gunicorn)

1. Push this repository to GitHub (`.gitignore` already excludes `venv/` and `instance/*.db`).
2. Create a new Web Service connected to your GitHub repo.
3. Set the **Build Command**: `pip install -r requirements.txt`
4. Set the **Start Command**: `gunicorn app:app` (also defined in `Procfile`).
5. Set environment variables:
   - `SECRET_KEY`: a strong random string (e.g., generated via `python -c "import secrets; print(secrets.token_hex(32))"`)
   - `FLASK_DEBUG`: `0`
   - `SESSION_COOKIE_SECURE`: `1` (when served over HTTPS)
6. Note: For persistent SQLite storage on cloud hosts with ephemeral filesystems, attach a persistent disk and point `DATABASE_PATH` to that mounted directory.
