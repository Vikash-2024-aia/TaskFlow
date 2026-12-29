"""
models.py
---------
Reusable data-access functions for Users and Tasks.
Every SQL query uses parameterized placeholders (?) to prevent SQL injection,
and every task query checks `user_id` so users can ONLY access their own tasks.
"""

from datetime import date, timedelta
from database import get_db


# ---------------------------------------------------------------------------
# Helper utilities
# ---------------------------------------------------------------------------

def today_iso():
    """Return today's date as YYYY-MM-DD string."""
    return date.today().isoformat()


def enrich_task(row):
    """
    Convert a sqlite3.Row into a plain dictionary and attach helpful
    computed flags (is_overdue, is_due_soon, days_remaining).
    """
    if row is None:
        return None

    task = dict(row)
    today = date.today()
    due_str = task.get("due_date") or ""
    task["is_overdue"] = False
    task["is_due_today"] = False
    task["is_due_soon"] = False
    task["days_remaining"] = None

    if due_str:
        try:
            due_obj = date.fromisoformat(due_str)
            delta = (due_obj - today).days
            task["days_remaining"] = delta
            if task["status"] != "Completed":
                if delta < 0:
                    task["is_overdue"] = True
                elif delta == 0:
                    task["is_due_today"] = True
                    task["is_due_soon"] = True
                elif delta <= 3:
                    task["is_due_soon"] = True
        except ValueError:
            pass

    return task


# ---------------------------------------------------------------------------
# User queries
# ---------------------------------------------------------------------------

def create_user(username, email, password_hash):
    """Insert a new user and return their newly created user ID."""
    db = get_db()
    cursor = db.execute(
        """
        INSERT INTO users (username, email, password_hash)
        VALUES (?, ?, ?)
        """,
        (username.strip(), email.strip().lower(), password_hash),
    )
    db.commit()
    return cursor.lastrowid


def get_user_by_email(email):
    """Look up a single user by email address (case-insensitive)."""
    db = get_db()
    row = db.execute(
        "SELECT id, username, email, password_hash, created_at FROM users WHERE email = ?",
        (email.strip().lower(),),
    ).fetchone()
    return dict(row) if row else None


def get_user_by_id(user_id):
    """Look up a single user by primary key ID."""
    db = get_db()
    row = db.execute(
        "SELECT id, username, email, password_hash, created_at FROM users WHERE id = ?",
        (user_id,),
    ).fetchone()
    return dict(row) if row else None


def update_user_profile(user_id, username, email):
    """Update a user's username and email address."""
    db = get_db()
    db.execute(
        """
        UPDATE users
        SET username = ?, email = ?
        WHERE id = ?
        """,
        (username.strip(), email.strip().lower(), user_id),
    )
    db.commit()


def update_user_password(user_id, password_hash):
    """Update a user's hashed password."""
    db = get_db()
    db.execute(
        """
        UPDATE users
        SET password_hash = ?
        WHERE id = ?
        """,
        (password_hash, user_id),
    )
    db.commit()


# ---------------------------------------------------------------------------
# Task queries (ALL strictly scoped to user_id)
# ---------------------------------------------------------------------------

def create_task(
    user_id,
    title,
    description,
    category,
    priority,
    status,
    start_date,
    due_date,
):
    """Insert a new task belonging to `user_id` and return the task ID."""
    db = get_db()
    cursor = db.execute(
        """
        INSERT INTO tasks (
            user_id, title, description, category,
            priority, status, start_date, due_date
        )
        VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (
            user_id,
            title.strip(),
            description.strip(),
            category.strip() or "General",
            priority,
            status,
            start_date or None,
            due_date,
        ),
    )
    db.commit()
    return cursor.lastrowid


def get_task_by_id(task_id, user_id):
    """Fetch a single task ONLY if it belongs to `user_id`."""
    db = get_db()
    row = db.execute(
        """
        SELECT *
        FROM tasks
        WHERE id = ? AND user_id = ?
        """,
        (task_id, user_id),
    ).fetchone()
    return enrich_task(row)


def update_task(
    task_id,
    user_id,
    title,
    description,
    category,
    priority,
    status,
    start_date,
    due_date,
):
    """Update a task belonging to `user_id`. Returns True if a row was updated."""
    db = get_db()
    cursor = db.execute(
        """
        UPDATE tasks
        SET title = ?,
            description = ?,
            category = ?,
            priority = ?,
            status = ?,
            start_date = ?,
            due_date = ?,
            updated_at = datetime('now')
        WHERE id = ? AND user_id = ?
        """,
        (
            title.strip(),
            description.strip(),
            category.strip() or "General",
            priority,
            status,
            start_date or None,
            due_date,
            task_id,
            user_id,
        ),
    )
    db.commit()
    return cursor.rowcount > 0


def update_task_status(task_id, user_id, status):
    """Quickly update just the status of a task owned by `user_id`."""
    db = get_db()
    cursor = db.execute(
        """
        UPDATE tasks
        SET status = ?, updated_at = datetime('now')
        WHERE id = ? AND user_id = ?
        """,
        (status, task_id, user_id),
    )
    db.commit()
    return cursor.rowcount > 0


def delete_task(task_id, user_id):
    """Delete a task belonging to `user_id`. Returns True if a row was deleted."""
    db = get_db()
    cursor = db.execute(
        "DELETE FROM tasks WHERE id = ? AND user_id = ?",
        (task_id, user_id),
    )
    db.commit()
    return cursor.rowcount > 0


def get_filtered_tasks(
    user_id,
    search="",
    status="",
    priority="",
    category="",
    overdue_only=False,
    sort="due_asc",
    page=1,
    per_page=8,
):
    """
    Query tasks for a user with optional search, filters, sorting, and pagination.
    Returns (tasks_list, total_count).
    """
    db = get_db()
    today = today_iso()

    # Build WHERE clauses dynamically using ONLY parameterized placeholders
    conditions = ["user_id = ?"]
    params = [user_id]

    if search:
        conditions.append("title LIKE ?")
        params.append(f"%{search.strip()}%")

    if overdue_only or status == "Overdue":
        conditions.append("status != 'Completed' AND due_date < ?")
        params.append(today)
    elif status in ("Pending", "In Progress", "Completed"):
        conditions.append("status = ?")
        params.append(status)

    if priority in ("Low", "Medium", "High"):
        conditions.append("priority = ?")
        params.append(priority)

    if category:
        conditions.append("LOWER(category) = LOWER(?)")
        params.append(category.strip())

    where_sql = " AND ".join(conditions)

    # Whitelist sort expressions so user input is NEVER concatenated into SQL
    sort_map = {
        "due_asc": "due_date ASC, CASE priority WHEN 'High' THEN 1 WHEN 'Medium' THEN 2 ELSE 3 END ASC",
        "due_desc": "due_date DESC, id DESC",
        "newest": "created_at DESC, id DESC",
        "oldest": "created_at ASC, id ASC",
        "priority": "CASE priority WHEN 'High' THEN 1 WHEN 'Medium' THEN 2 ELSE 3 END ASC, due_date ASC",
        "title": "LOWER(title) ASC",
    }
    order_sql = sort_map.get(sort, sort_map["due_asc"])

    # 1) Total count for pagination
    count_row = db.execute(
        f"SELECT COUNT(*) AS cnt FROM tasks WHERE {where_sql}",
        params,
    ).fetchone()
    total_count = count_row["cnt"]

    # 2) Paginated page rows
    offset = max(0, (page - 1) * per_page)
    rows = db.execute(
        f"""
        SELECT *
        FROM tasks
        WHERE {where_sql}
        ORDER BY {order_sql}
        LIMIT ? OFFSET ?
        """,
        params + [per_page, offset],
    ).fetchall()

    return [enrich_task(r) for r in rows], total_count


def get_user_categories(user_id):
    """Return sorted distinct categories used in this user's tasks."""
    db = get_db()
    rows = db.execute(
        "SELECT DISTINCT category FROM tasks WHERE user_id = ? ORDER BY LOWER(category) ASC",
        (user_id,),
    ).fetchall()
    return [r["category"] for r in rows if r["category"]]


def get_dashboard_data(user_id):
    """
    Gather all statistics, reminders, recent tasks, and chart datasets
    for a user's dashboard in one clean helper call.
    """
    db = get_db()
    today = date.today()
    today_str = today.isoformat()
    soon_str = (today + timedelta(days=3)).isoformat()

    # Core counts
    stats_row = db.execute(
        """
        SELECT
            COUNT(*) AS total,
            COALESCE(SUM(CASE WHEN status = 'Pending' THEN 1 ELSE 0 END), 0) AS pending,
            COALESCE(SUM(CASE WHEN status = 'In Progress' THEN 1 ELSE 0 END), 0) AS in_progress,
            COALESCE(SUM(CASE WHEN status = 'Completed' THEN 1 ELSE 0 END), 0) AS completed,
            COALESCE(SUM(CASE WHEN status != 'Completed' AND due_date < ? THEN 1 ELSE 0 END), 0) AS overdue,
            COALESCE(SUM(CASE WHEN priority = 'High' THEN 1 ELSE 0 END), 0) AS high_priority,
            COALESCE(SUM(CASE WHEN priority = 'Medium' THEN 1 ELSE 0 END), 0) AS medium_priority,
            COALESCE(SUM(CASE WHEN priority = 'Low' THEN 1 ELSE 0 END), 0) AS low_priority
        FROM tasks
        WHERE user_id = ?
        """,
        (today_str, user_id),
    ).fetchone()

    stats = dict(stats_row)
    stats["completion_rate"] = (
        round((stats["completed"] / stats["total"]) * 100)
        if stats["total"] > 0
        else 0
    )

    # Recent tasks (latest 5)
    recent_rows = db.execute(
        """
        SELECT *
        FROM tasks
        WHERE user_id = ?
        ORDER BY created_at DESC, id DESC
        LIMIT 5
        """,
        (user_id,),
    ).fetchall()
    recent_tasks = [enrich_task(r) for r in recent_rows]

    # Deadline reminders: overdue OR due within the next 3 days (incomplete only)
    reminder_rows = db.execute(
        """
        SELECT *
        FROM tasks
        WHERE user_id = ?
          AND status != 'Completed'
          AND due_date <= ?
        ORDER BY due_date ASC, CASE priority WHEN 'High' THEN 1 WHEN 'Medium' THEN 2 ELSE 3 END ASC
        LIMIT 6
        """,
        (user_id, soon_str),
    ).fetchall()
    reminders = [enrich_task(r) for r in reminder_rows]

    # Category breakdown for chart
    cat_rows = db.execute(
        """
        SELECT category, COUNT(*) AS count
        FROM tasks
        WHERE user_id = ?
        GROUP BY category
        ORDER BY count DESC, LOWER(category) ASC
        LIMIT 6
        """,
        (user_id,),
    ).fetchall()
    category_counts = [{"label": r["category"], "count": r["count"]} for r in cat_rows]

    chart_data = {
        "status": {
            "Pending": stats["pending"],
            "In Progress": stats["in_progress"],
            "Completed": stats["completed"],
        },
        "priority": {
            "High": stats["high_priority"],
            "Medium": stats["medium_priority"],
            "Low": stats["low_priority"],
        },
        "categories": category_counts,
    }

    return {
        "stats": stats,
        "recent_tasks": recent_tasks,
        "reminders": reminders,
        "chart_data": chart_data,
    }
