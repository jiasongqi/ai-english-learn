"""口语跟读评分：对比目标句和语音识别文本。"""

from __future__ import annotations

import re
from difflib import SequenceMatcher

_TOKEN = re.compile(r"[a-z0-9']+")


def _normalize(text: str) -> str:
    lowered = (text or "").lower().replace("'", "")
    return " ".join(_TOKEN.findall(lowered))


def _grade(score: int) -> str:
    if score >= 90:
        return "S"
    if score >= 75:
        return "A"
    if score >= 60:
        return "B"
    return "C"


def score_speaking(target_text: str, transcript: str) -> dict:
    target = _normalize(target_text)
    spoken = _normalize(transcript)
    if not target:
        return {
            "score": 0,
            "grade": "C",
            "target_text": target_text,
            "transcript": transcript or "",
        }
    if not spoken:
        return {
            "score": 0,
            "grade": "C",
            "target_text": target_text,
            "transcript": transcript or "",
        }

    char_ratio = SequenceMatcher(None, target, spoken).ratio()
    target_words = target.split()
    spoken_words = spoken.split()
    overlap = len(set(target_words) & set(spoken_words))
    word_ratio = overlap / max(len(target_words), 1)
    blended = 0.65 * char_ratio + 0.35 * word_ratio
    score = int(round(blended * 100))
    if target == spoken:
        score = 100
    score = max(0, min(100, score))
    return {
        "score": score,
        "grade": _grade(score),
        "target_text": target_text,
        "transcript": transcript or "",
    }


def score_request(target_text: str, transcript: str) -> dict:
    return score_speaking(target_text, transcript)
