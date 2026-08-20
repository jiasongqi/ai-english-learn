"""错题本：从闯关记录中提取错题。"""

from unittest.mock import AsyncMock, patch

import pytest
from httpx import ASGITransport, AsyncClient

from app.core.auth import create_token
from app.main import app
from app.services.wrong_book_service import collect_wrong_items, paginate_items


def _question(qid: str, stem: str, **kwargs) -> dict:
    return {
        "id": qid,
        "type": "single",
        "stem": stem,
        "options": [
            {"key": "A", "text": "right"},
            {"key": "B", "text": "wrong"},
        ],
        "answer": ["A"],
        "explanation": f"{stem} 解析",
        "knowledge_point": kwargs.get("knowledge_point", "词汇"),
        "difficulty": "easy",
    }


def _record(qid: str, is_correct: bool, selected=None) -> dict:
    return {
        "question_id": qid,
        "selected_answers": selected if selected is not None else (["A"] if is_correct else ["B"]),
        "is_correct": is_correct,
        "duration_ms": 1000,
    }


class TestCollectWrongItems:
    def test_keeps_only_incorrect_answers(self):
        sessions = [
            {
                "quiz_id": "quiz_1",
                "title": "四级词汇",
                "created_at": "2026-08-18 10:00:00",
                "questions": [_question("q1", "abandon"), _question("q2", "benefit")],
                "answer_records": [_record("q1", False), _record("q2", True)],
            }
        ]

        items = collect_wrong_items(sessions)

        assert len(items) == 1
        assert items[0]["question_id"] == "q1"
        assert items[0]["stem"] == "abandon"
        assert items[0]["quiz_title"] == "四级词汇"
        assert items[0]["selected_answers"] == ["B"]
        assert items[0]["correct_answer"] == ["A"]
        assert items[0]["explanation"] == "abandon 解析"

    def test_keeps_core_word_when_present(self):
        question = _question("q1", "Choose the best meaning of 'abandon'.")
        question["word"] = "abandon"
        sessions = [
            {
                "quiz_id": "quiz_1",
                "title": "四级词汇",
                "created_at": "2026-08-18 10:00:00",
                "questions": [question],
                "answer_records": [_record("q1", False)],
            }
        ]
        items = collect_wrong_items(sessions)
        assert items[0]["word"] == "abandon"

    def test_skips_missing_question_and_empty_sessions(self):
        sessions = [
            {
                "quiz_id": "quiz_2",
                "title": "语法",
                "created_at": "2026-08-18 11:00:00",
                "questions": [],
                "answer_records": [_record("ghost", False)],
            },
            {
                "quiz_id": "quiz_3",
                "title": "口语",
                "created_at": "2026-08-18 12:00:00",
                "questions": "not-json",
                "answer_records": None,
            },
        ]

        assert collect_wrong_items(sessions) == []

    def test_parses_json_strings(self):
        import json

        sessions = [
            {
                "quiz_id": "quiz_4",
                "title": "阅读",
                "created_at": "2026-08-18 13:00:00",
                "questions": json.dumps([_question("q9", "despite")]),
                "answer_records": json.dumps([_record("q9", False, ["A", "B"])]),
            }
        ]

        items = collect_wrong_items(sessions)
        assert len(items) == 1
        assert items[0]["knowledge_point"] == "词汇"
        assert items[0]["selected_answers"] == ["A", "B"]

    def test_paginate_items(self):
        items = [{"question_id": f"q{i}"} for i in range(5)]
        page, total = paginate_items(items, page=2, page_size=2)
        assert total == 5
        assert [i["question_id"] for i in page] == ["q2", "q3"]


@pytest.fixture
def auth_header():
    token = create_token(user_id=1, openid="test_openid_123")
    return {"Authorization": f"Bearer {token}"}


@pytest.mark.asyncio
class TestWrongBookAPI:
    async def test_requires_auth(self):
        transport = ASGITransport(app=app)
        async with AsyncClient(transport=transport, base_url="http://test") as client:
            resp = await client.get("/api/v1/user/wrong-questions")
        assert resp.status_code == 401

    async def test_returns_wrong_questions(self, auth_header):
        mock_sessions = [
            {
                "quiz_id": "quiz_1",
                "title": "四级词汇",
                "created_at": "2026-08-18 10:00:00",
                "questions": [_question("q1", "abandon"), _question("q2", "benefit")],
                "answer_records": [_record("q1", False), _record("q2", True)],
            }
        ]
        with patch(
            "app.services.wrong_book_service.quiz_repository.list_user_answered_sessions",
            new_callable=AsyncMock,
            return_value=mock_sessions,
        ):
            transport = ASGITransport(app=app)
            async with AsyncClient(transport=transport, base_url="http://test") as client:
                resp = await client.get(
                    "/api/v1/user/wrong-questions?page=1&page_size=10",
                    headers=auth_header,
                )
        assert resp.status_code == 200
        body = resp.json()
        assert body["code"] == 0
        assert body["data"]["total"] == 1
        assert body["data"]["items"][0]["stem"] == "abandon"
        assert body["data"]["items"][0]["quiz_id"] == "quiz_1"
