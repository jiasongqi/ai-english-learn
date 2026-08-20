"""连胜打卡，支持漏一天时消耗连胜冻结。"""

from __future__ import annotations

from datetime import date, datetime, timedelta
from typing import NamedTuple

from app.core.exceptions import AuthenticationError
from app.repositories import user_repository

MAX_FREEZES_FREE = 1
MAX_FREEZES_VIP = 2
DAILY_GOAL = 5


class CheckinResult(NamedTuple):
    streak_count: int
    last_streak_date: date
    already_checked_in: bool
    freeze_used: bool = False
    streak_freezes: int = 0


def _today() -> date:
    return date.today()


def _as_date(value) -> date | None:
    if value is None or value == "":
        return None
    if isinstance(value, datetime):
        return value.date()
    if isinstance(value, date):
        return value
    return date.fromisoformat(str(value)[:10])


def max_freezes(vip: bool) -> int:
    return MAX_FREEZES_VIP if vip else MAX_FREEZES_FREE


def grant_daily_freeze(current: int, vip: bool, daily_cleared: int) -> tuple[int, bool]:
    if daily_cleared != DAILY_GOAL:
        return max(0, int(current or 0)), False
    cap = max_freezes(vip)
    value = max(0, int(current or 0))
    if value >= cap:
        return value, False
    return value + 1, True


def apply_checkin(
    streak_count: int,
    last_date: date | str | None,
    today: date | None = None,
    freezes: int = 0,
) -> CheckinResult:
    today = today or _today()
    count = max(int(streak_count or 0), 0)
    last = _as_date(last_date)
    remaining = max(0, int(freezes or 0))
    if last == today:
        return CheckinResult(max(count, 1), today, True, False, remaining)
    if last == today - timedelta(days=1):
        return CheckinResult(count + 1, today, False, False, remaining)
    if last == today - timedelta(days=2) and remaining > 0:
        return CheckinResult(count + 1, today, False, True, remaining - 1)
    return CheckinResult(1, today, False, False, remaining)


async def checkin(user_id: int) -> dict:
    user = await user_repository.get_user_by_id(user_id)
    if user is None:
        raise AuthenticationError("用户不存在")

    remaining = int(user.get("streak_freezes") or 0)
    result = apply_checkin(
        user.get("streak_count") or 0,
        user.get("last_streak_date"),
        _today(),
        remaining,
    )
    if not result.already_checked_in:
        await user_repository.update_user_streak(
            user_id,
            result.streak_count,
            result.last_streak_date,
        )
    if result.freeze_used:
        await user_repository.update_user_freezes(user_id, result.streak_freezes)
    return {
        "streak_count": result.streak_count,
        "last_streak_date": result.last_streak_date.isoformat(),
        "already_checked_in": result.already_checked_in,
        "freeze_used": result.freeze_used,
        "streak_freezes": result.streak_freezes,
    }
