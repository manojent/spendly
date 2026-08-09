import pytest

from database import db as db_module


@pytest.fixture
def temp_db(tmp_path, monkeypatch):
    """Redirect DB_PATH to a throwaway file and build a fresh schema."""
    monkeypatch.setattr(db_module, "DB_PATH", tmp_path / "test.db")
    db_module.init_db()
    return db_module
