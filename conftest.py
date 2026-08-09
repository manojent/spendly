import importlib

import pytest

from database import db as db_module


@pytest.fixture
def temp_db(tmp_path, monkeypatch):
    """Redirect DB_PATH to a throwaway file and build a fresh schema."""
    monkeypatch.setattr(db_module, "DB_PATH", tmp_path / "test.db")
    db_module.init_db()
    return db_module


@pytest.fixture
def client(temp_db):
    """Return a test client backed by a throwaway, freshly seeded database."""
    # app.py runs init_db() and seed_db() at import time, so DB_PATH must
    # already point at the temp file — hence the import here, not at module
    # scope, plus a reload in case another test imported app first.
    import app as app_module

    importlib.reload(app_module)
    app_module.app.config["TESTING"] = True
    with app_module.app.test_client() as test_client:
        yield test_client
