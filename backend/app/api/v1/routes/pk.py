"""好友 PK。"""

from fastapi import APIRouter, Depends

from app.core.auth import get_current_user
from app.models.common import ApiResponse
from app.models.user import PkCreateRequest, PkFinishRequest
from app.services import pk_service

router = APIRouter(prefix="/pk", tags=["pk"])


@router.post("/rooms", response_model=ApiResponse)
async def create_room(req: PkCreateRequest, user_id: int = Depends(get_current_user)):
    result = await pk_service.create_room(user_id, req.quiz_id, req.title, req.questions)
    return ApiResponse.success(data=result)


@router.get("/rooms/{room_id}", response_model=ApiResponse)
async def get_room(room_id: str, _user_id: int = Depends(get_current_user)):
    result = await pk_service.get_room(room_id)
    return ApiResponse.success(data=result)


@router.post("/rooms/{room_id}/join", response_model=ApiResponse)
async def join_room(room_id: str, user_id: int = Depends(get_current_user)):
    result = await pk_service.join_room(room_id, user_id)
    return ApiResponse.success(data=result)


@router.post("/rooms/{room_id}/finish", response_model=ApiResponse)
async def finish_room(
    room_id: str,
    req: PkFinishRequest,
    user_id: int = Depends(get_current_user),
):
    result = await pk_service.finish_room(room_id, user_id, req.model_dump())
    return ApiResponse.success(data=result)
