import enum
import json
from typing import Optional

from pydantic import BaseModel, EmailStr, Field

from app.models.models import UserRole


class RegisterRequest(BaseModel):
    full_name: str = Field(..., min_length=1, max_length=255)
    email: EmailStr
    password: str = Field(..., min_length=8, max_length=128)
    role: UserRole
    org_name: Optional[str] = Field(None, max_length=255)


class UserOut(BaseModel):
    id: int
    full_name: str
    email: EmailStr
    role: UserRole
    org_name: Optional[str]
    is_admin: bool

    model_config = {"from_attributes": True}


class RegisterResponse(BaseModel):
    id: int
    profile: UserOut


class LoginRequest(BaseModel):
    email: EmailStr
    password: str


class TokenOut(BaseModel):
    access_token: str
    token_type: str = "Bearer"
    expires_in: int


class ProgramCreate(BaseModel):
    title: str = Field(..., min_length=1, max_length=255)
    description: str = ""
    age_min: int
    age_max: int
    duration_minutes: int
    scenario: str = ""
    tree_type: Optional[str] = None
    craft_type: Optional[str] = None
    required_tools: list[str] = []
    safety_instructions: str = ""


class ProgramOut(BaseModel):
    id: str
    title: str
    description: str
    age_min: int
    age_max: int
    duration_minutes: int
    scenario: str
    tree_type: Optional[str]
    craft_type: Optional[str]
    required_tools: list[str]
    safety_instructions: str
    status: str

    model_config = {"from_attributes": True}

    @classmethod
    def from_orm_with_tools(cls, obj):
        return cls(
            id=obj.id,
            title=obj.title,
            description=obj.description,
            age_min=obj.age_min,
            age_max=obj.age_max,
            duration_minutes=obj.duration_minutes,
            scenario=obj.scenario,
            tree_type=obj.tree_type,
            craft_type=obj.craft_type,
            required_tools=__import__("json").loads(obj.required_tools) if obj.required_tools else [],
            safety_instructions=obj.safety_instructions,
            status=obj.status.value if isinstance(obj.status, enum.Enum) else obj.status,
        )


class MaterialCreate(BaseModel):
    name: str = Field(..., min_length=1, max_length=255)
    material_type: str
    url: str


class MaterialOut(BaseModel):
    id: int
    program_id: str
    name: str
    material_type: str
    url: str

    model_config = {"from_attributes": True}


# ===== Публичная витрина (личный кабинет/каталог специалиста) =====

class CatalogProgramOut(BaseModel):
    """Карточка в каталоге (список)."""
    id: str
    title: str
    description: str
    age_min: int
    age_max: int
    duration_minutes: int
    tree_type: Optional[str]
    craft_type: Optional[str]


class CatalogMaterialOut(BaseModel):
    name: str
    material_type: str
    url: str


class QuizOut(BaseModel):
    title: Optional[str]
    questions_count: int


class CatalogProgramDetailOut(BaseModel):
    """Карточка программы со сценарием, ТБ, медиа и материалами."""
    id: str
    title: str
    description: str
    age_min: int
    age_max: int
    duration_minutes: int
    tree_type: Optional[str]
    craft_type: Optional[str]
    scenario: str
    required_tools: list[str]
    safety_instructions: str
    video_url: Optional[str]
    presentation_url: Optional[str]
    quiz: Optional[QuizOut]
    materials: list[CatalogMaterialOut]


class MatchRequest(BaseModel):
    age: int
    participants_count: int
    duration_minutes: int
    available_tools: list[str] = []
    venue_conditions: str = ""


class MatchItemOut(BaseModel):
    program_id: str
    title: str
    score: float
    reasons: list[str]


class MatchResponse(BaseModel):
    matches: list[MatchItemOut]
    data_gaps: list[str] = []


class ChatRequest(BaseModel):
    question: str
    context: dict = {}


class ChatSourceOut(BaseModel):
    title: str
    relevance: float


class ChatResponse(BaseModel):
    answer: str
    sources: list[ChatSourceOut] = []
    confidence: float


class CalculatorItemOut(BaseModel):
    name: str
    quantity_per_person: float
    total_quantity: float
    unit: str


class CalculatorResponse(BaseModel):
    items: list[CalculatorItemOut]
    notes: list[str] = []


class SessionCreate(BaseModel):
    specialist_id: str
    program_id: str
    date: str
    venue: str
    participants_count: int
    comment: str = ""
    photo_url: Optional[str] = None


class SessionCreatedOut(BaseModel):
    id: str
    quality: list[str] = []


class SessionOut(BaseModel):
    id: str
    program_id: str
    date: str
    venue: str
    participants_count: int
    comment: Optional[str]

    model_config = {"from_attributes": True}


# ===== Админ-панель =====

class AdminProgramOut(BaseModel):
    """Список программ для админ-панели (включая черновики)."""
    id: str
    title: str
    description: str
    age_min: int
    age_max: int
    duration_minutes: int
    tree_type: Optional[str]
    craft_type: Optional[str]
    safety_instructions: str
    status: str
    materials_count: int = 0


class AdminSessionOut(BaseModel):
    """Отчёт о занятии для админ-панели со специалистом и программой."""
    id: str
    program_id: str
    program_title: Optional[str] = None
    specialist_id: Optional[int] = None
    specialist_name: Optional[str] = None
    date: str
    venue: str
    participants_count: int
    comment: Optional[str]