"""爱心与每日关卡进度。"""

from __future__ import annotations

from datetime import date, datetime
from typing import Any

from app.core.exceptions import AuthenticationError
from app.repositories import user_repository

FREE_MAX_HEARTS = 5
VIP_MAX_HEARTS = 8


def _today() -> date:
    return date.today()


def _as_date(value: Any) -> date | None:
    if value is None or value == "":
        return None
    if isinstance(value, datetime):
        return value.date()
    if isinstance(value, date):
        return value
    return date.fromisoformat(str(value)[:10])


def is_vip_active(vip_until: date | str | None, today: date | None = None) -> bool:
    today = today or _today()
    until = _as_date(vip_until)
    return until is not None and until >= today


def max_hearts(vip: bool) -> int:
    return VIP_MAX_HEARTS if vip else FREE_MAX_HEARTS


def refresh_hearts(
    count: int,
    last_date: date | str | None,
    today: date | None = None,
    vip: bool = False,
) -> tuple[int, date, bool]:
    today = today or _today()
    cap = max_hearts(vip)
    last = _as_date(last_date)
    if last != today:
        return cap, today, True
    return max(0, min(int(count or 0), cap)), today, False


def lose_heart(
    count: int,
    last_date: date | str | None,
    today: date | None = None,
    vip: bool = False,
) -> tuple[int, date]:
    current, day, _ = refresh_hearts(count, last_date, today, vip)
    return max(0, current - 1), day


def apply_daily_cleared(
    cleared: int,
    last_date: date | str | None,
    today: date | None = None,
    increment: bool = False,
) -> tuple[int, date]:
    today = today or _today()
    last = _as_date(last_date)
    value = 0 if last != today else max(0, int(cleared or 0))
    if increment:
        value += 1
    return value, today


def _snapshot(user: dict, today: date | None = None) -> dict:
    today = today or _today()
    vip = is_vip_active(user.get("vip_until"), today)
    hearts, heart_date, _ = refresh_hearts(
        user.get("heart_count") or 0,
        user.get("heart_date"),
        today,
        vip,
    )
    cleared, cleared_date = apply_daily_cleared(
        user.get("daily_cleared") or 0,
        user.get("daily_cleared_date"),
        today,
        increment=False,
    )
    until = _as_date(user.get("vip_until"))
    return {
        "heart_count": hearts,
        "heart_date": heart_date.isoformat(),
        "daily_cleared": cleared,
        "daily_cleared_date": cleared_date.isoformat(),
        "max_hearts": max_hearts(vip),
        "is_vip": vip,
        "vip_until": until.isoformat() if until else None,
        "streak_freezes": int(user.get("streak_freezes") or 0),
        "cefr_level": user.get("cefr_level") or None,
    }


async def _load(user_id: int) -> dict:
    user = await user_repository.get_user_by_id(user_id)
    if user is None:
        raise AuthenticationError("用户不存在")
    return user


async def get_progress(user_id: int) -> dict:
    user = await _load(user_id)
    today = _today()
    snap = _snapshot(user, today)
    await user_repository.update_user_progress(
        user_id,
        snap["heart_count"],
        snap["heart_date"],
        snap["daily_cleared"],
        snap["daily_cleared_date"],
    )
    return snap


async def consume_heart(user_id: int) -> dict:
    user = await _load(user_id)
    today = _today()
    vip = is_vip_active(user.get("vip_until"), today)
    hearts, heart_date = lose_heart(
        user.get("heart_count") or 0,
        user.get("heart_date"),
        today,
        vip,
    )
    cleared, cleared_date = apply_daily_cleared(
        user.get("daily_cleared") or 0,
        user.get("daily_cleared_date"),
        today,
        increment=False,
    )
    await user_repository.update_user_progress(
        user_id, hearts, heart_date, cleared, cleared_date
    )
    snap = _snapshot({**user, "heart_count": hearts, "heart_date": heart_date}, today)
    snap["heart_count"] = hearts
    return snap


async def complete_level(user_id: int) -> dict:
    user = await _load(user_id)
    today = _today()
    vip = is_vip_active(user.get("vip_until"), today)
    hearts, heart_date, _ = refresh_hearts(
        user.get("heart_count") or 0,
        user.get("heart_date"),
        today,
        vip,
    )
    cleared, cleared_date = apply_daily_cleared(
        user.get("daily_cleared") or 0,
        user.get("daily_cleared_date"),
        today,
        increment=True,
    )
    await user_repository.update_user_progress(
        user_id, hearts, heart_date, cleared, cleared_date
    )
    from app.services.streak_service import grant_daily_freeze

    freezes, granted = grant_daily_freeze(
        user.get("streak_freezes") or 0,
        vip,
        cleared,
    )
    if granted:
        await user_repository.update_user_freezes(user_id, freezes)
    snap = _snapshot(
        {
            **user,
            "heart_count": hearts,
            "heart_date": heart_date,
            "daily_cleared": cleared,
            "daily_cleared_date": cleared_date,
            "streak_freezes": freezes,
        },
        today,
    )
    snap["freeze_granted"] = granted
    return snap
