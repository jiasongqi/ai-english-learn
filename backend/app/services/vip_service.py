"""VIP 开通（演示：直接延长有效期，不走微信支付）。"""

from __future__ import annotations

from datetime import date, datetime, timedelta
from typing import Any

from app.core.exceptions import AuthenticationError
from app.repositories import user_repository
from app.services.progress_service import is_vip_active

VIP_DAYS = 30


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


def extend_vip(
    current: date | str | None,
    today: date | None = None,
    days: int = VIP_DAYS,
) -> date:
    today = today or _today()
    current_date = _as_date(current)
    base = current_date if current_date and current_date >= today else today
    return base + timedelta(days=days)


async def activate(user_id: int, days: int = VIP_DAYS) -> dict:
    user = await user_repository.get_user_by_id(user_id)
    if user is None:
        raise AuthenticationError("用户不存在")
    today = _today()
    until = extend_vip(user.get("vip_until"), today, days=days)
    await user_repository.update_user_vip(user_id, until)
    from app.services.streak_service import MAX_FREEZES_VIP

    freezes = max(int(user.get("streak_freezes") or 0), MAX_FREEZES_VIP)
    await user_repository.update_user_freezes(user_id, freezes)
    return {
        "is_vip": is_vip_active(until, today),
        "vip_until": until.isoformat(),
        "days": days,
        "streak_freezes": freezes,
    }
