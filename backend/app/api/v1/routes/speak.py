"""口语评分。"""

from fastapi import APIRouter, Depends

from app.core.auth import get_current_user
from app.models.common import ApiResponse
from app.models.user import SpeakScoreRequest
from app.services import speak_service

router = APIRouter(prefix="/speak", tags=["speak"])


@router.post("/score", response_model=ApiResponse)
async def score_speak(req: SpeakScoreRequest, _user_id: int = Depends(get_current_user)):
    result = speak_service.score_speaking(req.target_text, req.transcript)
    return ApiResponse.success(data=result)
