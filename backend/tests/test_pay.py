"""VIP 演示支付下单与确认。"""

from unittest.mock import AsyncMock, patch

import pytest
from httpx import ASGITransport, AsyncClient

from app.core.auth import create_token
from app.main import app


@pytest.fixture
def auth_header():
    return {"Authorization": f"Bearer {create_token(user_id=1, openid='demo:web')}"}


@pytest.mark.asyncio
class TestVipPay:
    async def test_create_order_is_demo(self, auth_header):
        with patch(
            "app.services.pay_service.user_repository.get_user_by_id",
            new_callable=AsyncMock,
            return_value={"id": 1, "openid": "demo:web"},
        ), patch(
            "app.services.pay_service.pay_repository.create_order",
            new_callable=AsyncMock,
        ):
            transport = ASGITransport(app=app)
            async with AsyncClient(transport=transport, base_url="http://test") as client:
                resp = await client.post("/api/v1/user/pay/vip/order", headers=auth_header)
        assert resp.status_code == 200
        body = resp.json()["data"]
        assert body["pay_mode"] == "demo"
        assert body["order_id"].startswith("pay_")
        assert float(body["amount_yuan"]) > 0

    async def test_demo_confirm_activates_vip(self, auth_header):
        with patch(
            "app.services.pay_service.pay_repository.get_order",
            new_callable=AsyncMock,
            return_value={
                "order_id": "pay_abc",
                "user_id": 1,
                "status": "pending",
                "amount_fen": 1,
            },
        ), patch(
            "app.services.pay_service.vip_service.activate",
            new_callable=AsyncMock,
            return_value={"is_vip": True, "vip_until": "2026-09-19", "days": 30, "streak_freezes": 2},
        ) as mock_vip, patch(
            "app.services.pay_service.pay_repository.mark_paid",
            new_callable=AsyncMock,
        ):
            transport = ASGITransport(app=app)
            async with AsyncClient(transport=transport, base_url="http://test") as client:
                resp = await client.post(
                    "/api/v1/user/pay/vip/demo-confirm",
                    headers=auth_header,
                    json={"order_id": "pay_abc"},
                )
        assert resp.status_code == 200
        assert resp.json()["data"]["is_vip"] is True
        mock_vip.assert_awaited()
