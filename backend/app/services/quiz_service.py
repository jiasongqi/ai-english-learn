"""出题服务"""

import asyncio
import uuid
from typing import Optional

import structlog

from app.core.config import get_settings
from app.core.exceptions import ContentFilterError, KnowledgeBaseError, QuizGenerationError
from app.core.security import check_content
from app.llm.quiz_chain import generate_quiz
from app.models.quiz import (
    QuizGenerateRequest,
    QuizGenerateResponse,
    QuizOutput,
    QuizTaskCreateResponse,
    QuizTaskStatusResponse,
)
from app.repositories import knowledge_repository, quiz_repository, task_repository
from app.services import image_service, rag_service
from app.services.local_quiz_service import build_local_quiz, extract_forced_words, should_use_local_quiz
from app.services.search_service import fetch_knowledge_context
from app.services.word_bank_service import build_quiz_constraints

logger = structlog.get_logger()

_PLACEHOLDER_KEYS = {"", "sk-xxx", "your_deepseek_api_key", "changeme"}


def _is_placeholder_api_key(key: str) -> bool:
    value = (key or "").strip().lower()
    return value in _PLACEHOLDER_KEYS or value.endswith("_api_key")


def ensure_llm_configured() -> None:
    if _is_placeholder_api_key(get_settings().deepseek_api_key):
        raise QuizGenerationError(
            "DeepSeek API Key 未配置，请在 backend/.env 填写 DEEPSEEK_API_KEY 后重启后端"
        )


def friendly_llm_error(exc: Exception) -> str:
    text = str(exc)
    lowered = text.lower()
    if "authentication fails" in lowered or ("api key" in lowered and "invalid" in lowered):
        return "DeepSeek API Key 无效，请在 backend/.env 填写真实的 DEEPSEEK_API_KEY 后重启后端"
    return text[:500]


async def _maybe_generate_images(
    quiz_output: QuizOutput,
    quiz_id: str,
    user_id: Optional[int],
    generate_images: bool,
) -> Optional[str]:
    """若请求开启了配图，尝试为题目生成配图并写回 question.image_url。

    生图失败绝不影响出题主流程：任何异常都会被捕获并记录日志，题目正常返回（不带图片）。
    """
    if not generate_images:
        return None

    try:
        image_map, notice = await image_service.generate_images_for_quiz(
            quiz_output.questions, user_id, quiz_id
        )
        for q in quiz_output.questions:
            if q.id in image_map:
                q.image_url = image_map[q.id]
        return notice
    except Exception as e:
        logger.error("quiz_image_generation_failed", quiz_id=quiz_id, error=str(e))
        return None


async def _validate_doc_id(req: QuizGenerateRequest, user_id: Optional[int]) -> None:
    """若请求指定了 doc_id，校验用户已登录且文档存在、归属正确且已就绪"""
    if req.doc_id is None:
        return

    if user_id is None:
        raise KnowledgeBaseError("使用知识库出题需要先登录")

    doc = await knowledge_repository.get_document(req.doc_id, user_id)
    if doc is None:
        raise KnowledgeBaseError("知识库文档不存在")

    if doc["status"] != "ready":
        raise KnowledgeBaseError(f"知识库文档尚未就绪（当前状态：{doc['status']}），请稍后重试")


async def _fetch_context(req: QuizGenerateRequest, user_id: Optional[int]) -> str:
    """根据是否指定 doc_id 选择知识库 RAG 或联网搜索获取参考资料"""
    if req.doc_id is not None:
        return await rag_service.fetch_rag_context(req.user_input, user_id, req.doc_id)
    return await fetch_knowledge_context(req.user_input)


async def _due_words(user_id: Optional[int]) -> list[str]:
    if user_id is None:
        return []
    try:
        from app.services import srs_service

        due = await srs_service.due_reviews(user_id, limit=3)
        return [str(item.get("word") or "") for item in due.get("items") or [] if item.get("word")]
    except Exception as exc:
        logger.warning("due_words_lookup_failed", error=str(exc))
        return []


def llm_is_configured() -> bool:
    return not _is_placeholder_api_key(get_settings().deepseek_api_key)


async def _recent_words(user_id: Optional[int]) -> list[str]:
    if user_id is None:
        return []
    try:
        return await quiz_repository.list_recent_question_words(user_id, session_limit=10)
    except Exception as exc:
        logger.warning("recent_words_lookup_failed", error=str(exc))
        return []


async def _generate_quiz_output(
    req: QuizGenerateRequest,
    user_id: Optional[int],
) -> QuizOutput:
    pinned = await _due_words(user_id)
    if should_use_local_quiz(req):
        try:
            forced = extract_forced_words(req.user_input)
            exclude = [] if forced else await _recent_words(user_id)
            return build_local_quiz(
                req,
                pinned_words=pinned if forced else None,
                exclude_words=exclude,
            )
        except Exception as exc:
            logger.error("local_quiz_failed", error=str(exc))
            raise QuizGenerationError(f"词库出题失败：{exc}") from exc

    ensure_llm_configured()
    search_context = await _fetch_context(req, user_id)
    difficulty, cefr_section, word_bank_section = build_quiz_constraints(
        user_input=req.user_input,
        difficulty=req.difficulty,
        cefr_level=req.cefr_level,
        word_bank=req.word_bank,
        question_count=req.question_count,
        pinned_words=pinned,
    )
    try:
        return await generate_quiz(
            user_input=req.user_input,
            question_count=req.question_count,
            difficulty=difficulty,
            search_context=search_context,
            cefr_section=cefr_section,
            word_bank_section=word_bank_section,
        )
    except Exception as exc:
        logger.error("quiz_generation_failed", error=str(exc))
        raise QuizGenerationError(f"题库生成失败：{friendly_llm_error(exc)}") from exc


async def handle_quiz_generate(
    req: QuizGenerateRequest,
    user_id: Optional[int] = None,
) -> QuizGenerateResponse:
    # 内容安全检查
    if not check_content(req.user_input):
        raise ContentFilterError("输入内容包含不当内容，请修改后重试")

    await _validate_doc_id(req, user_id)
    quiz_output = await _generate_quiz_output(req, user_id)

    quiz_id = f"quiz_{uuid.uuid4().hex[:12]}"

    # 按需为题目生成配图（不影响出题主流程）
    image_notice = await _maybe_generate_images(quiz_output, quiz_id, user_id, req.generate_images)

    # 有登录态时落库
    if user_id is not None:
        try:
            await quiz_repository.save_quiz_session(
                quiz_id=quiz_id,
                user_id=user_id,
                title=quiz_output.title,
                summary=quiz_output.summary,
                user_input=req.user_input,
                questions_json=[q.model_dump() for q in quiz_output.questions],
            )
        except Exception as e:
            logger.error("quiz_session_save_failed", error=str(e))

    return QuizGenerateResponse(
        quiz_id=quiz_id,
        title=quiz_output.title,
        summary=quiz_output.summary,
        questions=quiz_output.questions,
        image_notice=image_notice,
    )


# ---- 异步任务模式 ----

async def create_quiz_task(
    req: QuizGenerateRequest,
    user_id: Optional[int] = None,
) -> QuizTaskCreateResponse:
    """创建异步出题任务，立即返回 task_id"""
    if not check_content(req.user_input):
        raise ContentFilterError("输入内容包含不当内容，请修改后重试")

    await _validate_doc_id(req, user_id)
    if not should_use_local_quiz(req):
        ensure_llm_configured()

    task_id = f"task_{uuid.uuid4().hex[:12]}"

    await task_repository.create_task(
        task_id=task_id,
        user_id=user_id,
        user_input=req.user_input,
        question_count=req.question_count,
        difficulty=req.difficulty,
    )

    # 在后台启动生成任务
    asyncio.create_task(_run_quiz_task(task_id, req, user_id))

    return QuizTaskCreateResponse(task_id=task_id)


async def _run_quiz_task(
    task_id: str,
    req: QuizGenerateRequest,
    user_id: Optional[int],
) -> None:
    """后台执行出题任务"""
    try:
        await task_repository.update_task_status(task_id, "running")
        logger.info("quiz_task_started", task_id=task_id)

        quiz_output = await _generate_quiz_output(req, user_id)

        quiz_id = f"quiz_{uuid.uuid4().hex[:12]}"

        # 按需为题目生成配图（不影响出题主流程）
        image_notice = await _maybe_generate_images(quiz_output, quiz_id, user_id, req.generate_images)

        # 有登录态时落库
        if user_id is not None:
            try:
                await quiz_repository.save_quiz_session(
                    quiz_id=quiz_id,
                    user_id=user_id,
                    title=quiz_output.title,
                    summary=quiz_output.summary,
                    user_input=req.user_input,
                    questions_json=[q.model_dump() for q in quiz_output.questions],
                )
            except Exception as e:
                logger.error("quiz_session_save_failed", task_id=task_id, error=str(e))

        result = QuizGenerateResponse(
            quiz_id=quiz_id,
            title=quiz_output.title,
            summary=quiz_output.summary,
            questions=quiz_output.questions,
            image_notice=image_notice,
        )

        await task_repository.update_task_status(
            task_id, "completed", result_json=result.model_dump()
        )
        logger.info("quiz_task_completed", task_id=task_id, quiz_id=quiz_id)

    except Exception as e:
        logger.error("quiz_task_failed", task_id=task_id, error=str(e))
        await task_repository.update_task_status(
            task_id, "failed", error_message=friendly_llm_error(e)
        )


async def get_quiz_task_status(task_id: str) -> QuizTaskStatusResponse:
    """查询任务状态"""
    row = await task_repository.get_task(task_id)
    if row is None:
        raise QuizGenerationError("任务不存在")

    result = None
    if row["status"] == "completed" and row.get("result_json"):
        result = QuizGenerateResponse.model_validate(row["result_json"])

    return QuizTaskStatusResponse(
        task_id=row["task_id"],
        status=row["status"],
        result=result,
        error_message=row.get("error_message"),
    )
