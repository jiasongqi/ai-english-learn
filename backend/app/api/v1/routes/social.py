"""社交排行榜。"""

from fastapi import APIRouter, Depends, Query

from app.core.auth import get_current_user
from app.models.common import ApiResponse
from app.services import social_service

router = APIRouter(prefix="/social", tags=["social"])


@router.get("/leaderboard", response_model=ApiResponse)
async def leaderboard(
    limit: int = Query(20, ge=1, le=50),
    user_id: int = Depends(get_current_user),
):
    result = await social_service.get_leaderboard(user_id, limit)
    return ApiResponse.success(data=result)
