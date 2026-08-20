"""用户服务"""

from __future__ import annotations

import httpx
import structlog

from app.core.auth import create_token
from app.core.config import get_settings
from app.core.exceptions import AuthenticationError
from app.models.user import LoginResponse, UserBrief, UserProfile
from app.repositories import user_repository, quiz_repository
from app.services.progress_service import _snapshot

logger = structlog.get_logger()


def _date_str(value) -> str | None:
    if not value:
        return None
    if hasattr(value, "isoformat"):
        return value.isoformat()[:10]
    return str(value)[:10]


def _to_brief(user: dict, snap: dict) -> UserBrief:
    return UserBrief(
        id=user["id"],
        nickname=user.get("nickname") or "学习者",
        avatar_url=user.get("avatar_url") or "",
        total_xp=user.get("total_xp") or 0,
        streak_count=user.get("streak_count") or 0,
        last_streak_date=_date_str(user.get("last_streak_date")),
        heart_count=snap["heart_count"],
        daily_cleared=snap["daily_cleared"],
        max_hearts=snap["max_hearts"],
        is_vip=snap["is_vip"],
        vip_until=snap["vip_until"],
        streak_freezes=int(user.get("streak_freezes") or snap.get("streak_freezes") or 0),
        cefr_level=user.get("cefr_level") or snap.get("cefr_level"),
    )

WX_CODE2SESSION_URL = "https://api.weixin.qq.com/sns/jscode2session"


async def wx_code_to_openid(code: str) -> str:
    """调用微信 jscode2session 获取 openid。"""
    settings = get_settings()
    if not settings.wechat_app_id or not settings.wechat_app_secret:
        raise AuthenticationError("微信登录未配置")

    try:
        async with httpx.AsyncClient(timeout=10) as client:
            resp = await client.get(
                WX_CODE2SESSION_URL,
                params={
                    "appid": settings.wechat_app_id,
                    "secret": settings.wechat_app_secret,
                    "js_code": code,
                    "grant_type": "authorization_code",
                },
            )
            data = resp.json()
    except httpx.HTTPError as exc:
        logger.error("wx_login_request_failed", error=str(exc), exc_info=True)
        raise AuthenticationError("微信登录服务暂时不可用，请稍后重试") from exc
    except ValueError as exc:  # resp.json() 解析失败
        logger.error("wx_login_invalid_response", error=str(exc), exc_info=True)
        raise AuthenticationError("微信登录失败，请重试") from exc

    if "openid" not in data:
        logger.error(
            "wx_login_failed",
            errcode=data.get("errcode"),
            errmsg=data.get("errmsg"),
            appid=settings.wechat_app_id,
        )
        raise AuthenticationError("微信登录失败，请重试")

    return data["openid"]


async def handle_login(code: str) -> LoginResponse:
    """微信登录：code -> openid -> 查/建用户 -> JWT。"""
    openid = await wx_code_to_openid(code)

    user = await user_repository.find_user_by_openid(openid)
    if user is None:
        user = await user_repository.create_user(openid)

    token = create_token(user_id=user["id"], openid=openid)
    snap = _snapshot(user)

    return LoginResponse(
        token=token,
        user=_to_brief(user, snap),
    )


async def handle_demo_login(device_id: str) -> LoginResponse:
    """H5 / 本地预览登录，不走微信。"""
    safe = "".join(ch for ch in (device_id or "guest") if ch.isalnum() or ch in "-_")[:64] or "guest"
    openid = f"demo:{safe}"
    user = await user_repository.find_user_by_openid(openid)
    if user is None:
        user = await user_repository.create_user(openid)
        await user_repository.update_user_profile(user["id"], "演示学员", None)
        user["nickname"] = "演示学员"

    token = create_token(user_id=user["id"], openid=openid)
    snap = _snapshot(user)
    return LoginResponse(
        token=token,
        user=_to_brief({**user, "nickname": user.get("nickname") or "演示学员"}, snap),
    )


async def get_profile(user_id: int) -> UserProfile:
    """获取用户档案，含统计聚合。"""
    user = await user_repository.get_user_by_id(user_id)
    if user is None:
        raise AuthenticationError("用户不存在")

    quiz_count = await quiz_repository.get_user_quiz_count(user_id)
    answer_stats = await quiz_repository.get_user_answer_stats(user_id)
    snap = _snapshot(user)

    return UserProfile(
        id=user["id"],
        nickname=user["nickname"],
        avatar_url=user["avatar_url"],
        total_xp=user["total_xp"],
        quiz_count=quiz_count,
        correct_count=answer_stats["correct_count"],
        average_accuracy=answer_stats["average_accuracy"],
        streak_count=user.get("streak_count") or 0,
        last_streak_date=_date_str(user.get("last_streak_date")),
        heart_count=snap["heart_count"],
        daily_cleared=snap["daily_cleared"],
        max_hearts=snap["max_hearts"],
        is_vip=snap["is_vip"],
        vip_until=snap["vip_until"],
        streak_freezes=int(user.get("streak_freezes") or snap.get("streak_freezes") or 0),
        cefr_level=user.get("cefr_level") or snap.get("cefr_level"),
    )


async def update_profile(user_id: int, nickname: str | None, avatar_url: str | None) -> None:
    """更新用户档案。"""
    await user_repository.update_user_profile(user_id, nickname, avatar_url)
