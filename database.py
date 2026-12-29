"""
database.py
-----------
Handles SQLite database connections and table creation (schema).
Using Python's built-in sqlite3 module keeps dependencies minimal and
teaches how real SQL tables, foreign keys, and transactions work.
"""

import os
import sqlite3
from flask import current_app, g


def get_db():
    """
    Return a SQLite connection for the current Flask request.
    If one does not exist yet in Flask's request context (`g`), create it.
    """
    if "db" not in g:
        db_path = current_app.config["DATABASE_PATH"]
        # Make sure the parent folder (e.g., instance/) exists before connecting
        parent_dir = os.path.dirname(db_path)
        if parent_dir:
            os.makedirs(parent_dir, exist_ok=True)

        conn = sqlite3.connect(db_path, detect_types=sqlite3.PARSE_DECLTYPES)
        # sqlite3.Row lets us access columns by name: row["title"]
        conn.row_factory = sqlite3.Row
        # IMPORTANT: SQLite disables foreign key checks by default — turn them on!
        conn.execute("PRAGMA foreign_keys = ON")
        g.db = conn

    return g.db


def close_db(exception=None):
    """Close the database connection at the end of each request."""
    db = g.pop("db", None)
    if db is not None:
        db.close()


def init_db():
    """Create the users and tasks tables if they do not already exist."""
    db = get_db()
    db.executescript(
        """
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT NOT NULL,
            email TEXT NOT NULL UNIQUE,
            password_hash TEXT NOT NULL,
            created_at TEXT NOT NULL DEFAULT (datetime('now'))
        );

        CREATE TABLE IF NOT EXISTS tasks (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            title TEXT NOT NULL,
            description TEXT NOT NULL DEFAULT '',
            category TEXT NOT NULL DEFAULT 'General',
            priority TEXT NOT NULL DEFAULT 'Medium'
                CHECK (priority IN ('Low', 'Medium', 'High')),
            status TEXT NOT NULL DEFAULT 'Pending'
                CHECK (status IN ('Pending', 'In Progress', 'Completed')),
            start_date TEXT,
            due_date TEXT NOT NULL,
            created_at TEXT NOT NULL DEFAULT (datetime('now')),
            updated_at TEXT NOT NULL DEFAULT (datetime('now')),
            FOREIGN KEY (user_id) REFERENCES users (id) ON DELETE CASCADE
        );

        CREATE INDEX IF NOT EXISTS idx_tasks_user_id ON tasks (user_id);
        CREATE INDEX IF NOT EXISTS idx_tasks_due_date ON tasks (due_date);
        CREATE INDEX IF NOT EXISTS idx_tasks_status ON tasks (status);
        """
    )
    db.commit()


def init_app(app):
    """Register database teardown and ensure tables exist when the app starts."""
    app.teardown_appcontext(close_db)
    with app.app_context():
        init_db()
