"""双数据库模式：PostgreSQL / SQLite 演示库。"""

import pytest

from app.core.db import to_pg_sql, to_sqlite_sql


def test_pg_placeholders():
    sql = to_pg_sql("SELECT * FROM users WHERE id = %s AND openid = %s")
    assert sql == "SELECT * FROM users WHERE id = $1 AND openid = $2"


def test_sqlite_placeholders_and_curdate():
    sql = to_sqlite_sql("SELECT COUNT(*) FROM logs WHERE user_id = %s AND created_at >= CURDATE()")
    assert "%s" not in sql
    assert "?" in sql
    assert "date('now')" in sql
    assert "CURDATE()" not in sql


@pytest.mark.asyncio
async def test_sqlite_demo_roundtrip(tmp_path, monkeypatch):
    monkeypatch.setenv("DB_BACKEND", "sqlite")
    monkeypatch.setenv("SQLITE_PATH", str(tmp_path / "demo.db"))

    from app.core.config import get_settings
    from app.core import db
    from app.repositories import user_repository

    get_settings.cache_clear()
    db._compat_pool = None
    db._pg_pool = None

    await db.init_db()
    created = await user_repository.create_user("demo_openid")
    assert created["id"]
    loaded = await user_repository.find_user_by_openid("demo_openid")
    assert loaded is not None
    assert loaded["openid"] == "demo_openid"
    await db.close_pool()
    get_settings.cache_clear()
