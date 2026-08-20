"""数据库连接：postgres 为正式库，sqlite 为本地演示库。"""

from __future__ import annotations

import re
from pathlib import Path
from typing import Any, Final

import aiosqlite
import asyncpg
import structlog

from app.core.config import get_settings

logger = structlog.get_logger()

_pg_pool: asyncpg.Pool | None = None
_compat_pool: "CompatPool | None" = None
_backend: str = "sqlite"

_PLACEHOLDER = re.compile(r"%s")


def to_pg_sql(sql: str) -> str:
    """把 %s 转成 $1、$2，并替换 MySQL 日期函数。"""
    index = 0

    def _replace(_: re.Match) -> str:
        nonlocal index
        index += 1
        return f"${index}"

    converted = _PLACEHOLDER.sub(_replace, sql)
    return converted.replace("CURDATE()", "CURRENT_DATE")


def to_sqlite_sql(sql: str) -> str:
    """把 %s 转成 ?，并替换 MySQL 日期函数。"""
    return sql.replace("CURDATE()", "date('now')").replace("%s", "?")


to_pg_sql = to_pg_sql
to_sqlite_sql = to_sqlite_sql


def _adapt_jsonish(value: Any) -> Any:
    if isinstance(value, str) and value[:1] in "[{":
        import json

        try:
            return json.loads(value)
        except json.JSONDecodeError:
            return value
    return value


PG_SCHEMA: Final[list[str]] = [
    """
    CREATE TABLE IF NOT EXISTS users (
        id BIGSERIAL PRIMARY KEY,
        openid VARCHAR(64) NOT NULL UNIQUE,
        nickname VARCHAR(100) NOT NULL DEFAULT '学习者',
        avatar_url VARCHAR(500) NOT NULL DEFAULT '',
        total_xp INT NOT NULL DEFAULT 0,
        streak_count INT NOT NULL DEFAULT 0,
        last_streak_date DATE NULL,
        heart_count INT NOT NULL DEFAULT 5,
        heart_date DATE NULL,
        daily_cleared INT NOT NULL DEFAULT 0,
        daily_cleared_date DATE NULL,
        vip_until DATE NULL,
        streak_freezes INT NOT NULL DEFAULT 0,
        cefr_level VARCHAR(8) NULL,
        created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
        updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS quiz_sessions (
        id BIGSERIAL PRIMARY KEY,
        quiz_id VARCHAR(64) NOT NULL UNIQUE,
        user_id BIGINT NULL REFERENCES users (id) ON DELETE SET NULL,
        title VARCHAR(255) NOT NULL,
        summary TEXT NULL,
        user_input TEXT NULL,
        questions_json JSONB NOT NULL,
        created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
    )
    """,
    "CREATE INDEX IF NOT EXISTS idx_quiz_sessions_user_id ON quiz_sessions (user_id)",
    """
    CREATE TABLE IF NOT EXISTS answer_records (
        id BIGSERIAL PRIMARY KEY,
        quiz_id VARCHAR(64) NOT NULL UNIQUE REFERENCES quiz_sessions (quiz_id) ON DELETE CASCADE,
        user_id BIGINT NULL REFERENCES users (id) ON DELETE SET NULL,
        records_json JSONB NOT NULL,
        total_questions INT NOT NULL,
        correct_count INT NOT NULL,
        accuracy NUMERIC(5, 2) NOT NULL,
        created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS reports (
        id BIGSERIAL PRIMARY KEY,
        quiz_id VARCHAR(64) NOT NULL UNIQUE REFERENCES quiz_sessions (quiz_id) ON DELETE CASCADE,
        user_id BIGINT NULL REFERENCES users (id) ON DELETE SET NULL,
        report_json JSONB NOT NULL,
        created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS quiz_tasks (
        id BIGSERIAL PRIMARY KEY,
        task_id VARCHAR(64) NOT NULL UNIQUE,
        user_id BIGINT NULL,
        status VARCHAR(20) NOT NULL DEFAULT 'pending',
        user_input TEXT NOT NULL,
        question_count INT NOT NULL DEFAULT 5,
        difficulty VARCHAR(10) NOT NULL DEFAULT 'mixed',
        result_json JSONB NULL,
        error_message VARCHAR(500) NULL,
        created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
        updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS kb_documents (
        id BIGSERIAL PRIMARY KEY,
        doc_id VARCHAR(64) NOT NULL UNIQUE,
        user_id BIGINT NOT NULL REFERENCES users (id) ON DELETE CASCADE,
        file_name VARCHAR(255) NOT NULL,
        file_type VARCHAR(20) NOT NULL,
        file_size INT NOT NULL,
        status VARCHAR(20) NOT NULL DEFAULT 'processing',
        chunk_count INT NOT NULL DEFAULT 0,
        error_message VARCHAR(500) NULL,
        created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
        updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS image_generation_logs (
        id BIGSERIAL PRIMARY KEY,
        user_id BIGINT NOT NULL,
        quiz_id VARCHAR(64) NULL,
        question_id VARCHAR(32) NULL,
        image_url VARCHAR(500) NOT NULL,
        created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS pk_rooms (
        room_id VARCHAR(32) PRIMARY KEY,
        quiz_id VARCHAR(64) NOT NULL,
        title VARCHAR(255) NOT NULL,
        questions_json JSONB NOT NULL,
        host_user_id BIGINT NOT NULL,
        guest_user_id BIGINT NULL,
        host_score_json JSONB NULL,
        guest_score_json JSONB NULL,
        status VARCHAR(20) NOT NULL DEFAULT 'waiting',
        created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS word_reviews (
        id BIGSERIAL PRIMARY KEY,
        user_id BIGINT NOT NULL,
        word VARCHAR(80) NOT NULL,
        ef DOUBLE PRECISION NOT NULL DEFAULT 2.5,
        interval_days INT NOT NULL DEFAULT 0,
        repetitions INT NOT NULL DEFAULT 0,
        next_review_date DATE NOT NULL,
        lapses INT NOT NULL DEFAULT 0,
        stability DOUBLE PRECISION NOT NULL DEFAULT 0,
        difficulty DOUBLE PRECISION NOT NULL DEFAULT 5,
        last_review_date DATE NULL,
        UNIQUE (user_id, word)
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS pay_orders (
        order_id VARCHAR(64) PRIMARY KEY,
        user_id BIGINT NOT NULL,
        product VARCHAR(32) NOT NULL DEFAULT 'vip_30',
        amount_fen INT NOT NULL DEFAULT 1,
        status VARCHAR(20) NOT NULL DEFAULT 'pending',
        pay_mode VARCHAR(20) NOT NULL DEFAULT 'demo',
        created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
        paid_at TIMESTAMP NULL
    )
    """,
]

SQLITE_SCHEMA: Final[list[str]] = [
    """
    CREATE TABLE IF NOT EXISTS users (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        openid TEXT NOT NULL UNIQUE,
        nickname TEXT NOT NULL DEFAULT '学习者',
        avatar_url TEXT NOT NULL DEFAULT '',
        total_xp INTEGER NOT NULL DEFAULT 0,
        streak_count INTEGER NOT NULL DEFAULT 0,
        last_streak_date TEXT NULL,
        heart_count INTEGER NOT NULL DEFAULT 5,
        heart_date TEXT NULL,
        daily_cleared INTEGER NOT NULL DEFAULT 0,
        daily_cleared_date TEXT NULL,
        vip_until TEXT NULL,
        streak_freezes INTEGER NOT NULL DEFAULT 0,
        cefr_level TEXT NULL,
        created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
        updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS quiz_sessions (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        quiz_id TEXT NOT NULL UNIQUE,
        user_id INTEGER NULL,
        title TEXT NOT NULL,
        summary TEXT NULL,
        user_input TEXT NULL,
        questions_json TEXT NOT NULL,
        created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS answer_records (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        quiz_id TEXT NOT NULL UNIQUE,
        user_id INTEGER NULL,
        records_json TEXT NOT NULL,
        total_questions INTEGER NOT NULL,
        correct_count INTEGER NOT NULL,
        accuracy REAL NOT NULL,
        created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS reports (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        quiz_id TEXT NOT NULL UNIQUE,
        user_id INTEGER NULL,
        report_json TEXT NOT NULL,
        created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS quiz_tasks (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        task_id TEXT NOT NULL UNIQUE,
        user_id INTEGER NULL,
        status TEXT NOT NULL DEFAULT 'pending',
        user_input TEXT NOT NULL,
        question_count INTEGER NOT NULL DEFAULT 5,
        difficulty TEXT NOT NULL DEFAULT 'mixed',
        result_json TEXT NULL,
        error_message TEXT NULL,
        created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
        updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS kb_documents (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        doc_id TEXT NOT NULL UNIQUE,
        user_id INTEGER NOT NULL,
        file_name TEXT NOT NULL,
        file_type TEXT NOT NULL,
        file_size INTEGER NOT NULL,
        status TEXT NOT NULL DEFAULT 'processing',
        chunk_count INTEGER NOT NULL DEFAULT 0,
        error_message TEXT NULL,
        created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
        updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS image_generation_logs (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL,
        quiz_id TEXT NULL,
        question_id TEXT NULL,
        image_url TEXT NOT NULL,
        created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS pk_rooms (
        room_id TEXT PRIMARY KEY,
        quiz_id TEXT NOT NULL,
        title TEXT NOT NULL,
        questions_json TEXT NOT NULL,
        host_user_id INTEGER NOT NULL,
        guest_user_id INTEGER NULL,
        host_score_json TEXT NULL,
        guest_score_json TEXT NULL,
        status TEXT NOT NULL DEFAULT 'waiting',
        created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS word_reviews (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL,
        word TEXT NOT NULL,
        ef REAL NOT NULL DEFAULT 2.5,
        interval_days INTEGER NOT NULL DEFAULT 0,
        repetitions INTEGER NOT NULL DEFAULT 0,
        next_review_date TEXT NOT NULL,
        lapses INTEGER NOT NULL DEFAULT 0,
        stability REAL NOT NULL DEFAULT 0,
        difficulty REAL NOT NULL DEFAULT 5,
        last_review_date TEXT NULL,
        UNIQUE (user_id, word)
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS pay_orders (
        order_id TEXT PRIMARY KEY,
        user_id INTEGER NOT NULL,
        product TEXT NOT NULL DEFAULT 'vip_30',
        amount_fen INTEGER NOT NULL DEFAULT 1,
        status TEXT NOT NULL DEFAULT 'pending',
        pay_mode TEXT NOT NULL DEFAULT 'demo',
        created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
        paid_at TEXT NULL
    )
    """,
]

PG_USER_ALTERS: Final[list[str]] = [
    "ALTER TABLE users ADD COLUMN heart_count INT NOT NULL DEFAULT 5",
    "ALTER TABLE users ADD COLUMN heart_date DATE NULL",
    "ALTER TABLE users ADD COLUMN daily_cleared INT NOT NULL DEFAULT 0",
    "ALTER TABLE users ADD COLUMN daily_cleared_date DATE NULL",
    "ALTER TABLE users ADD COLUMN vip_until DATE NULL",
    "ALTER TABLE users ADD COLUMN streak_freezes INT NOT NULL DEFAULT 0",
    "ALTER TABLE users ADD COLUMN cefr_level VARCHAR(8) NULL",
    "ALTER TABLE word_reviews ADD COLUMN stability DOUBLE PRECISION NOT NULL DEFAULT 0",
    "ALTER TABLE word_reviews ADD COLUMN difficulty DOUBLE PRECISION NOT NULL DEFAULT 5",
    "ALTER TABLE word_reviews ADD COLUMN last_review_date DATE NULL",
]

SQLITE_USER_ALTERS: Final[list[str]] = [
    "ALTER TABLE users ADD COLUMN heart_count INTEGER NOT NULL DEFAULT 5",
    "ALTER TABLE users ADD COLUMN heart_date TEXT NULL",
    "ALTER TABLE users ADD COLUMN daily_cleared INTEGER NOT NULL DEFAULT 0",
    "ALTER TABLE users ADD COLUMN daily_cleared_date TEXT NULL",
    "ALTER TABLE users ADD COLUMN vip_until TEXT NULL",
    "ALTER TABLE users ADD COLUMN streak_freezes INTEGER NOT NULL DEFAULT 0",
    "ALTER TABLE users ADD COLUMN cefr_level TEXT NULL",
    "ALTER TABLE word_reviews ADD COLUMN stability REAL NOT NULL DEFAULT 0",
    "ALTER TABLE word_reviews ADD COLUMN difficulty REAL NOT NULL DEFAULT 5",
    "ALTER TABLE word_reviews ADD COLUMN last_review_date TEXT NULL",
]


class CompatCursor:
    def __init__(self, conn: Any, backend: str, dict_row: bool = False):
        self._conn = conn
        self._backend = backend
        self._dict_row = dict_row
        self.lastrowid: int | None = None
        self._rows: list[Any] = []

    async def execute(self, sql: str, args: tuple | list | None = None) -> None:
        params = tuple(args or ())
        if self._backend == "postgres":
            await self._execute_postgres(sql, tuple(_adapt_jsonish(v) for v in params))
            return
        await self._execute_sqlite(sql, params)

    async def _execute_postgres(self, sql: str, params: tuple) -> None:
        converted = to_pg_sql(sql)
        stripped = sql.strip().upper()
        if stripped.startswith("INSERT") and "RETURNING" not in stripped:
            converted = converted.rstrip().rstrip(";") + " RETURNING id"
            try:
                row = await self._conn.fetchrow(converted, *params)
                inserted_id = int(row["id"]) if row and row["id"] is not None else None
                self.lastrowid = inserted_id
                self.lastrowid = inserted_id
                self._rows = []
                return
            except asyncpg.UndefinedColumnError:
                converted = to_pg_sql(sql)
        if stripped.startswith("SELECT"):
            records = await self._conn.fetch(converted, *params)
            self._rows = [self._adapt_pg(record) for record in records]
            return
        await self._conn.execute(converted, *params)
        self._rows = []

    async def _execute_sqlite(self, sql: str, params: tuple) -> None:
        converted = to_sqlite_sql(sql)
        cursor = await self._conn.execute(converted, params)
        inserted_id = cursor.lastrowid
        self.lastrowid = inserted_id
        self.lastrowid = inserted_id
        if sql.strip().upper().startswith("SELECT"):
            rows = await cursor.fetchall()
            self._rows = [self._adapt_sqlite(row) for row in rows]
        else:
            self._rows = []
            await self._conn.commit()

    def _adapt_pg(self, record: asyncpg.Record) -> Any:
        return dict(record) if self._dict_row else tuple(record)

    def _adapt_sqlite(self, row: aiosqlite.Row | tuple) -> Any:
        if self._dict_row:
            if isinstance(row, aiosqlite.Row):
                return {key: row[key] for key in row.keys()}
            return row
        return tuple(row)

    async def fetchone(self):
        if not self._rows:
            return None
        return self._rows.pop(0)

    async def fetchall(self):
        rows = self._rows
        self._rows = []
        return rows

    async def __aenter__(self) -> "CompatCursor":
        return self

    async def __aexit__(self, exc_type, exc, tb) -> None:
        return None


class CompatConnection:
    def __init__(self, conn: Any, backend: str):
        self._conn = conn
        self._backend = backend

    def cursor(self, *args, dict_row: bool = False, **kwargs) -> CompatCursor:
        use_dict = dict_row or kwargs.get("dict_row") or bool(args)
        return CompatCursor(self._conn, self._backend, dict_row=use_dict)


class _PgAcquire:
    def __init__(self, pool: asyncpg.Pool):
        self._pool = pool
        self._raw: asyncpg.Connection | None = None

    async def __aenter__(self) -> CompatConnection:
        self._raw = await self._pool.acquire()
        return CompatConnection(self._raw, "postgres")

    async def __aexit__(self, exc_type, exc, tb) -> None:
        if self._raw is not None:
            await self._pool.release(self._raw)
            self._raw = None


class _SqliteAcquire:
    def __init__(self, path: str):
        self._path = path
        self._conn: aiosqlite.Connection | None = None

    async def __aenter__(self) -> CompatConnection:
        self._conn = await aiosqlite.connect(self._path)
        self._conn.row_factory = aiosqlite.Row
        await self._conn.execute("PRAGMA foreign_keys = ON")
        return CompatConnection(self._conn, "sqlite")

    async def __aexit__(self, exc_type, exc, tb) -> None:
        if self._conn is not None:
            await self._conn.close()
            self._conn = None


class CompatPool:
    def __init__(self, backend: str, pg_pool: asyncpg.Pool | None = None, sqlite_path: str | None = None):
        self.backend = backend
        self._pg_pool = pg_pool
        self._sqlite_path = sqlite_path

    def acquire(self):
        if self.backend == "postgres":
            assert self._pg_pool is not None
            return _PgAcquire(self._pg_pool)
        assert self._sqlite_path is not None
        return _SqliteAcquire(self._sqlite_path)


async def _setup_pg_connection(conn: asyncpg.Connection) -> None:
    schema = get_settings().postgres_schema
    await conn.execute(f'CREATE SCHEMA IF NOT EXISTS "{schema}"')
    await conn.execute(f'SET search_path TO "{schema}", public')


async def _apply_alters_pg(conn: asyncpg.Connection) -> None:
    for statement in PG_USER_ALTERS:
        try:
            await conn.execute(statement)
        except asyncpg.DuplicateColumnError:
            continue
        except asyncpg.UndefinedTableError:
            continue
        except asyncpg.PostgresError as exc:
            if getattr(exc, "sqlstate", "") not in {"42701", "42P01"}:
                raise


async def _apply_alters_sqlite(conn: aiosqlite.Connection) -> None:
    for statement in SQLITE_USER_ALTERS:
        try:
            await conn.execute(statement)
        except Exception as exc:
            message = str(exc).lower()
            if "duplicate column" in message or "no such table" in message:
                continue
            raise


async def _init_postgres() -> CompatPool:
    global _pg_pool
    settings = get_settings()
    ssl = "require" if settings.postgres_ssl else False
    _pg_pool = await asyncpg.create_pool(
        host=settings.postgres_host,
        port=settings.postgres_port,
        user=settings.postgres_user,
        password=settings.postgres_password,
        database=settings.postgres_database,
        min_size=settings.postgres_pool_minsize,
        max_size=settings.postgres_pool_maxsize,
        ssl=ssl,
        init=_setup_pg_connection,
    )
    async with _pg_pool.acquire() as conn:
        await _setup_pg_connection(conn)
        for statement in PG_SCHEMA:
            await conn.execute(statement)
        await _apply_alters_pg(conn)
    logger.info(
        "postgres_initialized",
        database=settings.postgres_database,
        schema=settings.postgres_schema,
    )
    return CompatPool("postgres", pg_pool=_pg_pool)


async def _init_sqlite() -> CompatPool:
    settings = get_settings()
    path = Path(settings.sqlite_path)
    if not path.is_absolute():
        path = Path(__file__).resolve().parents[2] / path
    path.parent.mkdir(parents=True, exist_ok=True)
    conn = await aiosqlite.connect(path)
    try:
        for statement in SQLITE_SCHEMA:
            await conn.execute(statement)
        await _apply_alters_sqlite(conn)
        await conn.commit()
    finally:
        await conn.close()
    logger.info("sqlite_initialized", path=str(path))
    return CompatPool("sqlite", sqlite_path=str(path))


async def init_db() -> None:
    """按 DB_BACKEND 初始化 sqlite 演示库或 postgres 正式库。"""
    global _compat_pool, _backend

    if _compat_pool is not None:
        return

    settings = get_settings()
    _backend = (settings.db_backend or "sqlite").strip().lower()
    if _backend in {"postgres", "postgresql", "pg"}:
        _backend = "postgres"
        _compat_pool = await _init_postgres()
        return
    _backend = "sqlite"
    _compat_pool = await _init_sqlite()


async def init_mysql() -> None:
    await init_db()


def get_pool() -> CompatPool | None:
    return _compat_pool


def get_mysql_pool() -> CompatPool | None:
    return _compat_pool


async def close_pool() -> None:
    global _pg_pool, _compat_pool
    if _pg_pool is not None:
        await _pg_pool.close()
        _pg_pool = None
    _compat_pool = None
    logger.info("db_pool_closed")


async def close_mysql_pool() -> None:
    await close_pool()
