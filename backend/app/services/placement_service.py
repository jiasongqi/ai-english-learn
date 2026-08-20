"""CEFR 定级测试：约 8 题，按正确数推荐等级。"""

from __future__ import annotations

from copy import deepcopy

from app.models.quiz import AnswerRecord, Question
from app.repositories import user_repository
from app.services.local_quiz_service import build_vocab_quiz
from app.services.scoring_service import compute_score_summary
from app.services.word_bank_service import load_word_bank, sample_placement_targets

CEFR_HINT = {
    "A1": "入门：先从高频短词和日常表达打底。",
    "A2": "初级：适合生活场景和基础时态。",
    "B1": "中级：接近四级，可开始刷搭配和短阅读。",
    "B2": "中高：适合四级偏难和六级入门。",
    "C1": "高级：可挑战六级学术词和长难句。",
}

_CACHED_QUIZ: dict | None = None


def cefr_from_score(correct: int, total: int = 8) -> str:
    if total <= 0:
        return "A1"
    if correct <= 2:
        return "A1"
    if correct <= 4:
        return "A2"
    if correct <= 5:
        return "B1"
    if correct <= 6:
        return "B2"
    return "C1"


def build_placement_quiz() -> dict:
    global _CACHED_QUIZ
    if _CACHED_QUIZ is None:
        targets = sample_placement_targets(8, seed="placement-v1")
        pool = load_word_bank("cet4")
        quiz = build_vocab_quiz(
            targets,
            pool,
            count=8,
            seed="placement-v1",
            title="CEFR 定级测试",
            cefr_level="B1",
            listen_mix=True,
            force_listen=False,
        )
        _CACHED_QUIZ = {
            "quiz_id": "placement",
            "title": quiz.title,
            "summary": "8 道由易到难的词汇题，含听音选义。结果只用来推荐等级，不扣爱心。",
            "questions": [q.model_dump() for q in quiz.questions],
        }
    return deepcopy(_CACHED_QUIZ)


def warmup_placement() -> None:
    build_placement_quiz()


async def submit_placement(
    user_id: int,
    questions: list[Question],
    answer_records: list[AnswerRecord],
) -> dict:
    summary = compute_score_summary(answer_records)
    level = cefr_from_score(summary["correct"], summary["total"] or 8)
    await user_repository.update_user_cefr(user_id, level)
    return {
        "cefr_level": level,
        "accuracy": summary["accuracy"],
        "correct": summary["correct"],
        "total": summary["total"],
        "hint": CEFR_HINT[level],
    }
