"""爱心与每日关卡：跨天回满、VIP 上限、通关计数。"""

from datetime import date, timedelta
from unittest.mock import AsyncMock, patch

import pytest
from httpx import ASGITransport, AsyncClient

from app.core.auth import create_token
from app.main import app
from app.services.progress_service import (
    FREE_MAX_HEARTS,
    VIP_MAX_HEARTS,
    apply_daily_cleared,
    is_vip_active,
    lose_heart,
    max_hearts,
    refresh_hearts,
)


class TestHearts:
    def test_new_day_refills_to_free_cap(self):
        today = date(2026, 8, 20)
        count, last, refilled = refresh_hearts(1, date(2026, 8, 19), today, False)
        assert count == FREE_MAX_HEARTS
        assert last == today
        assert refilled is True

    def test_same_day_keeps_remaining(self):
        today = date(2026, 8, 20)
        count, last, refilled = refresh_hearts(2, today, today, False)
        assert count == 2
        assert last == today
        assert refilled is False

    def test_lose_heart_stops_at_zero(self):
        today = date(2026, 8, 20)
        count, _ = lose_heart(1, today, today, False)
        assert count == 0
        count, _ = lose_heart(0, today, today, False)
        assert count == 0

    def test_vip_has_higher_cap(self):
        assert max_hearts(False) == FREE_MAX_HEARTS
        assert max_hearts(True) == VIP_MAX_HEARTS
        today = date(2026, 8, 20)
        count, _, _ = refresh_hearts(0, date(2026, 8, 19), today, True)
        assert count == VIP_MAX_HEARTS


class TestDailyLevels:
    def test_new_day_resets_cleared(self):
        today = date(2026, 8, 20)
        cleared, last = apply_daily_cleared(4, date(2026, 8, 19), today, increment=False)
        assert cleared == 0
        assert last == today

    def test_complete_quiz_increments(self):
        today = date(2026, 8, 20)
        cleared, last = apply_daily_cleared(2, today, today, increment=True)
        assert cleared == 3
        assert last == today


class TestVipFlag:
    def test_vip_until_today_is_active(self):
        assert is_vip_active(date(2026, 8, 20), date(2026, 8, 20)) is True

    def test_expired_vip_is_inactive(self):
        assert is_vip_active(date(2026, 8, 19), date(2026, 8, 20)) is False

    def test_missing_vip_is_inactive(self):
        assert is_vip_active(None, date(2026, 8, 20)) is False


@pytest.fixture
def auth_header():
    token = create_token(user_id=1, openid="test_openid_123")
    return {"Authorization": f"Bearer {token}"}


@pytest.mark.asyncio
class TestProgressAPI:
    async def test_get_progress_requires_auth(self):
        transport = ASGITransport(app=app)
        async with AsyncClient(transport=transport, base_url="http://test") as client:
            resp = await client.get("/api/v1/user/progress")
        assert resp.status_code == 401

    async def test_lose_heart_persists(self, auth_header):
        today = date(2026, 8, 20)
        with patch(
            "app.services.progress_service.user_repository.get_user_by_id",
            new_callable=AsyncMock,
            return_value={
                "id": 1,
                "heart_count": 5,
                "heart_date": today,
                "daily_cleared": 1,
                "daily_cleared_date": today,
                "vip_until": None,
            },
        ), patch(
            "app.services.progress_service.user_repository.update_user_progress",
            new_callable=AsyncMock,
        ) as mock_update, patch(
            "app.services.progress_service._today",
            return_value=today,
        ):
            transport = ASGITransport(app=app)
            async with AsyncClient(transport=transport, base_url="http://test") as client:
                resp = await client.post("/api/v1/user/progress/lose-heart", headers=auth_header)
        assert resp.status_code == 200
        body = resp.json()
        assert body["code"] == 0
        assert body["data"]["heart_count"] == 4
        mock_update.assert_awaited()
