"""H5 演示登录，不依赖微信。"""

from unittest.mock import AsyncMock, patch

import pytest
from httpx import ASGITransport, AsyncClient

from app.main import app


@pytest.mark.asyncio
class TestDemoLogin:
    async def test_demo_login_returns_token(self):
        mock_user = {
            "id": 9,
            "openid": "demo:browser-1",
            "nickname": "演示学员",
            "avatar_url": "",
            "total_xp": 0,
            "streak_count": 0,
            "last_streak_date": None,
        }
        with patch(
            "app.services.user_service.user_repository.find_user_by_openid",
            new_callable=AsyncMock,
            return_value=None,
        ), patch(
            "app.services.user_service.user_repository.create_user",
            new_callable=AsyncMock,
            return_value=mock_user,
        ):
            transport = ASGITransport(app=app)
            async with AsyncClient(transport=transport, base_url="http://test") as client:
                resp = await client.post("/api/v1/user/demo-login", json={"device_id": "browser-1"})
        assert resp.status_code == 200
        body = resp.json()
        assert body["code"] == 0
        assert body["data"]["token"]
        assert body["data"]["user"]["id"] == 9
        assert body["data"]["user"]["nickname"] == "演示学员"
