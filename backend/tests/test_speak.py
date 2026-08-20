"""口语跟读：按转写文本和目标句打分。"""

from unittest.mock import AsyncMock, patch

import pytest
from httpx import ASGITransport, AsyncClient

from app.core.auth import create_token
from app.main import app
from app.services.speak_service import score_speaking


class TestScoreSpeaking:
    def test_perfect_match_is_100(self):
        result = score_speaking("I have a dream.", "I have a dream")
        assert result["score"] == 100
        assert result["grade"] == "S"

    def test_ignores_case_and_punctuation(self):
        result = score_speaking("Don't give up!", "dont give up")
        assert result["score"] >= 90

    def test_empty_transcript_is_zero(self):
        result = score_speaking("hello world", "")
        assert result["score"] == 0
        assert result["grade"] == "C"

    def test_partial_overlap_is_mid_range(self):
        result = score_speaking("I like reading English books", "I like books")
        assert 30 <= result["score"] < 90
        assert result["grade"] in {"A", "B", "C"}

    def test_unrelated_text_is_low(self):
        result = score_speaking("abandon the plan", "apple banana")
        assert result["score"] < 40


@pytest.fixture
def auth_header():
    token = create_token(user_id=1, openid="test_openid_123")
    return {"Authorization": f"Bearer {token}"}


@pytest.mark.asyncio
class TestSpeakAPI:
    async def test_score_requires_auth(self):
        transport = ASGITransport(app=app)
        async with AsyncClient(transport=transport, base_url="http://test") as client:
            resp = await client.post(
                "/api/v1/speak/score",
                json={"target_text": "hello", "transcript": "hello"},
            )
        assert resp.status_code == 401

    async def test_score_returns_payload(self, auth_header):
        transport = ASGITransport(app=app)
        async with AsyncClient(transport=transport, base_url="http://test") as client:
            resp = await client.post(
                "/api/v1/speak/score",
                headers=auth_header,
                json={"target_text": "hello world", "transcript": "hello world"},
            )
        assert resp.status_code == 200
        body = resp.json()
        assert body["code"] == 0
        assert body["data"]["score"] == 100
        assert body["data"]["grade"] == "S"
        assert body["data"]["target_text"] == "hello world"
