"""
config.py
---------
Stores configuration settings for the TaskFlow Flask application.
Keeping settings in a separate file makes it easy to adjust behavior
for development vs. production without editing app.py directly.
"""

import os

# Base directory of the project (the folder containing this file)
BASE_DIR = os.path.abspath(os.path.dirname(__file__))


class Config:
    """Base configuration shared across the application."""

    # Secret key used by Flask to sign session cookies and CSRF tokens.
    # In production, ALWAYS set a strong random SECRET_KEY environment variable.
    SECRET_KEY = os.environ.get("SECRET_KEY", "dev-secret-key-change-in-production")

    # Debug mode shows detailed errors and auto-reloads on code changes.
    # Controlled via FLASK_DEBUG env var (defaults to False in production-ready config;
    # run `python app.py` sets debug based on this flag).
    DEBUG = os.environ.get("FLASK_DEBUG", "1") == "1"

    # Folder and file path for the SQLite database
    INSTANCE_FOLDER = os.path.join(BASE_DIR, "instance")
    DATABASE_PATH = os.environ.get(
        "DATABASE_PATH", os.path.join(INSTANCE_FOLDER, "taskflow.db")
    )

    # Session cookie security settings
    SESSION_COOKIE_HTTPONLY = True   # JavaScript cannot read the session cookie
    SESSION_COOKIE_SAMESITE = "Lax"  # Protects against cross-site request forgery
    SESSION_COOKIE_SECURE = os.environ.get("SESSION_COOKIE_SECURE", "0") == "1"

    # Pagination default for My Tasks page
    TASKS_PER_PAGE = 8

    # Allowed task options (single source of truth for backend & frontend)
    PRIORITIES = ("Low", "Medium", "High")
    STATUSES = ("Pending", "In Progress", "Completed")
    DEFAULT_CATEGORIES = (
        "Work",
        "Personal",
        "Study",
        "Health",
        "Finance",
        "General",
    )


class TestingConfig(Config):
    """Configuration used by automated tests (isolated temporary DB)."""

    TESTING = True
    DEBUG = False
    SECRET_KEY = "test-secret-key"
    SESSION_COOKIE_SECURE = False
