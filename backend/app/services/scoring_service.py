"""计分服务"""

from app.models.quiz import AnswerRecord


def compute_max_combo(answer_records: list[AnswerRecord]) -> int:
    best = 0
    current = 0
    for record in answer_records:
        if record.is_correct:
            current += 1
            best = max(best, current)
        else:
            current = 0
    return best


def combo_bonus_xp(max_combo: int) -> int:
    if max_combo >= 5:
        return 5
    if max_combo >= 3:
        return 3
    return 0


def compute_xp_gain(correct: int, max_combo: int = 0) -> int:
    return 10 + max(0, int(correct)) * 2 + combo_bonus_xp(max_combo)


def compute_score_summary(answer_records: list[AnswerRecord]) -> dict:
    total = len(answer_records)
    correct = sum(1 for r in answer_records if r.is_correct)
    accuracy = round(correct / total * 100) if total > 0 else 0
    avg_duration = (
        round(sum(r.duration_ms for r in answer_records) / total) if total > 0 else 0
    )
    max_combo = compute_max_combo(answer_records)
    combo_bonus = combo_bonus_xp(max_combo)

    return {
        "total": total,
        "correct": correct,
        "wrong": total - correct,
        "accuracy": accuracy,
        "avg_duration_ms": avg_duration,
        "max_combo": max_combo,
        "combo_bonus": combo_bonus,
        "xp_gain": compute_xp_gain(correct, max_combo),
    }
