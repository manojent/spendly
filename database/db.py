"""SQLite data layer for Spendly.

All database access lives here — never inline in route functions.
"""

import sqlite3
from datetime import date
from pathlib import Path

from werkzeug.security import generate_password_hash

# db.py lives in database/, so the project root is two levels up.
# Anchoring to __file__ (not the CWD) keeps the path correct under
# `python app.py`, `flask run`, and pytest alike.
DB_PATH = Path(__file__).resolve().parent.parent / "spendly.db"

CATEGORIES = (
    "Food",
    "Transport",
    "Bills",
    "Health",
    "Entertainment",
    "Shopping",
    "Other",
)


def get_db():
    """Return a new SQLite connection with row access and FK enforcement on."""
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def init_db():
    """Create both tables if they do not exist. Safe to call repeatedly."""
    conn = get_db()
    try:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS users (
                id            INTEGER PRIMARY KEY AUTOINCREMENT,
                name          TEXT NOT NULL,
                email         TEXT NOT NULL UNIQUE,
                password_hash TEXT NOT NULL,
                created_at    TEXT NOT NULL DEFAULT (datetime('now'))
            )
            """
        )
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS expenses (
                id          INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id     INTEGER NOT NULL,
                amount      REAL NOT NULL,
                category    TEXT NOT NULL,
                date        TEXT NOT NULL,
                description TEXT,
                created_at  TEXT NOT NULL DEFAULT (datetime('now')),
                FOREIGN KEY (user_id) REFERENCES users (id)
            )
            """
        )
        conn.commit()
    finally:
        conn.close()


def seed_db():
    """Insert the demo user and 8 sample expenses — only if the DB is empty."""
    conn = get_db()
    try:
        existing = conn.execute("SELECT COUNT(*) AS n FROM users").fetchone()
        if existing["n"] > 0:
            return  # already seeded — do not duplicate

        cursor = conn.execute(
            "INSERT INTO users (name, email, password_hash) VALUES (?, ?, ?)",
            ("Demo User", "demo@spendly.com", generate_password_hash("demo123")),
        )
        user_id = cursor.lastrowid

        today = date.today()

        def day(n):
            """YYYY-MM-DD for day n of the current month."""
            return today.replace(day=n).isoformat()

        sample_expenses = [
            (user_id, 42.50, "Food", day(2), "Weekly groceries"),
            (user_id, 18.00, "Transport", day(4), "Metro card top-up"),
            (user_id, 89.99, "Bills", day(7), "Electricity bill"),
            (user_id, 25.00, "Health", day(10), "Pharmacy — vitamins"),
            (user_id, 14.75, "Entertainment", day(13), "Cinema ticket"),
            (user_id, 64.20, "Shopping", day(17), "New running shoes"),
            (user_id, 9.99, "Other", day(21), "Cloud storage"),
            (user_id, 31.40, "Food", day(25), "Dinner with friends"),
        ]

        conn.executemany(
            """
            INSERT INTO expenses (user_id, amount, category, date, description)
            VALUES (?, ?, ?, ?, ?)
            """,
            sample_expenses,
        )
        conn.commit()
    finally:
        conn.close()


def get_user_by_email(email):
    """Return the user row for an email, or None — matching is case-insensitive."""
    conn = get_db()
    try:
        return conn.execute(
            "SELECT * FROM users WHERE lower(email) = ?",
            (email.strip().lower(),),
        ).fetchone()
    finally:
        conn.close()


def create_user(name, email, password):
    """Insert a user with a hashed password and return the new row id."""
    conn = get_db()
    try:
        cursor = conn.execute(
            "INSERT INTO users (name, email, password_hash) VALUES (?, ?, ?)",
            (name.strip(), email.strip().lower(), generate_password_hash(password)),
        )
        conn.commit()
        return cursor.lastrowid
    finally:
        conn.close()
