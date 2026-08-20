"""CEFR 定级测试。"""

from unittest.mock import AsyncMock, patch

import pytest
from httpx import ASGITransport, AsyncClient

from app.core.auth import create_token
from app.main import app
from app.models.quiz import AnswerRecord, Question, QuestionOption
from app.services.placement_service import cefr_from_score, build_placement_quiz


class TestCefrFromScore:
    def test_low_score_is_a1(self):
        assert cefr_from_score(1, 8) == "A1"

    def test_mid_score_is_b1(self):
        assert cefr_from_score(5, 8) == "B1"

    def test_high_score_is_c1(self):
        assert cefr_from_score(8, 8) == "C1"


class TestBuildPlacement:
    def test_has_eight_questions(self):
        quiz = build_placement_quiz()
        assert len(quiz["questions"]) == 8
        assert quiz["quiz_id"] == "placement"
        assert any(item.get("listen") for item in quiz["questions"])


@pytest.mark.asyncio
async def test_submit_placement_saves_level():
    token = create_token(user_id=1, openid="o1")
    question = Question(
        id="q1",
        type="single",
        stem="Listen and choose the meaning.",
        options=[QuestionOption(key="A", text="放弃"), QuestionOption(key="B", text="接受")],
        answer=["A"],
        explanation="abandon",
        knowledge_point="listening",
        difficulty="easy",
        word="abandon",
        listen=True,
    )
    record = AnswerRecord(question_id="q1", selected_answers=["A"], is_correct=True, duration_ms=800)
    with patch(
        "app.services.placement_service.user_repository.update_user_cefr",
        new_callable=AsyncMock,
    ) as mock_update:
        transport = ASGITransport(app=app)
        async with AsyncClient(transport=transport, base_url="http://test") as client:
            resp = await client.post(
                "/api/v1/user/placement/submit",
                headers={"Authorization": f"Bearer {token}"},
                json={
                    "questions": [question.model_dump()],
                    "answer_records": [record.model_dump()],
                },
            )
    assert resp.status_code == 200
    body = resp.json()["data"]
    assert body["cefr_level"] == "A1"
    mock_update.assert_awaited()
