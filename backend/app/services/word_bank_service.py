"""内置英语词库与 CEFR 难度约束。"""

from __future__ import annotations

import hashlib
import json
import random
from functools import lru_cache
from pathlib import Path

DATA_DIR = Path(__file__).resolve().parent.parent / "data" / "word_banks"

_CEFR_DIFFICULTY = {
    "A1": "easy",
    "A2": "easy",
    "B1": "medium",
    "B2": "medium",
    "C1": "hard",
    "C2": "hard",
}

_CEFR_GUIDE = {
    "A1": "使用最基础日常词汇和现在时，句子短，选项简单，避免习语、从句和抽象话题。",
    "A2": "使用常见生活词汇，允许一般过去时和简单将来时，避免学术词和长难句。",
    "B1": "接近大学英语四级：可用常见连接词和复合句，考查高频词释义与搭配。",
    "B2": "接近大学英语四级偏难/六级入门：允许近义词辨析、固定搭配和较短阅读。",
    "C1": "接近大学英语六级：可用学术词汇、复杂从句和语体差异，但仍需讲解清晰。",
    "C2": "接近熟练使用者：可考查习语、语体和细微语义差别，讲解仍需给出中文。",
}


@lru_cache(maxsize=4)
def load_word_bank(bank: str) -> list[dict]:
    path = DATA_DIR / f"{bank}.json"
    if not path.exists():
        raise FileNotFoundError(f"词库不存在: {bank}")
    return json.loads(path.read_text(encoding="utf-8"))


def detect_word_bank(
    user_input: str,
    explicit: str | None = None,
    cefr_level: str | None = None,
) -> str | None:
    if explicit in {"cet4", "cet6"}:
        return explicit

    text = (user_input or "").lower()
    compact = text.replace(" ", "").replace("-", "")
    if any(token in compact for token in ("六级", "cet6")):
        return "cet6"
    if any(token in compact for token in ("四级", "cet4")):
        return "cet4"

    if cefr_level in {"C1", "C2"}:
        return "cet6"
    if cefr_level in {"B1", "B2"}:
        return "cet4"
    return None


def find_words(words: list[str], banks: tuple[str, ...] = ("cet4", "cet6")) -> list[dict]:
    wanted = {str(word).strip().lower() for word in words if str(word).strip()}
    if not wanted:
        return []
    found: list[dict] = []
    seen: set[str] = set()
    for bank in banks:
        try:
            items = load_word_bank(bank)
        except FileNotFoundError:
            continue
        for item in items:
            key = str(item.get("word") or "").lower()
            if key in wanted and key not in seen:
                found.append(item)
                seen.add(key)
            if len(found) == len(wanted):
                return found
    return found


def sample_words(
    bank: str,
    count: int = 8,
    seed: str = "",
    pinned: list[str] | None = None,
    exclude: list[str] | None = None,
) -> list[dict]:
    words = list(load_word_bank(bank))
    if not words:
        return []
    take = min(max(count, 1), len(words))
    digest = hashlib.md5((seed or bank).encode("utf-8")).hexdigest()
    rng = random.Random(int(digest[:8], 16))
    by_key = {str(item.get("word") or "").lower(): item for item in words if item.get("word")}
    chosen: list[dict] = []
    seen: set[str] = set()
    blocked = {str(raw).strip().lower() for raw in (exclude or []) if str(raw).strip()}
    for raw in pinned or []:
        item = by_key.get(str(raw).strip().lower())
        if item is None:
            continue
        key = item["word"].lower()
        if key in seen:
            continue
        chosen.append(item)
        seen.add(key)
        if len(chosen) >= take:
            return chosen
    remaining = [
        item
        for item in words
        if str(item.get("word") or "").lower() not in seen
        and str(item.get("word") or "").lower() not in blocked
    ]
    if len(remaining) < take - len(chosen):
        remaining = [item for item in words if str(item.get("word") or "").lower() not in seen]
    extra = min(take - len(chosen), len(remaining))
    if extra > 0:
        chosen.extend(rng.sample(remaining, extra))
    return chosen


def format_word_bank_section(words: list[dict]) -> str:
    if not words:
        return ""
    lines = [
        "【内置词库约束】",
        "必须优先使用下列单词出题，禁止编造拼写或篡改中文释义。",
        "题干或正确答案应覆盖其中尽可能多的词：",
    ]
    for item in words:
        pos = item.get("pos") or ""
        cefr = item.get("cefr") or ""
        extra = " ".join(part for part in (pos, f"[{cefr}]" if cefr else "") if part)
        lines.append(f"- {item['word']} {extra} {item.get('meaning', '')}".strip())
    lines.append("词汇题的目标词拼写必须与上表完全一致。")
    return "\n".join(lines)


def build_cefr_section(level: str | None) -> str:
    if not level or level not in _CEFR_GUIDE:
        return ""
    return f"【CEFR 等级约束：{level}】\n本套题必须严格符合 CEFR {level}：{_CEFR_GUIDE[level]}"


def resolve_difficulty(difficulty: str, cefr_level: str | None) -> str:
    if difficulty != "mixed":
        return difficulty
    if not cefr_level:
        return difficulty
    return _CEFR_DIFFICULTY.get(cefr_level, difficulty)


def build_quiz_constraints(
    user_input: str,
    difficulty: str,
    cefr_level: str | None = None,
    word_bank: str | None = None,
    question_count: int = 5,
    pinned_words: list[str] | None = None,
) -> tuple[str, str, str]:
    """返回 (difficulty, cefr_section, word_bank_section)。"""
    resolved_difficulty = resolve_difficulty(difficulty, cefr_level)
    cefr_section = build_cefr_section(cefr_level)
    bank = detect_word_bank(user_input, explicit=word_bank, cefr_level=cefr_level)
    words = (
        sample_words(
            bank,
            count=min(8, question_count + 3),
            seed=user_input,
            pinned=pinned_words,
        )
        if bank
        else find_words(pinned_words or [])
    )
    return resolved_difficulty, cefr_section, format_word_bank_section(words)


def sample_placement_targets(count: int = 8, seed: str = "placement") -> list[dict]:
    pool = [item for item in load_word_bank("cet4") if item.get("word") and item.get("meaning")]
    buckets = [
        [item for item in pool if len(str(item["word"])) <= 4],
        [item for item in pool if 5 <= len(str(item["word"])) <= 6],
        [item for item in pool if 7 <= len(str(item["word"])) <= 8],
        [item for item in pool if len(str(item["word"])) >= 9],
    ]
    digest = hashlib.md5(seed.encode("utf-8")).hexdigest()
    rng = random.Random(int(digest[:8], 16))
    picked: list[dict] = []
    seen: set[str] = set()
    per = max(1, count // max(len(buckets), 1))
    for bucket in buckets:
        usable = [item for item in bucket if item["word"].lower() not in seen]
        take = min(per, len(usable))
        chosen = rng.sample(usable, take) if take else []
        for item in chosen:
            picked.append(item)
            seen.add(item["word"].lower())
    if len(picked) < count:
        rest = [item for item in pool if item["word"].lower() not in seen]
        extra = min(count - len(picked), len(rest))
        if extra:
            picked.extend(rng.sample(rest, extra))
    return picked[:count]


