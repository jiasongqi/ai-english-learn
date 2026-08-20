"""报告服务"""

from typing import Optional

import structlog

from app.llm.report_chain import generate_report
from app.models.quiz import AnswerRecord, Question
from app.models.report import ReportGenerateRequest, ReportGenerateResponse, ReportOutput
from app.repositories import quiz_repository, user_repository
from app.services.scoring_service import compute_score_summary

logger = structlog.get_logger()


def should_use_local_report(questions: list[Question], topic: str = "") -> bool:
    """词汇/听力题已有单词和讲解，不必再等大模型写点评。"""
    if questions and all((question.word or "").strip() for question in questions):
        return True
    return any(marker in topic for marker in ("四级", "六级", "CET-4", "CET-6", "听力选义", "到期复习"))


def build_local_report(
    topic: str,
    questions: list[Question],
    answer_records: list[AnswerRecord],
    score_summary: dict,
) -> ReportOutput:
    answers = {record.question_id: record for record in answer_records}
    mastered: list[str] = []
    weak: list[str] = []
    for question in questions:
        record = answers.get(question.id)
        label = (question.word or question.knowledge_point or question.stem[:24]).strip()
        if record is None:
            continue
        if record.is_correct:
            mastered.append(label)
        else:
            weak.append(label)

    combo = int(score_summary.get("max_combo") or 0)
    if weak:
        advice = [
            "错词已进入间隔复习，明天打开首页的「今日待复习」。",
            "练习模式不扣爱心，适合把错词再过一遍。",
        ]
        if combo >= 3:
            advice.insert(0, f"这局连对 {combo} 题，保持这个节奏。")
    else:
        advice = ["全部答对了。明天再来一组新词，并先清空到期复习。"]

    return ReportOutput(
        accuracy=int(score_summary.get("accuracy") or 0),
        mastered_points=mastered[:8],
        weak_points=weak[:8],
        three_line_summary=[
            f"「{topic}」正确率 {score_summary.get('accuracy', 0)}%",
            f"答对 {score_summary.get('correct', 0)} / {score_summary.get('total', 0)} 题",
            "答对的词会拉长复习间隔，答错的会在明天再见。",
        ],
        advice=advice[:4],
        share_quote="今天又把英语单词往长期记忆里推了一步。",
    )


async def handle_report_generate(
    req: ReportGenerateRequest,
    user_id: Optional[int] = None,
) -> ReportGenerateResponse:
    score_summary = compute_score_summary(req.answer_records)
    from app.services.quiz_service import llm_is_configured

    report_output: ReportOutput | None = None
    use_local = should_use_local_report(req.questions, req.topic)
    if not use_local and llm_is_configured():
        try:
            report_output = await generate_report(
                topic=req.topic,
                questions=req.questions,
                answer_records=req.answer_records,
                score_summary=score_summary,
            )
        except Exception as exc:
            logger.error("report_generation_failed", error=str(exc))
            report_output = None
    if report_output is None:
        report_output = build_local_report(
            req.topic, req.questions, req.answer_records, score_summary
        )

    xp_gain = int(score_summary.get("xp_gain") or 0)
    max_combo = int(score_summary.get("max_combo") or 0)

    if user_id is not None:
        try:
            await quiz_repository.save_answer_record(
                quiz_id=req.quiz_id,
                user_id=user_id,
                records_json=[r.model_dump() for r in req.answer_records],
                total_questions=score_summary["total"],
                correct_count=score_summary["correct"],
                accuracy=score_summary["accuracy"],
            )
            await quiz_repository.save_report(
                quiz_id=req.quiz_id,
                user_id=user_id,
                report_json=report_output.model_dump(),
            )
            await user_repository.add_user_xp(user_id, xp_gain)
            from app.services import streak_service

            await streak_service.checkin(user_id)
        except Exception as e:
            logger.error("report_persist_failed", error=str(e))

        try:
            from app.services import srs_service

            await srs_service.record_session(user_id, req.questions, req.answer_records)
        except Exception as e:
            logger.error("srs_record_failed", error=str(e))

    return ReportGenerateResponse(
        accuracy=report_output.accuracy,
        mastered_points=report_output.mastered_points,
        weak_points=report_output.weak_points,
        three_line_summary=report_output.three_line_summary,
        advice=report_output.advice,
        share_quote=report_output.share_quote,
        xp_gain=xp_gain,
        max_combo=max_combo,
    )
