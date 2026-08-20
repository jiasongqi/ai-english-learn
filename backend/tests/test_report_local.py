"""无大模型时也能生成复盘报告。"""

import pytest

from app.models.quiz import AnswerRecord, Question, QuestionOption
from app.models.report import ReportGenerateRequest
from app.services.report_service import build_local_report, handle_report_generate
from app.services.scoring_service import compute_score_summary


def _question(qid: str, word: str, meaning: str) -> Question:
    return Question(
        id=qid,
        type="single",
        stem=f'What does "{word}" mean?',
        options=[QuestionOption(key="A", text=meaning), QuestionOption(key="B", text="other")],
        answer=["A"],
        explanation=f"{word}：{meaning}",
        knowledge_point="vocabulary",
        difficulty="easy",
        word=word,
    )


class TestLocalReport:
    def test_vocab_questions_skip_llm(self):
        from app.services.report_service import should_use_local_report

        questions = [_question("q1", "abandon", "放弃")]
        assert should_use_local_report(questions, "四级词汇") is True
        grammar = [
            Question(
                id="q1",
                type="single",
                stem="She ____ to school yesterday.",
                options=[QuestionOption(key="A", text="go"), QuestionOption(key="B", text="went")],
                answer=["B"],
                explanation="过去时",
                knowledge_point="tense",
                difficulty="easy",
            )
        ]
        assert should_use_local_report(grammar, "时态语法") is False

    def test_weak_points_come_from_wrong_words(self):
        questions = [_question("q1", "abandon", "放弃"), _question("q2", "ability", "能力")]
        records = [
            AnswerRecord(question_id="q1", selected_answers=["B"], is_correct=False, duration_ms=1000),
            AnswerRecord(question_id="q2", selected_answers=["A"], is_correct=True, duration_ms=1000),
        ]
        summary = compute_score_summary(records)
        report = build_local_report("四级词汇", questions, records, summary)
        assert "abandon" in report.weak_points
        assert "ability" in report.mastered_points
        assert report.accuracy == 50


@pytest.mark.asyncio
async def test_vocab_report_does_not_call_llm(monkeypatch):
    async def boom(*_args, **_kwargs):
        raise AssertionError("vocab reports should skip the LLM")

    monkeypatch.setattr("app.services.quiz_service.llm_is_configured", lambda: True)
    monkeypatch.setattr("app.services.report_service.generate_report", boom)

    questions = [_question("q1", "abandon", "放弃")]
    records = [
        AnswerRecord(question_id="q1", selected_answers=["A"], is_correct=True, duration_ms=800),
    ]
    req = ReportGenerateRequest(
        quiz_id="quiz_vocab_fast",
        topic="四级词汇",
        questions=questions,
        answer_records=records,
    )
    result = await handle_report_generate(req, user_id=None)
    assert result.accuracy == 100
    assert result.xp_gain == 12


@pytest.mark.asyncio
async def test_handle_report_generate_without_llm():
    questions = [_question("q1", "abandon", "放弃")]
    records = [
        AnswerRecord(question_id="q1", selected_answers=["A"], is_correct=True, duration_ms=800),
    ]
    req = ReportGenerateRequest(
        quiz_id="quiz_local",
        topic="四级词汇",
        questions=questions,
        answer_records=records,
    )
    result = await handle_report_generate(req, user_id=None)
    assert result.accuracy == 100
    assert result.xp_gain == 12
    assert result.share_quote
