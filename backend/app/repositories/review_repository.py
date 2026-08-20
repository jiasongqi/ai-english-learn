"""单词复习进度。"""

from __future__ import annotations

from typing import Optional

from app.core.db import get_mysql_pool


def _map_review(row) -> dict:
    return {
        "word": row[0],
        "ef": float(row[1] or 2.5),
        "interval_days": int(row[2] or 0),
        "repetitions": int(row[3] or 0),
        "next_review_date": row[4],
        "lapses": int(row[5] or 0),
        "stability": float(row[6] or 0) if len(row) > 6 else 0.0,
        "difficulty": float(row[7] or 5) if len(row) > 7 else 5.0,
        "last_review_date": row[8] if len(row) > 8 else None,
    }


async def get_review(user_id: int, word: str) -> Optional[dict]:
    pool = get_mysql_pool()
    if pool is None:
        return None
    async with pool.acquire() as conn:
        async with conn.cursor() as cur:
            await cur.execute(
                "SELECT word, ef, interval_days, repetitions, next_review_date, lapses, "
                "stability, difficulty, last_review_date "
                "FROM word_reviews WHERE user_id = %s AND word = %s",
                (user_id, word),
            )
            row = await cur.fetchone()
    if row is None:
        return None
    return _map_review(row)


async def upsert_review(
    user_id: int,
    word: str,
    ef: float,
    interval_days: int,
    repetitions: int,
    next_review_date,
    lapses: int,
    stability: float = 0,
    difficulty: float = 5,
    last_review_date=None,
) -> None:
    pool = get_mysql_pool()
    if pool is None:
        return
    async with pool.acquire() as conn:
        async with conn.cursor() as cur:
            await cur.execute(
                "SELECT word FROM word_reviews WHERE user_id = %s AND word = %s",
                (user_id, word),
            )
            exists = await cur.fetchone()
            if exists:
                await cur.execute(
                    "UPDATE word_reviews SET ef = %s, interval_days = %s, repetitions = %s, "
                    "next_review_date = %s, lapses = %s, stability = %s, difficulty = %s, "
                    "last_review_date = %s WHERE user_id = %s AND word = %s",
                    (
                        ef,
                        interval_days,
                        repetitions,
                        next_review_date,
                        lapses,
                        stability,
                        difficulty,
                        last_review_date,
                        user_id,
                        word,
                    ),
                )
            else:
                await cur.execute(
                    "INSERT INTO word_reviews "
                    "(user_id, word, ef, interval_days, repetitions, next_review_date, lapses, "
                    "stability, difficulty, last_review_date) "
                    "VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s)",
                    (
                        user_id,
                        word,
                        ef,
                        interval_days,
                        repetitions,
                        next_review_date,
                        lapses,
                        stability,
                        difficulty,
                        last_review_date,
                    ),
                )


async def list_due(user_id: int, today, limit: int = 8) -> list[dict]:
    pool = get_mysql_pool()
    if pool is None:
        return []
    async with pool.acquire() as conn:
        async with conn.cursor() as cur:
            await cur.execute(
                "SELECT word, next_review_date, repetitions, lapses "
                "FROM word_reviews WHERE user_id = %s AND next_review_date <= %s "
                "ORDER BY next_review_date ASC, lapses DESC LIMIT %s",
                (user_id, today, limit),
            )
            rows = await cur.fetchall()
    return [
        {
            "word": row[0],
            "next_review_date": str(row[1])[:10] if row[1] else "",
            "repetitions": int(row[2] or 0),
            "lapses": int(row[3] or 0),
        }
        for row in rows
    ]


async def count_due(user_id: int, today) -> int:
    pool = get_mysql_pool()
    if pool is None:
        return 0
    async with pool.acquire() as conn:
        async with conn.cursor() as cur:
            await cur.execute(
                "SELECT COUNT(*) FROM word_reviews WHERE user_id = %s AND next_review_date <= %s",
                (user_id, today),
            )
            row = await cur.fetchone()
    return int(row[0] or 0) if row else 0
