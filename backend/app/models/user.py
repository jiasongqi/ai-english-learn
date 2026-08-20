"""用户相关数据模型"""

from typing import Optional

from pydantic import BaseModel, Field


class LoginRequest(BaseModel):
    code: str = Field(min_length=1, description="wx.login() 返回的 code")


class DemoLoginRequest(BaseModel):
    device_id: str = Field(default="guest", min_length=1, max_length=64)


class LoginResponse(BaseModel):
    token: str
    user: "UserBrief"


class UserBrief(BaseModel):
    id: int
    nickname: str
    avatar_url: str
    total_xp: int
    streak_count: int = 0
    last_streak_date: Optional[str] = None
    heart_count: int = 5
    daily_cleared: int = 0
    max_hearts: int = 5
    is_vip: bool = False
    vip_until: Optional[str] = None
    streak_freezes: int = 0
    cefr_level: Optional[str] = None


class UserProfile(BaseModel):
    id: int
    nickname: str
    avatar_url: str
    total_xp: int
    quiz_count: int
    correct_count: int
    average_accuracy: int
    streak_count: int = 0
    last_streak_date: Optional[str] = None
    heart_count: int = 5
    daily_cleared: int = 0
    max_hearts: int = 5
    is_vip: bool = False
    vip_until: Optional[str] = None
    streak_freezes: int = 0
    cefr_level: Optional[str] = None


class UpdateProfileRequest(BaseModel):
    nickname: Optional[str] = Field(default=None, max_length=100)
    avatar_url: Optional[str] = Field(default=None, max_length=500)


class QuizHistoryItem(BaseModel):
    quiz_id: str
    title: str
    accuracy: float
    question_count: int
    created_at: str


class QuizHistoryList(BaseModel):
    items: list[QuizHistoryItem]
    total: int
    page: int
    page_size: int


class QuizDetailResponse(BaseModel):
    quiz_id: str
    title: str
    summary: str
    user_input: Optional[str] = None
    questions: list  # raw JSON
    answer_records: Optional[list] = None
    report: Optional[dict] = None
    created_at: str


class WrongQuestionItem(BaseModel):
    quiz_id: str
    quiz_title: str
    created_at: str
    question_id: str
    stem: str
    options: list
    correct_answer: list
    selected_answers: list
    explanation: str
    knowledge_point: str
    word: str = ""


class WrongQuestionList(BaseModel):
    items: list[WrongQuestionItem]
    total: int
    page: int
    page_size: int


class SpeakScoreRequest(BaseModel):
    target_text: str = Field(min_length=1, max_length=500)
    transcript: str = Field(default="", max_length=500)


class PkCreateRequest(BaseModel):
    quiz_id: str = Field(min_length=1, max_length=64)
    title: str = Field(default="英语 PK", max_length=255)
    questions: list = Field(min_length=1)


class PkFinishRequest(BaseModel):
    correct_count: int = Field(ge=0)
    total: int = Field(ge=1)
    accuracy: float = Field(ge=0, le=100)
    duration_ms: int = Field(ge=0)


class PlacementSubmitRequest(BaseModel):
    questions: list
    answer_records: list


class DemoPayRequest(BaseModel):
    order_id: str = Field(min_length=4, max_length=64)
