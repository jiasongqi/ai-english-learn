"""连胜打卡：同一天只记一次，连续则 +1，中断则重置。"""

from datetime import date, timedelta
from unittest.mock import AsyncMock, patch

import pytest
from httpx import ASGITransport, AsyncClient

from app.core.auth import create_token
from app.main import app
from app.services.streak_service import apply_checkin


class TestApplyCheckin:
    def test_first_checkin_starts_at_one(self):
        today = date(2026, 8, 19)
        result = apply_checkin(0, None, today)
        assert result.streak_count == 1
        assert result.last_streak_date == today
        assert result.already_checked_in is False

    def test_same_day_is_idempotent(self):
        today = date(2026, 8, 19)
        result = apply_checkin(3, today, today)
        assert result.streak_count == 3
        assert result.already_checked_in is True

    def test_consecutive_day_increments(self):
        today = date(2026, 8, 19)
        yesterday = today - timedelta(days=1)
        result = apply_checkin(3, yesterday, today)
        assert result.streak_count == 4
        assert result.already_checked_in is False

    def test_gap_resets_to_one(self):
        today = date(2026, 8, 19)
        result = apply_checkin(10, date(2026, 8, 10), today)
        assert result.streak_count == 1
        assert result.already_checked_in is False

    def test_one_missed_day_uses_freeze(self):
        today = date(2026, 8, 20)
        result = apply_checkin(5, date(2026, 8, 18), today, freezes=1)
        assert result.streak_count == 6
        assert result.freeze_used is True
        assert result.streak_freezes == 0

    def test_two_missed_days_still_reset(self):
        today = date(2026, 8, 20)
        result = apply_checkin(5, date(2026, 8, 17), today, freezes=1)
        assert result.streak_count == 1
        assert result.freeze_used is False
        assert result.streak_freezes == 1


@pytest.fixture
def auth_header():
    token = create_token(user_id=1, openid="test_openid_123")
    return {"Authorization": f"Bearer {token}"}


@pytest.mark.asyncio
class TestStreakAPI:
    async def test_checkin_requires_auth(self):
        transport = ASGITransport(app=app)
        async with AsyncClient(transport=transport, base_url="http://test") as client:
            resp = await client.post("/api/v1/user/streak/checkin")
        assert resp.status_code == 401

    async def test_checkin_returns_updated_streak(self, auth_header):
        with patch(
            "app.services.streak_service.user_repository.get_user_by_id",
            new_callable=AsyncMock,
            return_value={
                "id": 1,
                "streak_count": 2,
                "last_streak_date": date(2026, 8, 18),
            },
        ), patch(
            "app.services.streak_service.user_repository.update_user_streak",
            new_callable=AsyncMock,
        ) as mock_update, patch(
            "app.services.streak_service._today",
            return_value=date(2026, 8, 19),
        ):
            transport = ASGITransport(app=app)
            async with AsyncClient(transport=transport, base_url="http://test") as client:
                resp = await client.post("/api/v1/user/streak/checkin", headers=auth_header)
        assert resp.status_code == 200
        body = resp.json()
        assert body["code"] == 0
        assert body["data"]["streak_count"] == 3
        mock_update.assert_awaited()
