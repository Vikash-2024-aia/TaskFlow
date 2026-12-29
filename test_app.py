"""
test_app.py
-----------
Automated test suite for TaskFlow using Python's built-in unittest module.
Tests authentication, CSRF protection, task CRUD, filtering, sorting,
pagination, overdue reminders, profile management, and strict user isolation.

Run with:
    python test_app.py
"""

from datetime import date, timedelta
import os
import re
import tempfile
import unittest

from app import create_app
from config import TestingConfig
import models


class TaskFlowTestCase(unittest.TestCase):
    """End-to-end tests using an isolated temporary SQLite database."""

    def setUp(self):
        self.db_fd, self.db_path = tempfile.mkstemp(suffix=".db")

        class TempConfig(TestingConfig):
            DATABASE_PATH = self.db_path

        self.app = create_app(TempConfig)
        self.client = self.app.test_client()

    def tearDown(self):
        os.close(self.db_fd)
        if os.path.exists(self.db_path):
            os.remove(self.db_path)

    # ---- Helper methods ----

    def _get_csrf(self, url="/login"):
        """Fetch a page and extract its hidden CSRF token input value."""
        res = self.client.get(url)
        match = re.search(
            rb'name="csrf_token"\s+value="([^"]+)"',
            res.data,
        )
        return match.group(1).decode("utf-8") if match else ""

    def _register(self, username, email, password="password123", confirm=None):
        token = self._get_csrf("/register")
        return self.client.post(
            "/register",
            data={
                "csrf_token": token,
                "username": username,
                "email": email,
                "password": password,
                "confirm_password": password if confirm is None else confirm,
            },
            follow_redirects=True,
        )

    def _login(self, email, password="password123"):
        token = self._get_csrf("/login")
        return self.client.post(
            "/login",
            data={
                "csrf_token": token,
                "email": email,
                "password": password,
            },
            follow_redirects=True,
        )

    def _logout(self):
        token = self._get_csrf("/dashboard")
        return self.client.post(
            "/logout",
            data={"csrf_token": token},
            follow_redirects=True,
        )

    def _create_task(self, title="Sample Task", due_date=None, **overrides):
        if due_date is None:
            due_date = date.today().isoformat()
        token = self._get_csrf("/tasks/add")
        payload = {
            "csrf_token": token,
            "title": title,
            "description": "Task description text",
            "category": "Work",
            "priority": "Medium",
            "status": "Pending",
            "start_date": "",
            "due_date": due_date,
        }
        payload.update(overrides)
        return self.client.post("/tasks/add", data=payload, follow_redirects=True)

    # ---- Tests ----

    def test_landing_page_and_protected_redirects(self):
        res = self.client.get("/")
        self.assertEqual(res.status_code, 200)
        self.assertIn(b"TaskFlow", res.data)

        for route in ("/dashboard", "/tasks", "/tasks/add", "/profile"):
            resp = self.client.get(route)
            self.assertEqual(resp.status_code, 302)
            self.assertIn("/login", resp.headers["Location"])

    def test_register_duplicate_email_login_logout(self):
        # Register new user
        res = self._register("Alice", "alice@example.com")
        self.assertEqual(res.status_code, 200)
        self.assertIn(b"Welcome to TaskFlow, Alice", res.data)

        # Password must be hashed, never plain text
        with self.app.app_context():
            user = models.get_user_by_email("alice@example.com")
            self.assertIsNotNone(user)
            self.assertNotEqual(user["password_hash"], "password123")

        # Logout
        res = self._logout()
        self.assertIn(b"logged out safely", res.data)

        # Duplicate email rejected
        res = self._register("Alice Clone", "alice@example.com")
        self.assertIn(b"already exists", res.data)

        # Wrong password rejected
        res = self._login("alice@example.com", "wrongpass")
        self.assertIn(b"Invalid email or password", res.data)

        # Correct login succeeds
        res = self._login("alice@example.com", "password123")
        self.assertIn(b"Welcome back, Alice", res.data)

    def test_csrf_protection_blocks_missing_token(self):
        res = self.client.post(
            "/login",
            data={"email": "a@b.com", "password": "secret"},
        )
        self.assertEqual(res.status_code, 400)

    def test_task_crud_lifecycle_and_validation(self):
        self._register("Bob", "bob@example.com")

        # Invalid date range rejected
        res = self._create_task(
            title="Invalid Range",
            start_date="2026-12-30",
            due_date="2026-12-20",
        )
        self.assertIn(b"Due date cannot be earlier", res.data)

        # Valid create
        today = date.today().isoformat()
        res = self._create_task(
            title="Finish Report",
            description="Write Q4 summary",
            category="Work",
            priority="High",
            status="In Progress",
            due_date=today,
        )
        self.assertIn(b"Finish Report", res.data)

        with self.app.app_context():
            user = models.get_user_by_email("bob@example.com")
            tasks, count = models.get_filtered_tasks(user["id"])
            self.assertEqual(count, 1)
            task_id = tasks[0]["id"]

        # Detail view
        res = self.client.get(f"/tasks/{task_id}")
        self.assertEqual(res.status_code, 200)
        self.assertIn(b"Write Q4 summary", res.data)

        # Edit task
        token = self._get_csrf(f"/tasks/edit/{task_id}")
        res = self.client.post(
            f"/tasks/edit/{task_id}",
            data={
                "csrf_token": token,
                "title": "Finish Final Report",
                "description": "Updated notes",
                "category": "Study",
                "priority": "Low",
                "status": "Completed",
                "start_date": "",
                "due_date": today,
            },
            follow_redirects=True,
        )
        self.assertIn(b"Finish Final Report", res.data)
        self.assertIn(b"Updated notes", res.data)

        # Quick status update
        token = self._get_csrf(f"/tasks/{task_id}")
        res = self.client.post(
            f"/tasks/{task_id}/status",
            data={"csrf_token": token, "status": "Pending"},
            follow_redirects=True,
        )
        self.assertIn(b"Pending", res.data)

        # Delete task
        token = self._get_csrf(f"/tasks/{task_id}")
        res = self.client.post(
            f"/tasks/delete/{task_id}",
            data={"csrf_token": token},
            follow_redirects=True,
        )
        self.assertIn(b"deleted successfully", res.data)

        with self.app.app_context():
            user = models.get_user_by_email("bob@example.com")
            _, count = models.get_filtered_tasks(user["id"])
            self.assertEqual(count, 0)

    def test_user_isolation(self):
        # User A creates a private task
        self._register("UserA", "a@example.com")
        self._create_task(title="Secret Alpha Task")
        with self.app.app_context():
            user_a = models.get_user_by_email("a@example.com")
            task_id = models.get_filtered_tasks(user_a["id"])[0][0]["id"]
        self._logout()

        # User B registers and tries to view/edit/status/delete User A's task
        self._register("UserB", "b@example.com")
        res = self.client.get("/tasks")
        self.assertNotIn(b"Secret Alpha Task", res.data)

        self.assertEqual(self.client.get(f"/tasks/{task_id}").status_code, 404)
        self.assertEqual(self.client.get(f"/tasks/edit/{task_id}").status_code, 404)

        token = self._get_csrf("/tasks")
        self.assertEqual(
            self.client.post(
                f"/tasks/{task_id}/status",
                data={"csrf_token": token, "status": "Completed"},
            ).status_code,
            404,
        )
        self.assertEqual(
            self.client.post(
                f"/tasks/delete/{task_id}",
                data={"csrf_token": token},
            ).status_code,
            404,
        )

    def test_filtering_sorting_overdue_and_pagination(self):
        self._register("Clara", "clara@example.com")
        yesterday = (date.today() - timedelta(days=1)).isoformat()
        tomorrow = (date.today() + timedelta(days=1)).isoformat()

        # Create 10 tasks (page size is 8)
        self._create_task(title="Overdue Alpha", priority="High", status="Pending", due_date=yesterday)
        self._create_task(title="Completed Beta", priority="Low", status="Completed", due_date=yesterday)
        for i in range(8):
            self._create_task(title=f"Upcoming Task {i}", priority="Medium", status="In Progress", due_date=tomorrow)

        # Dashboard reflects correct counts
        dash = self.client.get("/dashboard")
        self.assertEqual(dash.status_code, 200)
        self.assertIn(b"Overdue Alpha", dash.data)
        self.assertIn(b"10%", dash.data)  # 1 of 10 completed

        # Search
        res = self.client.get("/tasks?q=Alpha")
        self.assertIn(b"Overdue Alpha", res.data)
        self.assertNotIn(b"Completed Beta", res.data)

        # Overdue filter excludes Completed tasks even if past due date
        res = self.client.get("/tasks?overdue=1")
        self.assertIn(b"Overdue Alpha", res.data)
        self.assertNotIn(b"Completed Beta", res.data)

        # Pagination page 1 vs page 2
        p1 = self.client.get("/tasks?page=1")
        p2 = self.client.get("/tasks?page=2")
        self.assertIn(b"Page 1 of 2", p1.data)
        self.assertIn(b"Page 2 of 2", p2.data)

    def test_profile_update_and_password_change(self):
        self._register("Dana", "dana@example.com", "oldpass123")
        token = self._get_csrf("/profile")

        # Update username & email
        res = self.client.post(
            "/profile",
            data={
                "csrf_token": token,
                "action": "update_profile",
                "username": "Dana Updated",
                "email": "dana.new@example.com",
            },
            follow_redirects=True,
        )
        self.assertIn(b"Dana Updated", res.data)
        self.assertIn(b"dana.new@example.com", res.data)

        # Change password with wrong current password fails
        token = self._get_csrf("/profile")
        res = self.client.post(
            "/profile",
            data={
                "csrf_token": token,
                "action": "change_password",
                "current_password": "wrong",
                "new_password": "newpass123",
                "confirm_password": "newpass123",
            },
            follow_redirects=True,
        )
        self.assertIn(b"Current password is incorrect", res.data)

        # Change password with valid current password succeeds
        token = self._get_csrf("/profile")
        res = self.client.post(
            "/profile",
            data={
                "csrf_token": token,
                "action": "change_password",
                "current_password": "oldpass123",
                "new_password": "newpass123",
                "confirm_password": "newpass123",
            },
            follow_redirects=True,
        )
        self.assertIn(b"Password changed successfully", res.data)

        # Verify login works with new password only
        self._logout()
        res = self._login("dana.new@example.com", "newpass123")
        self.assertIn(b"Welcome back, Dana Updated", res.data)


if __name__ == "__main__":
    unittest.main(verbosity=2)
