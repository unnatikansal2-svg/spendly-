import sqlite3
from contextlib import closing
from datetime import date

import pytest
from werkzeug.security import check_password_hash


def count(db, table):
    with closing(db.get_db()) as conn:
        return conn.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0]


def test_tables_exist(temp_db):
    with closing(temp_db.get_db()) as conn:
        names = {
            row["name"]
            for row in conn.execute("SELECT name FROM sqlite_master WHERE type = 'table'")
        }
    assert {"users", "expenses"} <= names


def test_init_db_idempotent(temp_db):
    temp_db.init_db()
    temp_db.init_db()
    assert count(temp_db, "users") == 0


def test_seed_counts_and_categories(seeded_db):
    assert count(seeded_db, "users") == 1
    assert count(seeded_db, "expenses") == 8
    with closing(seeded_db.get_db()) as conn:
        categories = {r["category"] for r in conn.execute("SELECT category FROM expenses")}
    assert categories == set(seeded_db.CATEGORIES)


def test_seed_idempotent(seeded_db):
    seeded_db.seed_db()
    seeded_db.seed_db()
    assert count(seeded_db, "users") == 1
    assert count(seeded_db, "expenses") == 8


def test_password_hashed(seeded_db):
    with closing(seeded_db.get_db()) as conn:
        row = conn.execute(
            "SELECT password_hash FROM users WHERE email = ?", ("demo@spendly.com",)
        ).fetchone()
    assert row["password_hash"] != "demo123"
    assert check_password_hash(row["password_hash"], "demo123")


def test_duplicate_email_raises(seeded_db):
    with closing(seeded_db.get_db()) as conn:
        with pytest.raises(sqlite3.IntegrityError):
            conn.execute(
                "INSERT INTO users (name, email, password_hash) VALUES (?, ?, ?)",
                ("Someone", "demo@spendly.com", "x"),
            )


def test_invalid_user_id_raises(temp_db):
    with closing(temp_db.get_db()) as conn:
        with pytest.raises(sqlite3.IntegrityError):
            conn.execute(
                "INSERT INTO expenses (user_id, amount, category, date) VALUES (?, ?, ?, ?)",
                (9999, 10.0, "Food", "2026-01-01"),
            )


def test_row_access_by_key(seeded_db):
    with closing(seeded_db.get_db()) as conn:
        row = conn.execute("SELECT name, email FROM users").fetchone()
    assert row["email"] == "demo@spendly.com"
    assert row["name"] == "Demo User"


def test_dates_format_and_bounds(seeded_db):
    today = date.today()
    with closing(seeded_db.get_db()) as conn:
        dates = [r["date"] for r in conn.execute("SELECT date FROM expenses")]
    for value in dates:
        parsed = date.fromisoformat(value)
        assert parsed.isoformat() == value
        assert (parsed.year, parsed.month) == (today.year, today.month)
        assert parsed <= today


def test_amount_is_real(seeded_db):
    with closing(seeded_db.get_db()) as conn:
        types = {r[0] for r in conn.execute("SELECT typeof(amount) FROM expenses")}
    assert types == {"real"}
