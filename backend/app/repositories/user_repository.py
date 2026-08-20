"""用户数据访问层"""

from __future__ import annotations

from typing import Optional

import structlog

from app.core.db import get_mysql_pool

logger = structlog.get_logger()

_USER_COLUMNS = (
    "id, openid, nickname, avatar_url, total_xp, streak_count, last_streak_date, "
    "heart_count, heart_date, daily_cleared, daily_cleared_date, vip_until, "
    "streak_freezes, cefr_level"
)


def _date_only(value):
    if value is None or value == "":
        return None
    return value.isoformat()[:10] if hasattr(value, "isoformat") else str(value)[:10]


def _map_user(row) -> dict:
    return {
        "id": row[0],
        "openid": row[1],
        "nickname": row[2],
        "avatar_url": row[3],
        "total_xp": row[4],
        "streak_count": int(row[5] or 0),
        "last_streak_date": _date_only(row[6]),
        "heart_count": int(row[7] or 0) if len(row) > 7 else 5,
        "heart_date": _date_only(row[8]) if len(row) > 8 else None,
        "daily_cleared": int(row[9] or 0) if len(row) > 9 else 0,
        "daily_cleared_date": _date_only(row[10]) if len(row) > 10 else None,
        "vip_until": _date_only(row[11]) if len(row) > 11 else None,
        "streak_freezes": int(row[12] or 0) if len(row) > 12 else 0,
        "cefr_level": (str(row[13]) if row[13] else None) if len(row) > 13 else None,
    }


async def find_user_by_openid(openid: str) -> Optional[dict]:
    pool = get_mysql_pool()
    if pool is None:
        return None
    async with pool.acquire() as conn:
        async with conn.cursor() as cur:
            await cur.execute(
                f"SELECT {_USER_COLUMNS} FROM users WHERE openid = %s",
                (openid,),
            )
            row = await cur.fetchone()
            if row is None:
                return None
            return _map_user(row)


async def create_user(openid: str) -> dict:
    pool = get_mysql_pool()
    if pool is None:
        raise RuntimeError("数据库未初始化")
    async with pool.acquire() as conn:
        async with conn.cursor() as cur:
            await cur.execute(
                "INSERT INTO users (openid) VALUES (%s)",
                (openid,),
            )
            user_id = cur.lastrowid
            return {
                "id": user_id,
                "openid": openid,
                "nickname": "学习者",
                "avatar_url": "",
                "total_xp": 0,
                "streak_count": 0,
                "last_streak_date": None,
                "heart_count": 5,
                "heart_date": None,
                "daily_cleared": 0,
                "daily_cleared_date": None,
                "vip_until": None,
                "streak_freezes": 0,
                "cefr_level": None,
            }


async def update_user_profile(user_id: int, nickname: Optional[str], avatar_url: Optional[str]) -> None:
    pool = get_mysql_pool()
    if pool is None:
        return
    fields = []
    values = []
    if nickname is not None:
        fields.append("nickname = %s")
        values.append(nickname)
    if avatar_url is not None:
        fields.append("avatar_url = %s")
        values.append(avatar_url)
    if not fields:
        return
    values.append(user_id)
    async with pool.acquire() as conn:
        async with conn.cursor() as cur:
            await cur.execute(
                f"UPDATE users SET {', '.join(fields)} WHERE id = %s",
                tuple(values),
            )


async def add_user_xp(user_id: int, xp: int) -> None:
    pool = get_mysql_pool()
    if pool is None:
        return
    async with pool.acquire() as conn:
        async with conn.cursor() as cur:
            await cur.execute(
                "UPDATE users SET total_xp = total_xp + %s WHERE id = %s",
                (xp, user_id),
            )


async def get_user_by_id(user_id: int) -> Optional[dict]:
    pool = get_mysql_pool()
    if pool is None:
        return None
    async with pool.acquire() as conn:
        async with conn.cursor() as cur:
            await cur.execute(
                f"SELECT {_USER_COLUMNS} FROM users WHERE id = %s",
                (user_id,),
            )
            row = await cur.fetchone()
            if row is None:
                return None
            return _map_user(row)


async def update_user_streak(user_id: int, streak_count: int, last_streak_date) -> None:
    pool = get_mysql_pool()
    if pool is None:
        return
    async with pool.acquire() as conn:
        async with conn.cursor() as cur:
            await cur.execute(
                "UPDATE users SET streak_count = %s, last_streak_date = %s WHERE id = %s",
                (streak_count, last_streak_date, user_id),
            )


async def update_user_progress(
    user_id: int,
    heart_count: int,
    heart_date,
    daily_cleared: int,
    daily_cleared_date,
) -> None:
    pool = get_mysql_pool()
    if pool is None:
        return
    async with pool.acquire() as conn:
        async with conn.cursor() as cur:
            await cur.execute(
                "UPDATE users SET heart_count = %s, heart_date = %s, "
                "daily_cleared = %s, daily_cleared_date = %s WHERE id = %s",
                (heart_count, heart_date, daily_cleared, daily_cleared_date, user_id),
            )


async def update_user_vip(user_id: int, vip_until) -> None:
    pool = get_mysql_pool()
    if pool is None:
        return
    async with pool.acquire() as conn:
        async with conn.cursor() as cur:
            await cur.execute(
                "UPDATE users SET vip_until = %s WHERE id = %s",
                (vip_until, user_id),
            )


async def update_user_freezes(user_id: int, streak_freezes: int) -> None:
    pool = get_mysql_pool()
    if pool is None:
        return
    async with pool.acquire() as conn:
        async with conn.cursor() as cur:
            await cur.execute(
                "UPDATE users SET streak_freezes = %s WHERE id = %s",
                (max(0, int(streak_freezes)), user_id),
            )


async def update_user_cefr(user_id: int, cefr_level: str | None) -> None:
    pool = get_mysql_pool()
    if pool is None:
        return
    async with pool.acquire() as conn:
        async with conn.cursor() as cur:
            await cur.execute(
                "UPDATE users SET cefr_level = %s WHERE id = %s",
                (cefr_level, user_id),
            )


async def list_leaderboard(limit: int = 20) -> list[dict]:
    pool = get_mysql_pool()
    if pool is None:
        return []
    async with pool.acquire() as conn:
        async with conn.cursor() as cur:
            await cur.execute(
                "SELECT id, nickname, avatar_url, total_xp, streak_count "
                "FROM users ORDER BY total_xp DESC, streak_count DESC, id ASC LIMIT %s",
                (limit,),
            )
            rows = await cur.fetchall()
    return [
        {
            "id": row[0],
            "nickname": row[1],
            "avatar_url": row[2],
            "total_xp": int(row[3] or 0),
            "streak_count": int(row[4] or 0),
        }
        for row in rows
    ]
