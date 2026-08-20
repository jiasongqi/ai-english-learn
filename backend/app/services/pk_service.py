"""好友 PK 房间。"""

from __future__ import annotations

import uuid
from typing import Any

from app.core.exceptions import BusinessError
from app.repositories import pk_repository


def room_status(
    guest_id: int | None,
    host_score: dict | None,
    guest_score: dict | None,
) -> str:
    if guest_id is None:
        return "waiting"
    if host_score and guest_score:
        return "finished"
    return "playing"


def decide_pk_winner(host_score: dict | None, guest_score: dict | None) -> str | None:
    if not host_score or not guest_score:
        return None
    host_acc = float(host_score.get("accuracy") or 0)
    guest_acc = float(guest_score.get("accuracy") or 0)
    if host_acc > guest_acc:
        return "host"
    if guest_acc > host_acc:
        return "guest"
    host_ms = int(host_score.get("duration_ms") or 0)
    guest_ms = int(guest_score.get("duration_ms") or 0)
    if host_ms < guest_ms:
        return "host"
    if guest_ms < host_ms:
        return "guest"
    return "draw"


def _public(room: dict) -> dict:
    host_score = room.get("host_score")
    guest_score = room.get("guest_score")
    status = room_status(room.get("guest_user_id"), host_score, guest_score)
    winner = room.get("winner")
    if status == "finished" and not winner:
        winner = decide_pk_winner(host_score, guest_score)
    return {
        "room_id": room["room_id"],
        "quiz_id": room["quiz_id"],
        "title": room.get("title") or "英语 PK",
        "questions": room.get("questions") or [],
        "host_user_id": room["host_user_id"],
        "guest_user_id": room.get("guest_user_id"),
        "host_score": host_score,
        "guest_score": guest_score,
        "status": status,
        "winner": winner,
    }


async def create_room(user_id: int, quiz_id: str, title: str, questions: list[Any]) -> dict:
    if not questions:
        raise BusinessError("没有可对战的题目")
    room_id = f"pk_{uuid.uuid4().hex[:10]}"
    room = await pk_repository.create_room(
        room_id=room_id,
        quiz_id=quiz_id,
        title=title or "英语 PK",
        questions=questions,
        host_user_id=user_id,
    )
    return _public(room)


async def get_room(room_id: str) -> dict:
    room = await pk_repository.get_room(room_id)
    if room is None:
        raise BusinessError("对战房间不存在")
    return _public(room)


async def join_room(room_id: str, user_id: int) -> dict:
    room = await pk_repository.get_room(room_id)
    if room is None:
        raise BusinessError("对战房间不存在")
    if room["host_user_id"] == user_id:
        return _public(room)
    if room.get("guest_user_id") and room["guest_user_id"] != user_id:
        raise BusinessError("房间已经满了")
    updated = await pk_repository.join_room(room_id, user_id)
    return _public(updated or {**room, "guest_user_id": user_id})


async def finish_room(room_id: str, user_id: int, score: dict) -> dict:
    room = await pk_repository.get_room(room_id)
    if room is None:
        raise BusinessError("对战房间不存在")
    role = "host" if room["host_user_id"] == user_id else "guest"
    if role == "guest" and room.get("guest_user_id") not in (None, user_id):
        raise BusinessError("你不在这个房间里")
    payload = {
        "correct_count": int(score.get("correct_count") or 0),
        "total": int(score.get("total") or 0),
        "accuracy": float(score.get("accuracy") or 0),
        "duration_ms": int(score.get("duration_ms") or 0),
    }
    updated = await pk_repository.save_score(room_id, role, payload)
    public = _public(updated or room)
    if public["status"] == "finished":
        public["winner"] = decide_pk_winner(public.get("host_score"), public.get("guest_score"))
    return public
