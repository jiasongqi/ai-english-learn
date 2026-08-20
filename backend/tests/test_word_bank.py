"""CEFR 难度与内置词库"""

from unittest.mock import AsyncMock, patch

import pytest
from pydantic import ValidationError

from app.models.quiz import QuizGenerateRequest
from app.services import word_bank_service


class TestDetectWordBank:
    def test_detect_cet4_from_chinese(self):
        assert word_bank_service.detect_word_bank("请出四级高频词汇题") == "cet4"

    def test_detect_cet6_from_english_alias(self):
        assert word_bank_service.detect_word_bank("CET-6 academic vocabulary") == "cet6"

    def test_explicit_bank_wins(self):
        assert word_bank_service.detect_word_bank("四级词汇", explicit="cet6") == "cet6"

    def test_cefr_b1_defaults_to_cet4(self):
        assert word_bank_service.detect_word_bank("时态语法", cefr_level="B1") == "cet4"

    def test_cefr_c1_defaults_to_cet6(self):
        assert word_bank_service.detect_word_bank("阅读理解", cefr_level="C1") == "cet6"

    def test_generic_topic_without_cefr_has_no_bank(self):
        assert word_bank_service.detect_word_bank("日常口语点餐") is None


class TestSampleAndFormat:
    def test_cet4_bank_not_empty(self):
        words = word_bank_service.load_word_bank("cet4")
        assert len(words) >= 3000
        assert {"word", "meaning"} <= set(words[0].keys())

    def test_cet6_bank_covers_full_list(self):
        words = word_bank_service.load_word_bank("cet6")
        assert len(words) >= 2000
        assert len({item["word"].lower() for item in words}) == len(words)

    def test_sample_words_respects_count(self):
        sampled = word_bank_service.sample_words("cet4", count=8, seed="四级词汇")
        assert len(sampled) == 8
        assert len({item["word"] for item in sampled}) == 8

    def test_sample_keeps_pinned_words(self):
        sampled = word_bank_service.sample_words("cet4", count=6, seed="pin", pinned=["abandon"])
        assert sampled[0]["word"].lower() == "abandon"
        assert len(sampled) == 6

    def test_sample_skips_excluded_words(self):
        sampled = word_bank_service.sample_words(
            "cet4",
            count=6,
            seed="exclude-demo",
            exclude=["abandon", "ability", "able"],
        )
        words = {item["word"].lower() for item in sampled}
        assert "abandon" not in words
        assert "ability" not in words
        assert "able" not in words

    def test_sample_is_deterministic_for_same_seed(self):
        a = [w["word"] for w in word_bank_service.sample_words("cet4", 6, seed="alpha")]
        b = [w["word"] for w in word_bank_service.sample_words("cet4", 6, seed="alpha")]
        c = [w["word"] for w in word_bank_service.sample_words("cet4", 6, seed="beta")]
        assert a == b
        assert a != c

    def test_format_section_lists_words(self):
        section = word_bank_service.format_word_bank_section(
            [{"word": "abandon", "pos": "v.", "meaning": "放弃", "cefr": "B2"}]
        )
        assert "abandon" in section
        assert "放弃" in section
        assert "必须使用" in section or "优先使用" in section

    def test_format_empty_is_blank(self):
        assert word_bank_service.format_word_bank_section([]) == ""


class TestCefrGuidance:
    def test_unknown_level_is_blank(self):
        assert word_bank_service.build_cefr_section(None) == ""
        assert word_bank_service.build_cefr_section("X9") == ""

    def test_a1_mentions_beginner_constraints(self):
        text = word_bank_service.build_cefr_section("A1")
        assert "A1" in text
        assert "简单" in text or "基础" in text

    def test_resolve_difficulty_maps_cefr_when_mixed(self):
        assert word_bank_service.resolve_difficulty("mixed", "A1") == "easy"
        assert word_bank_service.resolve_difficulty("mixed", "B2") == "medium"
        assert word_bank_service.resolve_difficulty("mixed", "C1") == "hard"

    def test_explicit_difficulty_not_overridden(self):
        assert word_bank_service.resolve_difficulty("easy", "C1") == "easy"


class TestQuizGenerateRequestCefr:
    def test_cefr_and_word_bank_optional(self):
        req = QuizGenerateRequest(user_input="四级词汇")
        assert req.cefr_level is None
        assert req.word_bank is None

    def test_valid_cefr_accepted(self):
        req = QuizGenerateRequest(user_input="词汇", cefr_level="B1", word_bank="cet4")
        assert req.cefr_level == "B1"
        assert req.word_bank == "cet4"

    def test_invalid_cefr_rejected(self):
        with pytest.raises(ValidationError):
            QuizGenerateRequest(user_input="词汇", cefr_level="D1")

    def test_invalid_word_bank_rejected(self):
        with pytest.raises(ValidationError):
            QuizGenerateRequest(user_input="词汇", word_bank="toefl")


@pytest.mark.asyncio
async def test_handle_quiz_generate_injects_word_bank_and_cefr():
    from app.models.quiz import Question, QuestionOption, QuizOutput
    from app.services.quiz_service import handle_quiz_generate

    mock_output = QuizOutput(
        title="日常口语",
        summary="点餐表达",
        questions=[
            Question(
                id="q1",
                type="single",
                stem="How do you order coffee?",
                options=[QuestionOption(key="A", text="I'd like a coffee"), QuestionOption(key="B", text="I am coffee")],
                answer=["A"],
                explanation="点餐常用 I'd like。",
                knowledge_point="speaking",
                difficulty="easy",
            )
        ],
    )
    req = QuizGenerateRequest(
        user_input="日常口语点餐常用句型",
        question_count=3,
        cefr_level="A1",
    )

    with patch(
        "app.services.quiz_service.generate_quiz",
        new_callable=AsyncMock,
        return_value=mock_output,
    ) as mock_gen, patch(
        "app.services.quiz_service.fetch_knowledge_context",
        new_callable=AsyncMock,
        return_value="",
    ), patch(
        "app.services.quiz_service.ensure_llm_configured",
    ):
        await handle_quiz_generate(req, user_id=None)

    kwargs = mock_gen.call_args.kwargs
    assert kwargs["cefr_section"]
    assert "A1" in kwargs["cefr_section"]
    assert kwargs["difficulty"] in {"easy", "medium", "hard", "mixed"}
