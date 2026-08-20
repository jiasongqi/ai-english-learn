"""词库本地出题：对标 Quizlet / Anki 的释义选择，不依赖大模型。"""

from __future__ import annotations

import hashlib
import random
import re
import uuid

from app.models.quiz import Question, QuestionOption, QuizGenerateRequest, QuizOutput
from app.services import word_bank_service

_FORCED_WORDS = re.compile(r"必须使用[：:]\s*(.+)")
_TOKEN = re.compile(r"[A-Za-z][A-Za-z'\-]{1,}")
_KEYS = ("A", "B", "C", "D")
_EN_STEMS = (
    'What does "{word}" mean?',
    'Choose the meaning of "{word}".',
    '"{word}" is closest in meaning to:',
)
_ZH_STEMS = (
    'Which word means “{meaning}”?',
    'Pick the English word for “{meaning}”.',
    '“{meaning}” is best translated as:',
)


def extract_forced_words(text: str) -> list[str]:
    match = _FORCED_WORDS.search(text or "")
    if not match:
        return []
    chunk = match.group(1).split("。")[0]
    found: list[str] = []
    seen: set[str] = set()
    for token in _TOKEN.findall(chunk):
        word = token.lower()
        if word in seen:
            continue
        seen.add(word)
        found.append(word)
    return found


def should_use_local_quiz(req: QuizGenerateRequest) -> bool:
    if req.doc_id:
        return False
    if req.word_bank in {"cet4", "cet6"}:
        return True
    if word_bank_service.detect_word_bank(req.user_input):
        return True
    if "听力" in (req.user_input or ""):
        return True
    return bool(extract_forced_words(req.user_input))


def _rng(seed: str) -> random.Random:
    digest = hashlib.md5((seed or "vocab").encode("utf-8")).hexdigest()
    return random.Random(int(digest[:16], 16))


def _difficulty(cefr: str | None) -> str:
    return word_bank_service.resolve_difficulty("mixed", cefr)


def _short_meaning(meaning: str) -> str:
    text = (meaning or "").strip()
    if "；" in text:
        text = text.split("；", 1)[0]
    if "，" in text and len(text) > 16:
        text = text.split("，", 1)[0]
    return text[:18]


def _pick_distractors(
    rng: random.Random,
    pool: list[dict],
    word: str,
    meaning: str,
    pos: str,
    count: int = 3,
) -> list[dict]:
    others = [
        other
        for other in pool
        if str(other.get("word") or "").lower() != word.lower()
        and str(other.get("meaning") or "").strip()
        and str(other.get("meaning") or "").strip() != meaning
    ]
    same_pos = [
        other
        for other in others
        if pos and str(other.get("pos") or "").strip() == pos
    ]
    source = same_pos if len(same_pos) >= count else others
    if len(source) < count:
        return []
    return rng.sample(source, count)


def _explain(word: str, meaning: str, pos: str, rng: random.Random) -> str:
    pos_bit = f"（{pos}）" if pos else ""
    templates = (
        f"{word}{pos_bit}：{meaning}。",
        f"记住 {word}{pos_bit}，核心意思是「{meaning}」。",
        f"{word} 常考释义：{meaning}。",
    )
    return rng.choice(templates)


def build_vocab_quiz(
    targets: list[dict],
    pool: list[dict],
    count: int,
    seed: str,
    title: str = "词汇复习",
    cefr_level: str | None = None,
    listen_mix: bool = True,
    force_listen: bool = False,
) -> QuizOutput:
    rng = _rng(seed)
    items = [item for item in targets if str(item.get("word") or "").strip() and str(item.get("meaning") or "").strip()]
    rng.shuffle(items)
    questions: list[Question] = []
    used_words: set[str] = set()

    for item in items:
        word = str(item.get("word") or "").strip()
        meaning = str(item.get("meaning") or "").strip()
        key = word.lower()
        if key in used_words:
            continue
        pos = str(item.get("pos") or "").strip()
        picks = _pick_distractors(rng, pool, word, meaning, pos)
        if len(picks) < 3:
            continue
        en_to_zh = True if force_listen else bool(rng.getrandbits(1))
        if en_to_zh:
            stem = rng.choice(_EN_STEMS).format(word=word)
            correct = meaning
            option_texts = [meaning] + [str(p["meaning"]).strip() for p in picks]
        else:
            short = _short_meaning(meaning)
            stem = rng.choice(_ZH_STEMS).format(meaning=short)
            correct = word
            option_texts = [word] + [str(p["word"]).strip() for p in picks]
        if len(set(option_texts)) < 4:
            continue
        used_words.add(key)
        rng.shuffle(option_texts)
        options = [QuestionOption(key=_KEYS[i], text=text) for i, text in enumerate(option_texts[:4])]
        answer = [opt.key for opt in options if opt.text == correct][:1]
        if not answer:
            continue
        listen = bool(force_listen or (listen_mix and en_to_zh and rng.random() < 0.35))
        questions.append(
            Question(
                id=f"q{len(questions) + 1}",
                type="single",
                stem="Listen and choose the meaning." if listen else stem,
                options=options,
                answer=answer,
                explanation=_explain(word, meaning, pos, rng),
                knowledge_point="listening" if listen else "vocabulary",
                difficulty=_difficulty(cefr_level or item.get("cefr")),
                word=word,
                listen=listen,
            )
        )
        if len(questions) >= count:
            break

    if len(questions) < 3:
        raise ValueError("词库不足，无法生成本地词汇题")
    return QuizOutput(
        title=title[:40] or "词汇复习",
        summary="根据内置词库生成的释义选择题，适合间隔复习和四级/六级刷词。",
        questions=questions,
    )


def build_local_quiz(
    req: QuizGenerateRequest,
    pinned_words: list[str] | None = None,
    exclude_words: list[str] | None = None,
    seed: str | None = None,
) -> QuizOutput:
    forced = extract_forced_words(req.user_input)
    bank = word_bank_service.detect_word_bank(
        req.user_input,
        explicit=req.word_bank,
        cefr_level=req.cefr_level,
    ) or "cet4"
    pool = word_bank_service.load_word_bank(bank)
    wanted = list(dict.fromkeys([*(pinned_words or []), *forced]))
    targets = word_bank_service.find_words(wanted, banks=(bank, "cet4", "cet6"))
    remaining = req.question_count - len(targets)
    rng_seed = seed or uuid.uuid4().hex
    if remaining > 0:
        sampled = word_bank_service.sample_words(
            bank,
            count=remaining + 6,
            seed=rng_seed,
            pinned=[item["word"] for item in targets],
            exclude=None if forced else exclude_words,
        )
        seen = {item["word"].lower() for item in targets}
        for item in sampled:
            if item["word"].lower() in seen:
                continue
            targets.append(item)
            seen.add(item["word"].lower())
            if len(targets) >= req.question_count + 4:
                break
    title = "今日待复习" if forced else ("四级词汇" if bank == "cet4" else "六级词汇")
    if "口语" in req.user_input:
        title = "词汇练习"
    force_listen = "听力" in (req.user_input or "")
    if force_listen:
        title = "听力选义"
    return build_vocab_quiz(
        targets,
        pool,
        req.question_count,
        rng_seed,
        title=title,
        cefr_level=req.cefr_level,
        listen_mix=not force_listen,
        force_listen=force_listen,
    )
