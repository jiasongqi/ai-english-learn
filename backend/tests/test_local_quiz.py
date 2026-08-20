"""词库本地出题，不依赖 DeepSeek。"""

import pytest

from app.models.quiz import QuizGenerateRequest
from app.services.local_quiz_service import (
    build_local_quiz,
    extract_forced_words,
    should_use_local_quiz,
)
from app.services.quiz_service import handle_quiz_generate


class TestExtractForcedWords:
    def test_parses_review_prompt(self):
        text = "请针对这些到期复习单词出 5 道英语词汇题，必须使用：abandon, ability, able。"
        assert extract_forced_words(text) == ["abandon", "ability", "able"]

    def test_empty_without_marker(self):
        assert extract_forced_words("请出时态语法题") == []


class TestShouldUseLocal:
    def test_cet4_shortcut_uses_local(self):
        req = QuizGenerateRequest(user_input="请出四级高频词汇题", word_bank="cet4")
        assert should_use_local_quiz(req) is True

    def test_grammar_topic_stays_llm(self):
        req = QuizGenerateRequest(user_input="日常口语点餐常用句型")
        assert should_use_local_quiz(req) is False

    def test_forced_review_words_use_local(self):
        req = QuizGenerateRequest(user_input="必须使用：abandon, ability")
        assert should_use_local_quiz(req) is True


class TestBuildLocalQuiz:
    def test_cet4_quiz_has_unique_answers(self):
        req = QuizGenerateRequest(user_input="四级词汇", question_count=5, word_bank="cet4")
        quiz = build_local_quiz(req)
        assert len(quiz.questions) == 5
        for question in quiz.questions:
            assert question.word
            assert len(question.options) == 4
            texts = [opt.text for opt in question.options]
            assert len(set(texts)) == 4
            assert question.answer[0] in {opt.key for opt in question.options}

    def test_same_prompt_draws_different_words(self):
        req = QuizGenerateRequest(user_input="四级词汇", question_count=5, word_bank="cet4")
        first = {q.word.lower() for q in build_local_quiz(req, seed="round-a").questions if q.word}
        second = {q.word.lower() for q in build_local_quiz(req, seed="round-b").questions if q.word}
        assert first != second

    def test_excludes_recent_words(self):
        req = QuizGenerateRequest(user_input="四级词汇", question_count=5, word_bank="cet4")
        blocked = ["abandon", "ability", "able", "about", "above"]
        quiz = build_local_quiz(req, exclude_words=blocked, seed="fresh-round")
        words = {q.word.lower() for q in quiz.questions if q.word}
        assert words.isdisjoint(set(blocked))

    def test_forced_words_appear(self):
        req = QuizGenerateRequest(
            user_input="必须使用：abandon, ability, able, about, above",
            question_count=5,
        )
        quiz = build_local_quiz(req)
        words = {q.word.lower() for q in quiz.questions if q.word}
        assert {"abandon", "ability"} <= words

    def test_listening_prompt_marks_listen(self):
        req = QuizGenerateRequest(user_input="请出英语听力选义题", question_count=5, word_bank="cet4")
        quiz = build_local_quiz(req)
        assert quiz.title == "听力选义"
        assert all(q.listen for q in quiz.questions)
        assert all(q.stem == "Listen and choose the meaning." for q in quiz.questions)


@pytest.mark.asyncio
async def test_handle_quiz_generate_cet4_without_llm():
    req = QuizGenerateRequest(user_input="请出四级高频词汇题", question_count=5, word_bank="cet4")
    result = await handle_quiz_generate(req, user_id=None)
    assert result.quiz_id.startswith("quiz_")
    assert len(result.questions) == 5
    assert all(q.word for q in result.questions)
