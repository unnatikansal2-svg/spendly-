import pytest

from database import db


@pytest.fixture
def temp_db(tmp_path, monkeypatch):
    """Point the DB layer at a throwaway file and create the schema."""
    monkeypatch.setattr(db, "DB_PATH", tmp_path / "test.db")
    db.init_db()
    return db


@pytest.fixture
def seeded_db(temp_db):
    temp_db.seed_db()
    return temp_db


@pytest.fixture
def client(temp_db):
    """Flask test client whose requests hit the temporary database."""
    from app import app

    app.config["TESTING"] = True
    return app.test_client()
