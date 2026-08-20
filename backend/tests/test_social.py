"""PK、排行榜、VIP。"""

from datetime import date, timedelta
from unittest.mock import AsyncMock, patch

import pytest
from httpx import ASGITransport, AsyncClient

from app.core.auth import create_token
from app.main import app
from app.services.pk_service import decide_pk_winner, room_status
from app.services.vip_service import extend_vip


class TestPkLogic:
    def test_waiting_until_guest_joins(self):
        assert room_status(guest_id=None, host_score=None, guest_score=None) == "waiting"

    def test_playing_when_guest_joined(self):
        assert room_status(guest_id=2, host_score=None, guest_score=None) == "playing"

    def test_finished_when_both_scored(self):
        host = {"accuracy": 80, "duration_ms": 1000}
        guest = {"accuracy": 60, "duration_ms": 900}
        assert room_status(guest_id=2, host_score=host, guest_score=guest) == "finished"
        assert decide_pk_winner(host, guest) == "host"

    def test_tie_goes_to_faster_player(self):
        host = {"accuracy": 80, "duration_ms": 2000}
        guest = {"accuracy": 80, "duration_ms": 1000}
        assert decide_pk_winner(host, guest) == "guest"

    def test_exact_tie(self):
        score = {"accuracy": 80, "duration_ms": 1000}
        assert decide_pk_winner(score, score) == "draw"


class TestVipLogic:
    def test_extend_from_empty(self):
        today = date(2026, 8, 20)
        assert extend_vip(None, today, days=30) == date(2026, 9, 19)

    def test_extend_stacks_from_future(self):
        today = date(2026, 8, 20)
        current = date(2026, 9, 1)
        assert extend_vip(current, today, days=10) == date(2026, 9, 11)


@pytest.fixture
def auth_header():
    token = create_token(user_id=1, openid="test_openid_123")
    return {"Authorization": f"Bearer {token}"}


@pytest.fixture
def guest_header():
    token = create_token(user_id=2, openid="guest_openid")
    return {"Authorization": f"Bearer {token}"}


@pytest.mark.asyncio
class TestSocialAPI:
    async def test_leaderboard_requires_auth(self):
        transport = ASGITransport(app=app)
        async with AsyncClient(transport=transport, base_url="http://test") as client:
            resp = await client.get("/api/v1/social/leaderboard")
        assert resp.status_code == 401

    async def test_leaderboard_orders_by_xp(self, auth_header):
        with patch(
            "app.services.social_service.user_repository.list_leaderboard",
            new_callable=AsyncMock,
            return_value=[
                {"id": 3, "nickname": "Ace", "avatar_url": "", "total_xp": 200, "streak_count": 2},
                {"id": 1, "nickname": "Me", "avatar_url": "", "total_xp": 80, "streak_count": 5},
            ],
        ):
            transport = ASGITransport(app=app)
            async with AsyncClient(transport=transport, base_url="http://test") as client:
                resp = await client.get("/api/v1/social/leaderboard", headers=auth_header)
        assert resp.status_code == 200
        items = resp.json()["data"]["items"]
        assert items[0]["nickname"] == "Ace"
        assert items[0]["rank"] == 1
        assert items[1]["is_me"] is True

    async def test_activate_vip(self, auth_header):
        today = date(2026, 8, 20)
        with patch(
            "app.services.vip_service.user_repository.get_user_by_id",
            new_callable=AsyncMock,
            return_value={"id": 1, "vip_until": None},
        ), patch(
            "app.services.vip_service.user_repository.update_user_vip",
            new_callable=AsyncMock,
        ) as mock_update, patch(
            "app.services.vip_service._today",
            return_value=today,
        ):
            transport = ASGITransport(app=app)
            async with AsyncClient(transport=transport, base_url="http://test") as client:
                resp = await client.post("/api/v1/user/vip/activate", headers=auth_header)
        assert resp.status_code == 200
        body = resp.json()["data"]
        assert body["is_vip"] is True
        assert body["vip_until"] == "2026-09-19"
        mock_update.assert_awaited()

    async def test_create_and_finish_pk(self, auth_header, guest_header):
        room = {
            "room_id": "pk_abc",
            "quiz_id": "quiz_1",
            "title": "四级词汇",
            "questions": [{"id": "q1", "stem": "hi", "options": [], "answer": ["A"]}],
            "host_user_id": 1,
            "guest_user_id": None,
            "host_score": None,
            "guest_score": None,
            "status": "waiting",
        }
        created = dict(room)
        joined = {
            **room,
            "guest_user_id": 2,
            "status": "playing",
        }
        finished = {
            **joined,
            "host_score": {"correct_count": 4, "total": 5, "accuracy": 80, "duration_ms": 1000},
            "guest_score": {"correct_count": 3, "total": 5, "accuracy": 60, "duration_ms": 1200},
            "status": "finished",
            "winner": "host",
        }

        with patch(
            "app.services.pk_service.pk_repository.create_room",
            new_callable=AsyncMock,
            return_value=created,
        ), patch(
            "app.services.pk_service.pk_repository.get_room",
            new_callable=AsyncMock,
            side_effect=[room, joined, finished],
        ), patch(
            "app.services.pk_service.pk_repository.join_room",
            new_callable=AsyncMock,
            return_value=joined,
        ), patch(
            "app.services.pk_service.pk_repository.save_score",
            new_callable=AsyncMock,
            return_value=finished,
        ):
            transport = ASGITransport(app=app)
            async with AsyncClient(transport=transport, base_url="http://test") as client:
                create_resp = await client.post(
                    "/api/v1/pk/rooms",
                    headers=auth_header,
                    json={
                        "quiz_id": "quiz_1",
                        "title": "四级词汇",
                        "questions": room["questions"],
                    },
                )
                join_resp = await client.post("/api/v1/pk/rooms/pk_abc/join", headers=guest_header)
                finish_resp = await client.post(
                    "/api/v1/pk/rooms/pk_abc/finish",
                    headers=auth_header,
                    json={"correct_count": 4, "total": 5, "accuracy": 80, "duration_ms": 1000},
                )
        assert create_resp.status_code == 200
        assert create_resp.json()["data"]["room_id"] == "pk_abc"
        assert join_resp.json()["data"]["status"] == "playing"
        assert finish_resp.json()["data"]["winner"] == "host"
