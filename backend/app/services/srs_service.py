"""FSRS-4.5 间隔重复，对标 Anki 现行默认调度。"""

from __future__ import annotations

import math
import re
from datetime import date, timedelta
from typing import NamedTuple

from app.repositories import review_repository

_WORD = re.compile(r"[A-Za-z][A-Za-z'\-]{1,}")

# FSRS-4.5 默认权重（open-spaced-repetition）
W = (
    0.4072,
    1.1829,
    3.1262,
    15.4722,
    7.2102,
    0.5316,
    1.0651,
    0.0234,
    1.616,
    0.1544,
    1.0824,
    1.9813,
    0.0953,
    0.2975,
    2.2042,
    0.2407,
    2.9466,
)


class Sm2Result(NamedTuple):
    ef: float
    interval: int
    repetitions: int
    next_review: date


class FsrsResult(NamedTuple):
    stability: float
    difficulty: float
    interval: int
    repetitions: int
    next_review: date
    ef: float


def quality_from_correct(is_correct: bool) -> int:
    return 4 if is_correct else 1


def rating_from_correct(is_correct: bool) -> int:
    return 3 if is_correct else 1


def _clip_d(value: float) -> float:
    return min(10.0, max(1.0, float(value)))


def init_stability(rating: int) -> float:
    return max(0.1, float(W[max(1, min(4, rating)) - 1]))


def init_difficulty(rating: int) -> float:
    grade = max(1, min(4, rating))
    return _clip_d(W[4] - math.exp(W[5] * (grade - 1)) + 1)


def retrievability(elapsed_days: int, stability: float) -> float:
    return (1 + max(elapsed_days, 0) / (9 * max(stability, 0.1))) ** -1


def _next_difficulty(difficulty: float, rating: int) -> float:
    delta = difficulty - W[6] * (rating - 3)
    mean = init_difficulty(3)
    return _clip_d(W[7] * mean + (1 - W[7]) * delta)


def _next_stability_success(difficulty: float, stability: float, retr: float, rating: int) -> float:
    hard = W[15] if rating == 2 else 1.0
    easy = W[16] if rating == 4 else 1.0
    grow = (
        math.exp(W[8])
        * (11 - difficulty)
        * (max(stability, 0.1) ** -W[9])
        * (math.exp(W[10] * (1 - retr)) - 1)
        * hard
        * easy
    )
    return max(0.1, stability * (grow + 1))


def _next_stability_fail(difficulty: float, stability: float, retr: float) -> float:
    return max(
        0.1,
        W[11]
        * (max(difficulty, 1.0) ** -W[12])
        * (((stability + 1) ** W[13]) - 1)
        * math.exp(W[14] * (1 - retr)),
    )


def apply_sm2(
    ef: float,
    interval: int,
    repetitions: int,
    quality: int,
    today: date | None = None,
) -> Sm2Result:
    """保留 SM-2 便于对照；正式调度走 FSRS。"""
    today = today or date.today()
    quality = max(0, min(5, int(quality)))
    ease = max(1.3, float(ef or 2.5))
    reps = max(0, int(repetitions or 0))
    gap = max(0, int(interval or 0))

    ease = max(1.3, ease + 0.1 - (5 - quality) * (0.08 + (5 - quality) * 0.02))
    if quality < 3:
        reps = 0
        gap = 1
    elif reps == 0:
        gap = 1
        reps = 1
    elif reps == 1:
        gap = 6
        reps = 2
    else:
        gap = max(1, round(gap * ease))
        reps += 1
    return Sm2Result(round(ease, 4), gap, reps, today + timedelta(days=gap))


def apply_fsrs(
    stability: float,
    difficulty: float,
    interval: int,
    repetitions: int,
    rating: int,
    today: date | None = None,
    elapsed_days: int | None = None,
) -> FsrsResult:
    today = today or date.today()
    rating = max(1, min(4, int(rating)))
    reps = max(0, int(repetitions or 0))
    is_new = reps <= 0 or float(stability or 0) <= 0
    if is_new:
        s = init_stability(rating)
        d = init_difficulty(rating)
        next_reps = 0 if rating < 3 else 1
    else:
        elapsed = interval if elapsed_days is None else max(0, int(elapsed_days))
        retr = retrievability(elapsed, float(stability))
        d = _next_difficulty(float(difficulty or 5), rating)
        if rating < 3:
            s = _next_stability_fail(d, float(stability), retr)
            next_reps = 0
        else:
            s = _next_stability_success(d, float(stability), retr, rating)
            next_reps = reps + 1
    gap = max(1, int(round(s)))
    ef = round(max(1.3, 2.5 + (5 - d) * 0.15), 4)
    return FsrsResult(round(s, 4), round(d, 4), gap, next_reps, today + timedelta(days=gap), ef)


def core_word(question) -> str:
    raw = getattr(question, "word", None)
    if raw is None and isinstance(question, dict):
        raw = question.get("word")
    text = str(raw or "").strip()
    if text:
        match = _WORD.search(text)
        return match.group(0).lower() if match else ""
    stem = getattr(question, "stem", None)
    if stem is None and isinstance(question, dict):
        stem = question.get("stem")
    match = _WORD.search(str(stem or ""))
    return match.group(0).lower() if match else ""


def _as_date(value) -> date | None:
    if value is None or value == "":
        return None
    if isinstance(value, date):
        return value
    return date.fromisoformat(str(value)[:10])


async def record_session(user_id: int, questions: list, answer_records: list) -> None:
    today = date.today()
    answers = {}
    for record in answer_records:
        qid = getattr(record, "question_id", None)
        if qid is None and isinstance(record, dict):
            qid = record.get("question_id")
        answers[qid] = record
    for question in questions:
        word = core_word(question)
        if not word:
            continue
        qid = getattr(question, "id", None)
        if qid is None and isinstance(question, dict):
            qid = question.get("id")
        record = answers.get(qid)
        if record is None:
            continue
        is_correct = getattr(record, "is_correct", None)
        if is_correct is None and isinstance(record, dict):
            is_correct = record.get("is_correct")
        existing = await review_repository.get_review(user_id, word)
        last = _as_date(existing["last_review_date"]) if existing else None
        elapsed = (today - last).days if last else (existing["interval_days"] if existing else 0)
        result = apply_fsrs(
            existing["stability"] if existing else 0,
            existing["difficulty"] if existing else 5,
            existing["interval_days"] if existing else 0,
            existing["repetitions"] if existing else 0,
            rating_from_correct(bool(is_correct)),
            today,
            elapsed_days=elapsed,
        )
        lapses = (existing["lapses"] if existing else 0) + (0 if is_correct else 1)
        await review_repository.upsert_review(
            user_id,
            word,
            result.ef,
            result.interval,
            result.repetitions,
            result.next_review,
            lapses,
            stability=result.stability,
            difficulty=result.difficulty,
            last_review_date=today,
        )


async def due_reviews(user_id: int, limit: int = 8) -> dict:
    today = date.today()
    items = await review_repository.list_due(user_id, today, limit=limit)
    total = await review_repository.count_due(user_id, today)
    return {"items": items, "total": total}
