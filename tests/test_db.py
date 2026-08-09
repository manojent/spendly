import sqlite3
from datetime import date

import pytest
from werkzeug.security import check_password_hash


def test_tables_created(temp_db):
    conn = temp_db.get_db()
    try:
        rows = conn.execute(
            "SELECT name FROM sqlite_master WHERE type = ?", ("table",)
        ).fetchall()
    finally:
        conn.close()

    names = {row["name"] for row in rows}
    assert "users" in names
    assert "expenses" in names


def test_foreign_keys_pragma_on(temp_db):
    conn = temp_db.get_db()
    try:
        assert conn.execute("PRAGMA foreign_keys").fetchone()[0] == 1
    finally:
        conn.close()


def test_row_factory(temp_db):
    temp_db.seed_db()
    conn = temp_db.get_db()
    try:
        row = conn.execute("SELECT name, email FROM users").fetchone()
    finally:
        conn.close()

    assert row["name"] == "Demo User"
    assert row["email"] == "demo@spendly.com"


def test_init_db_idempotent(temp_db):
    temp_db.init_db()
    temp_db.init_db()

    conn = temp_db.get_db()
    try:
        assert conn.execute("SELECT COUNT(*) FROM users").fetchone()[0] == 0
    finally:
        conn.close()


def test_seed_creates_demo_user(temp_db):
    temp_db.seed_db()

    conn = temp_db.get_db()
    try:
        users = conn.execute("SELECT * FROM users").fetchall()
    finally:
        conn.close()

    assert len(users) == 1
    user = users[0]
    assert user["email"] == "demo@spendly.com"
    assert user["password_hash"] != "demo123"
    assert check_password_hash(user["password_hash"], "demo123")
    assert user["created_at"] is not None


def test_seed_creates_eight_expenses(temp_db):
    temp_db.seed_db()

    conn = temp_db.get_db()
    try:
        user_id = conn.execute("SELECT id FROM users").fetchone()["id"]
        expenses = conn.execute("SELECT * FROM expenses").fetchall()
    finally:
        conn.close()

    assert len(expenses) == 8
    assert {e["category"] for e in expenses} == set(temp_db.CATEGORIES)
    assert all(e["user_id"] == user_id for e in expenses)
    assert all(isinstance(e["amount"], float) for e in expenses)

    today = date.today()
    for expense in expenses:
        parsed = date.fromisoformat(expense["date"])
        assert expense["date"] == parsed.isoformat()
        assert (parsed.year, parsed.month) == (today.year, today.month)


def test_seed_idempotent(temp_db):
    temp_db.seed_db()
    temp_db.seed_db()

    conn = temp_db.get_db()
    try:
        assert conn.execute("SELECT COUNT(*) FROM users").fetchone()[0] == 1
        assert conn.execute("SELECT COUNT(*) FROM expenses").fetchone()[0] == 8
    finally:
        conn.close()


def test_unique_email_enforced(temp_db):
    temp_db.seed_db()

    conn = temp_db.get_db()
    try:
        with pytest.raises(sqlite3.IntegrityError):
            conn.execute(
                "INSERT INTO users (name, email, password_hash) VALUES (?, ?, ?)",
                ("Copycat", "demo@spendly.com", "hash"),
            )
    finally:
        conn.close()


def test_foreign_key_enforced(temp_db):
    temp_db.seed_db()

    conn = temp_db.get_db()
    try:
        with pytest.raises(sqlite3.IntegrityError):
            conn.execute(
                """
                INSERT INTO expenses (user_id, amount, category, date, description)
                VALUES (?, ?, ?, ?, ?)
                """,
                (9999, 5.0, "Food", "2026-08-09", "Orphan row"),
            )
            conn.commit()
    finally:
        conn.close()
