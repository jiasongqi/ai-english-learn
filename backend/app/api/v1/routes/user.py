"""用户路由"""

from fastapi import APIRouter, Depends, Query

from app.core.auth import get_current_user
from app.models.common import ApiResponse
from app.models.user import (
    DemoLoginRequest,
    DemoPayRequest,
    LoginRequest,
    PlacementSubmitRequest,
    UpdateProfileRequest,
)
from app.services import (
    history_service,
    pay_service,
    placement_service,
    progress_service,
    srs_service,
    streak_service,
    user_service,
    vip_service,
    wrong_book_service,
)

router = APIRouter(prefix="/user", tags=["user"])


@router.post("/login", response_model=ApiResponse)
async def login(req: LoginRequest):
    result = await user_service.handle_login(req.code)
    return ApiResponse.success(data=result.model_dump())


@router.post("/demo-login", response_model=ApiResponse)
async def demo_login(req: DemoLoginRequest):
    result = await user_service.handle_demo_login(req.device_id)
    return ApiResponse.success(data=result.model_dump())


@router.get("/profile", response_model=ApiResponse)
async def get_profile(user_id: int = Depends(get_current_user)):
    result = await user_service.get_profile(user_id)
    return ApiResponse.success(data=result.model_dump())


@router.put("/profile", response_model=ApiResponse)
async def update_profile(
    req: UpdateProfileRequest,
    user_id: int = Depends(get_current_user),
):
    await user_service.update_profile(user_id, req.nickname, req.avatar_url)
    return ApiResponse.success()


@router.post("/streak/checkin", response_model=ApiResponse)
async def checkin_streak(user_id: int = Depends(get_current_user)):
    result = await streak_service.checkin(user_id)
    return ApiResponse.success(data=result)


@router.get("/progress", response_model=ApiResponse)
async def get_progress(user_id: int = Depends(get_current_user)):
    result = await progress_service.get_progress(user_id)
    return ApiResponse.success(data=result)


@router.post("/progress/lose-heart", response_model=ApiResponse)
async def lose_heart(user_id: int = Depends(get_current_user)):
    result = await progress_service.consume_heart(user_id)
    return ApiResponse.success(data=result)


@router.post("/progress/complete-level", response_model=ApiResponse)
async def complete_level(user_id: int = Depends(get_current_user)):
    result = await progress_service.complete_level(user_id)
    return ApiResponse.success(data=result)


@router.post("/vip/activate", response_model=ApiResponse)
async def activate_vip(user_id: int = Depends(get_current_user)):
    result = await vip_service.activate(user_id)
    return ApiResponse.success(data=result)


@router.get("/reviews/due", response_model=ApiResponse)
async def due_reviews(
    limit: int = Query(8, ge=1, le=20),
    user_id: int = Depends(get_current_user),
):
    result = await srs_service.due_reviews(user_id, limit)
    return ApiResponse.success(data=result)


@router.get("/wrong-questions", response_model=ApiResponse)
async def get_wrong_questions(
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=50),
    user_id: int = Depends(get_current_user),
):
    result = await wrong_book_service.get_wrong_questions(user_id, page, page_size)
    return ApiResponse.success(data=result.model_dump())


@router.get("/quizzes", response_model=ApiResponse)
async def get_quiz_list(
    page: int = Query(1, ge=1),
    page_size: int = Query(10, ge=1, le=50),
    user_id: int = Depends(get_current_user),
):
    result = await history_service.get_quiz_history(user_id, page, page_size)
    return ApiResponse.success(data=result.model_dump())


@router.get("/quizzes/{quiz_id}", response_model=ApiResponse)
async def get_quiz_detail(
    quiz_id: str,
    user_id: int = Depends(get_current_user),
):
    result = await history_service.get_quiz_detail(quiz_id, user_id)
    if result is None:
        return ApiResponse.error(code=4004, message="闯关记录不存在")
    return ApiResponse.success(data=result.model_dump())


@router.get("/placement", response_model=ApiResponse)
async def start_placement(user_id: int = Depends(get_current_user)):
    result = placement_service.build_placement_quiz()
    return ApiResponse.success(data=result)


@router.post("/placement/submit", response_model=ApiResponse)
async def submit_placement(
    req: PlacementSubmitRequest,
    user_id: int = Depends(get_current_user),
):
    from app.models.quiz import AnswerRecord, Question

    questions = [Question.model_validate(item) for item in req.questions]
    records = [AnswerRecord.model_validate(item) for item in req.answer_records]
    result = await placement_service.submit_placement(user_id, questions, records)
    return ApiResponse.success(data=result)


@router.post("/pay/vip/order", response_model=ApiResponse)
async def create_vip_order(user_id: int = Depends(get_current_user)):
    result = await pay_service.create_vip_order(user_id)
    return ApiResponse.success(data=result)


@router.post("/pay/vip/demo-confirm", response_model=ApiResponse)
async def confirm_demo_pay(
    req: DemoPayRequest,
    user_id: int = Depends(get_current_user),
):
    result = await pay_service.confirm_demo_pay(user_id, req.order_id)
    return ApiResponse.success(data=result)
