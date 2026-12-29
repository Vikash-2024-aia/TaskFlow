"""
app.py
------
Main Flask application for TaskFlow – Smart Task Management System.
Contains routes for authentication, dashboard, task CRUD, filtering,
pagination, and profile management.
"""

from datetime import date
from functools import wraps
import math
import re
import secrets
import sqlite3

from flask import (
    Flask,
    abort,
    flash,
    g,
    redirect,
    render_template,
    request,
    session,
    url_for,
)
from werkzeug.security import check_password_hash, generate_password_hash

from config import Config
import database
import models

EMAIL_PATTERN = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


# ---------------------------------------------------------------------------
# Reusable validation & security helpers
# ---------------------------------------------------------------------------

def is_valid_email(email):
    """Basic format check for email addresses."""
    return bool(email and len(email) <= 254 and EMAIL_PATTERN.match(email))


def is_valid_date(date_str):
    """Return True if `date_str` is a valid YYYY-MM-DD calendar date."""
    try:
        date.fromisoformat(date_str)
        return True
    except (TypeError, ValueError):
        return False


def generate_csrf_token():
    """Return a per-session CSRF token, creating one if needed."""
    if "_csrf_token" not in session:
        session["_csrf_token"] = secrets.token_hex(32)
    return session["_csrf_token"]


def validate_csrf():
    """Verify the CSRF token submitted with a POST form."""
    session_token = session.get("_csrf_token")
    form_token = request.form.get("csrf_token", "")
    if not session_token or not form_token or not secrets.compare_digest(
        session_token, form_token
    ):
        abort(400, description="Invalid or missing security token. Please refresh and try again.")


def validate_task_form(form, config):
    """
    Validate fields submitted when adding or editing a task.
    Returns (cleaned_data_dict, error_message_or_None).
    """
    title = (form.get("title") or "").strip()
    description = (form.get("description") or "").strip()
    category = (form.get("category") or "").strip() or "General"
    priority = (form.get("priority") or "Medium").strip()
    status = (form.get("status") or "Pending").strip()
    start_date = (form.get("start_date") or "").strip()
    due_date = (form.get("due_date") or "").strip()

    cleaned = {
        "title": title,
        "description": description,
        "category": category,
        "priority": priority,
        "status": status,
        "start_date": start_date,
        "due_date": due_date,
    }

    if not title:
        return cleaned, "Task title is required."
    if len(title) > 120:
        return cleaned, "Task title must be 120 characters or fewer."
    if len(description) > 2000:
        return cleaned, "Description must be 2,000 characters or fewer."
    if len(category) > 50:
        return cleaned, "Category must be 50 characters or fewer."
    if priority not in config["PRIORITIES"]:
        return cleaned, "Please choose a valid priority (Low, Medium, or High)."
    if status not in config["STATUSES"]:
        return cleaned, "Please choose a valid status (Pending, In Progress, or Completed)."
    if start_date and not is_valid_date(start_date):
        return cleaned, "Start date must be a valid date (YYYY-MM-DD)."
    if not due_date or not is_valid_date(due_date):
        return cleaned, "A valid due date is required."
    if start_date and due_date < start_date:
        return cleaned, "Due date cannot be earlier than the start date."

    return cleaned, None


def get_safe_next_url(fallback_endpoint="tasks"):
    """Allow redirecting only to local relative paths (prevents open redirects)."""
    next_url = request.form.get("next") or request.args.get("next") or ""
    if next_url.startswith("/") and not next_url.startswith("//"):
        return next_url
    return url_for(fallback_endpoint)


def login_required(view):
    """Decorator that redirects anonymous visitors to the login page."""
    @wraps(view)
    def wrapped_view(*args, **kwargs):
        if g.user is None:
            flash("Please log in to access that page.", "warning")
            return redirect(url_for("login", next=request.path))
        return view(*args, **kwargs)
    return wrapped_view


# ---------------------------------------------------------------------------
# Application factory
# ---------------------------------------------------------------------------

def create_app(config_class=Config):
    """Create, configure, and return the Flask application instance."""
    app = Flask(__name__)
    app.config.from_object(config_class)

    # Initialize SQLite database & create tables automatically
    database.init_app(app)

    # Load logged-in user before every request
    @app.before_request
    def load_logged_in_user():
        user_id = session.get("user_id")
        if user_id is None:
            g.user = None
        else:
            user = models.get_user_by_id(user_id)
            if user is None:
                # Session references a deleted user — clear it cleanly
                session.clear()
                g.user = None
            else:
                g.user = user

    # Share common variables with every HTML template
    @app.context_processor
    def inject_template_globals():
        overdue_count = 0
        if g.user is not None:
            overdue_count = models.get_dashboard_data(g.user["id"])["stats"]["overdue"]
        return {
            "current_user": g.user,
            "csrf_token": generate_csrf_token,
            "priorities": app.config["PRIORITIES"],
            "statuses": app.config["STATUSES"],
            "default_categories": app.config["DEFAULT_CATEGORIES"],
            "today_str": models.today_iso(),
            "overdue_badge_count": overdue_count,
        }

    # -----------------------------------------------------------------------
    # Public routes: Landing, Register, Login, Logout
    # -----------------------------------------------------------------------

    @app.route("/")
    def index():
        """Landing page introducing TaskFlow."""
        return render_template("index.html")

    @app.route("/register", methods=["GET", "POST"])
    def register():
        """Register a new user account."""
        if g.user is not None:
            return redirect(url_for("dashboard"))

        form_data = {"username": "", "email": ""}

        if request.method == "POST":
            validate_csrf()
            username = (request.form.get("username") or "").strip()
            email = (request.form.get("email") or "").strip().lower()
            password = request.form.get("password") or ""
            confirm_password = request.form.get("confirm_password") or ""

            form_data = {"username": username, "email": email}
            error = None

            if not username or len(username) < 2:
                error = "Username must be at least 2 characters long."
            elif len(username) > 50:
                error = "Username must be 50 characters or fewer."
            elif not is_valid_email(email):
                error = "Please enter a valid email address."
            elif len(password) < 6:
                error = "Password must be at least 6 characters long."
            elif password != confirm_password:
                error = "Passwords do not match."
            elif models.get_user_by_email(email) is not None:
                error = "An account with this email already exists. Please log in instead."

            if error is None:
                try:
                    password_hash = generate_password_hash(password)
                    user_id = models.create_user(username, email, password_hash)
                    session.clear()
                    session["user_id"] = user_id
                    generate_csrf_token()
                    flash(f"Welcome to TaskFlow, {username}! Your account is ready.", "success")
                    return redirect(url_for("dashboard"))
                except sqlite3.IntegrityError:
                    error = "An account with this email already exists."

            flash(error, "danger")

        return render_template("register.html", form_data=form_data)

    @app.route("/login", methods=["GET", "POST"])
    def login():
        """Authenticate an existing user."""
        if g.user is not None:
            return redirect(url_for("dashboard"))

        form_email = ""

        if request.method == "POST":
            validate_csrf()
            email = (request.form.get("email") or "").strip().lower()
            password = request.form.get("password") or ""
            form_email = email

            if not is_valid_email(email) or not password:
                flash("Please enter both a valid email address and password.", "danger")
            else:
                user = models.get_user_by_email(email)
                if user is None or not check_password_hash(user["password_hash"], password):
                    flash("Invalid email or password. Please try again.", "danger")
                else:
                    session.clear()
                    session["user_id"] = user["id"]
                    generate_csrf_token()
                    flash(f"Welcome back, {user['username']}!", "success")
                    return redirect(get_safe_next_url("dashboard"))

        return render_template("login.html", form_email=form_email)

    @app.route("/logout", methods=["GET", "POST"])
    def logout():
        """Log out the current user and clear their session."""
        if request.method == "POST":
            validate_csrf()
        session.clear()
        flash("You have been logged out safely.", "info")
        return redirect(url_for("login"))

    # -----------------------------------------------------------------------
    # Protected routes: Dashboard
    # -----------------------------------------------------------------------

    @app.route("/dashboard")
    @login_required
    def dashboard():
        """Main SaaS dashboard with stat cards, charts, reminders, and recent tasks."""
        data = models.get_dashboard_data(g.user["id"])
        user_categories = models.get_user_categories(g.user["id"])
        return render_template(
            "dashboard.html",
            stats=data["stats"],
            recent_tasks=data["recent_tasks"],
            reminders=data["reminders"],
            chart_data=data["chart_data"],
            user_categories=user_categories,
        )

    # -----------------------------------------------------------------------
    # Protected routes: Task CRUD, search, filtering, sorting, pagination
    # -----------------------------------------------------------------------

    @app.route("/tasks")
    @login_required
    def tasks():
        """List, search, filter, sort, and paginate the current user's tasks."""
        search = (request.args.get("q") or "").strip()
        status = (request.args.get("status") or "").strip()
        priority = (request.args.get("priority") or "").strip()
        category = (request.args.get("category") or "").strip()
        sort = (request.args.get("sort") or "due_asc").strip()
        overdue_only = request.args.get("overdue") == "1" or status == "Overdue"

        try:
            page = max(1, int(request.args.get("page", 1)))
        except (TypeError, ValueError):
            page = 1

        per_page = app.config["TASKS_PER_PAGE"]
        task_list, total_count = models.get_filtered_tasks(
            user_id=g.user["id"],
            search=search,
            status=status,
            priority=priority,
            category=category,
            overdue_only=overdue_only,
            sort=sort,
            page=page,
            per_page=per_page,
        )

        total_pages = max(1, math.ceil(total_count / per_page))
        if page > total_pages:
            page = total_pages
            task_list, total_count = models.get_filtered_tasks(
                user_id=g.user["id"],
                search=search,
                status=status,
                priority=priority,
                category=category,
                overdue_only=overdue_only,
                sort=sort,
                page=page,
                per_page=per_page,
            )

        user_categories = models.get_user_categories(g.user["id"])
        has_active_filters = bool(
            search or status or priority or category or overdue_only
        )

        return render_template(
            "tasks.html",
            tasks=task_list,
            total_count=total_count,
            page=page,
            total_pages=total_pages,
            per_page=per_page,
            filters={
                "q": search,
                "status": "Overdue" if overdue_only else status,
                "priority": priority,
                "category": category,
                "sort": sort,
                "overdue": overdue_only,
            },
            user_categories=user_categories,
            has_active_filters=has_active_filters,
        )

    @app.route("/tasks/add", methods=["GET", "POST"])
    @login_required
    def add_task():
        """Create a new task for the logged-in user."""
        form_data = {
            "title": "",
            "description": "",
            "category": "Work",
            "priority": "Medium",
            "status": "Pending",
            "start_date": "",
            "due_date": models.today_iso(),
        }

        if request.method == "POST":
            validate_csrf()
            form_data, error = validate_task_form(request.form, app.config)
            if error is None:
                models.create_task(
                    user_id=g.user["id"],
                    title=form_data["title"],
                    description=form_data["description"],
                    category=form_data["category"],
                    priority=form_data["priority"],
                    status=form_data["status"],
                    start_date=form_data["start_date"],
                    due_date=form_data["due_date"],
                )
                flash(f"Task '{form_data['title']}' created successfully!", "success")
                return redirect(get_safe_next_url("tasks"))

            flash(error, "danger")

        user_categories = models.get_user_categories(g.user["id"])
        return render_template(
            "add_task.html",
            form_data=form_data,
            user_categories=user_categories,
        )

    @app.route("/tasks/<int:task_id>")
    @login_required
    def task_detail(task_id):
        """Display full details for a single task owned by the current user."""
        task = models.get_task_by_id(task_id, g.user["id"])
        if task is None:
            abort(404, description="Task not found or you do not have access to it.")
        return render_template("task_detail.html", task=task)

    @app.route("/tasks/edit/<int:task_id>", methods=["GET", "POST"])
    @login_required
    def edit_task(task_id):
        """Edit an existing task owned by the current user."""
        task = models.get_task_by_id(task_id, g.user["id"])
        if task is None:
            abort(404, description="Task not found or you do not have access to it.")

        form_data = task

        if request.method == "POST":
            validate_csrf()
            form_data, error = validate_task_form(request.form, app.config)
            if error is None:
                updated = models.update_task(
                    task_id=task_id,
                    user_id=g.user["id"],
                    title=form_data["title"],
                    description=form_data["description"],
                    category=form_data["category"],
                    priority=form_data["priority"],
                    status=form_data["status"],
                    start_date=form_data["start_date"],
                    due_date=form_data["due_date"],
                )
                if updated:
                    flash(f"Task '{form_data['title']}' updated successfully!", "success")
                    return redirect(url_for("task_detail", task_id=task_id))
                abort(404, description="Task not found.")

            flash(error, "danger")
            form_data["id"] = task_id

        user_categories = models.get_user_categories(g.user["id"])
        return render_template(
            "edit_task.html",
            task=task,
            form_data=form_data,
            user_categories=user_categories,
        )

    @app.route("/tasks/<int:task_id>/status", methods=["POST"])
    @login_required
    def update_status(task_id):
        """Quickly update a task's status from list, card, or detail view."""
        validate_csrf()
        new_status = (request.form.get("status") or "").strip()
        if new_status not in app.config["STATUSES"]:
            flash("Invalid task status selected.", "danger")
            return redirect(get_safe_next_url("tasks"))

        updated = models.update_task_status(task_id, g.user["id"], new_status)
        if not updated:
            abort(404, description="Task not found or you do not have access to it.")

        flash(f"Task status updated to '{new_status}'.", "success")
        return redirect(get_safe_next_url("tasks"))

    @app.route("/tasks/delete/<int:task_id>", methods=["POST"])
    @login_required
    def delete_task(task_id):
        """Delete a task owned by the current user (POST only)."""
        validate_csrf()
        deleted = models.delete_task(task_id, g.user["id"])
        if not deleted:
            abort(404, description="Task not found or you do not have access to it.")

        flash("Task deleted successfully.", "success")
        return redirect(get_safe_next_url("tasks"))

    # -----------------------------------------------------------------------
    # Protected routes: Profile management
    # -----------------------------------------------------------------------

    @app.route("/profile", methods=["GET", "POST"])
    @login_required
    def profile():
        """View account summary, update profile info, and change password."""
        if request.method == "POST":
            validate_csrf()
            action = request.form.get("action", "")

            if action == "update_profile":
                username = (request.form.get("username") or "").strip()
                email = (request.form.get("email") or "").strip().lower()

                if not username or len(username) < 2:
                    flash("Username must be at least 2 characters long.", "danger")
                elif len(username) > 50:
                    flash("Username must be 50 characters or fewer.", "danger")
                elif not is_valid_email(email):
                    flash("Please enter a valid email address.", "danger")
                else:
                    existing = models.get_user_by_email(email)
                    if existing is not None and existing["id"] != g.user["id"]:
                        flash("That email address is already in use by another account.", "danger")
                    else:
                        try:
                            models.update_user_profile(g.user["id"], username, email)
                            flash("Profile information updated successfully!", "success")
                            return redirect(url_for("profile"))
                        except sqlite3.IntegrityError:
                            flash("That email address is already in use.", "danger")

            elif action == "change_password":
                current_password = request.form.get("current_password") or ""
                new_password = request.form.get("new_password") or ""
                confirm_password = request.form.get("confirm_password") or ""

                if not check_password_hash(g.user["password_hash"], current_password):
                    flash("Current password is incorrect.", "danger")
                elif len(new_password) < 6:
                    flash("New password must be at least 6 characters long.", "danger")
                elif new_password != confirm_password:
                    flash("New passwords do not match.", "danger")
                elif current_password == new_password:
                    flash("New password must be different from your current password.", "warning")
                else:
                    new_hash = generate_password_hash(new_password)
                    models.update_user_password(g.user["id"], new_hash)
                    flash("Password changed successfully!", "success")
                    return redirect(url_for("profile"))
            else:
                flash("Unsupported profile action.", "danger")

        stats = models.get_dashboard_data(g.user["id"])["stats"]
        return render_template("profile.html", stats=stats)

    # -----------------------------------------------------------------------
    # Error handlers
    # -----------------------------------------------------------------------

    @app.errorhandler(400)
    def bad_request(error):
        return (
            render_template(
                "error.html",
                code=400,
                title="Bad Request",
                message=error.description or "The request could not be processed.",
            ),
            400,
        )

    @app.errorhandler(403)
    def forbidden(error):
        return (
            render_template(
                "error.html",
                code=403,
                title="Access Denied",
                message=error.description or "You do not have permission to view this page.",
            ),
            403,
        )

    @app.errorhandler(404)
    def not_found(error):
        return (
            render_template(
                "error.html",
                code=404,
                title="Page Not Found",
                message=error.description or "We could not find the page or task you requested.",
            ),
            404,
        )

    @app.errorhandler(500)
    def server_error(error):
        return (
            render_template(
                "error.html",
                code=500,
                title="Something Went Wrong",
                message="An unexpected server error occurred. Please try again shortly.",
            ),
            500,
        )

    return app


# Module-level instance used by `python app.py` and WSGI servers like Gunicorn
app = create_app()


if __name__ == "__main__":
    app.run(debug=app.config["DEBUG"])
