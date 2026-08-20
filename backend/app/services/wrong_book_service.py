"""错题本：从历史闯关记录中提取答错的题目。"""

from __future__ import annotations

import json

from app.models.user import WrongQuestionItem, WrongQuestionList
from app.repositories import quiz_repository


def _as_list(value) -> list:
    if value is None:
        return []
    if isinstance(value, str):
        try:
            value = json.loads(value)
        except json.JSONDecodeError:
            return []
    return value if isinstance(value, list) else []


def collect_wrong_items(sessions: list[dict]) -> list[dict]:
    """从闯关会话中提取答错的题目，保持时间倒序（会话本身已按时间倒序）。"""
    items: list[dict] = []
    for session in sessions:
        questions = {
            q.get("id"): q
            for q in _as_list(session.get("questions"))
            if isinstance(q, dict) and q.get("id")
        }
        for record in _as_list(session.get("answer_records")):
            if not isinstance(record, dict):
                continue
            if record.get("is_correct"):
                continue
            question_id = record.get("question_id")
            question = questions.get(question_id)
            if not question:
                continue
            items.append(
                {
                    "quiz_id": session.get("quiz_id") or "",
                    "quiz_title": session.get("title") or "",
                    "created_at": session.get("created_at") or "",
                    "question_id": question_id,
                    "stem": question.get("stem") or "",
                    "options": question.get("options") or [],
                    "correct_answer": question.get("answer") or [],
                    "selected_answers": record.get("selected_answers") or [],
                    "explanation": question.get("explanation") or "",
                    "knowledge_point": question.get("knowledge_point") or "",
                    "word": question.get("word") or "",
                }
            )
    return items


def paginate_items(items: list[dict], page: int, page_size: int) -> tuple[list[dict], int]:
    page = max(int(page), 1)
    page_size = max(int(page_size), 1)
    start = (page - 1) * page_size
    return items[start : start + page_size], len(items)


async def get_wrong_questions(user_id: int, page: int = 1, page_size: int = 20) -> WrongQuestionList:
    sessions = await quiz_repository.list_user_answered_sessions(user_id)
    items = collect_wrong_items(sessions)
    page_items, total = paginate_items(items, page, page_size)
    return WrongQuestionList(
        items=[WrongQuestionItem(**item) for item in page_items],
        total=total,
        page=page,
        page_size=page_size,
    )


