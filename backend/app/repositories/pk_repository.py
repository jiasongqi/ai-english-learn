"""PK 房间数据访问。"""

from __future__ import annotations

import json
from typing import Any, Optional

from app.core.db import get_mysql_pool


def _loads(value: Any, default):
    if value is None or value == "":
        return default
    if isinstance(value, (dict, list)):
        return value
    try:
        return json.loads(value)
    except (TypeError, json.JSONDecodeError):
        return default


def _map_room(row) -> dict:
    return {
        "room_id": row[0],
        "quiz_id": row[1],
        "title": row[2],
        "questions": _loads(row[3], []),
        "host_user_id": int(row[4]),
        "guest_user_id": int(row[5]) if row[5] is not None else None,
        "host_score": _loads(row[6], None),
        "guest_score": _loads(row[7], None),
        "status": row[8],
    }


_COLUMNS = (
    "room_id, quiz_id, title, questions_json, host_user_id, guest_user_id, "
    "host_score_json, guest_score_json, status"
)


async def create_room(
    room_id: str,
    quiz_id: str,
    title: str,
    questions: list,
    host_user_id: int,
) -> dict:
    pool = get_mysql_pool()
    if pool is None:
        raise RuntimeError("数据库未初始化")
    async with pool.acquire() as conn:
        async with conn.cursor() as cur:
            await cur.execute(
                "INSERT INTO pk_rooms (room_id, quiz_id, title, questions_json, host_user_id, status) "
                "VALUES (%s, %s, %s, %s, %s, %s)",
                (
                    room_id,
                    quiz_id,
                    title,
                    json.dumps(questions, ensure_ascii=False),
                    host_user_id,
                    "waiting",
                ),
            )
    return {
        "room_id": room_id,
        "quiz_id": quiz_id,
        "title": title,
        "questions": questions,
        "host_user_id": host_user_id,
        "guest_user_id": None,
        "host_score": None,
        "guest_score": None,
        "status": "waiting",
    }


async def get_room(room_id: str) -> Optional[dict]:
    pool = get_mysql_pool()
    if pool is None:
        return None
    async with pool.acquire() as conn:
        async with conn.cursor() as cur:
            await cur.execute(
                f"SELECT {_COLUMNS} FROM pk_rooms WHERE room_id = %s",
                (room_id,),
            )
            row = await cur.fetchone()
            if row is None:
                return None
            return _map_room(row)


async def join_room(room_id: str, guest_user_id: int) -> Optional[dict]:
    pool = get_mysql_pool()
    if pool is None:
        return None
    async with pool.acquire() as conn:
        async with conn.cursor() as cur:
            await cur.execute(
                "UPDATE pk_rooms SET guest_user_id = %s, status = %s WHERE room_id = %s",
                (guest_user_id, "playing", room_id),
            )
    room = await get_room(room_id)
    if room is not None:
        room["guest_user_id"] = guest_user_id
        room["status"] = "playing"
    return room


async def save_score(room_id: str, role: str, score: dict) -> Optional[dict]:
    column = "host_score_json" if role == "host" else "guest_score_json"
    pool = get_mysql_pool()
    if pool is None:
        return None
    async with pool.acquire() as conn:
        async with conn.cursor() as cur:
            await cur.execute(
                f"UPDATE pk_rooms SET {column} = %s WHERE room_id = %s",
                (json.dumps(score, ensure_ascii=False), room_id),
            )
    room = await get_room(room_id)
    if room is None:
        return None
    if role == "host":
        room["host_score"] = score
    else:
        room["guest_score"] = score
        room["guest_user_id"] = room.get("guest_user_id")
    if room.get("host_score") and room.get("guest_score"):
        room["status"] = "finished"
        async with pool.acquire() as conn:
            async with conn.cursor() as cur:
                await cur.execute(
                    "UPDATE pk_rooms SET status = %s WHERE room_id = %s",
                    ("finished", room_id),
                )
    return room
