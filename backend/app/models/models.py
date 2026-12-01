import enum
from datetime import datetime

from sqlalchemy import Boolean, DateTime, Enum, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.session import Base


class UserRole(str, enum.Enum):
    librarian = "библиотекарь"
    teacher = "педагог"
    social_worker = "сотрудник соцучреждения"


class ProgramStatus(str, enum.Enum):
    draft = "черновик"
    published = "опубликована"


class MaterialType(str, enum.Enum):
    text = "текст"
    presentation = "презентация"
    video = "видео"
    quiz = "квиз"
    instruction = "инструкция"
    photo = "фотография"
    materials_list = "перечень материалов"


class User(Base):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    full_name: Mapped[str] = mapped_column(String(255), nullable=False)
    email: Mapped[str] = mapped_column(String(255), unique=True, index=True, nullable=False)
    hashed_password: Mapped[str] = mapped_column(String(255), nullable=False)
    role: Mapped[str] = mapped_column(Enum(UserRole), nullable=False)
    org_name: Mapped[str] = mapped_column(String(255), nullable=True)
    is_admin: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, nullable=False)

    programs: Mapped[list["Program"]] = relationship(back_populates="creator")


class Program(Base):
    __tablename__ = "programs"

    id: Mapped[str] = mapped_column(String(64), primary_key=True)
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    description: Mapped[str] = mapped_column(Text, default="", nullable=False)
    age_min: Mapped[int] = mapped_column(Integer, nullable=False)
    age_max: Mapped[int] = mapped_column(Integer, nullable=False)
    duration_minutes: Mapped[int] = mapped_column(Integer, nullable=False)
    scenario: Mapped[str] = mapped_column(Text, default="", nullable=False)
    tree_type: Mapped[str] = mapped_column(String(128), nullable=True)
    craft_type: Mapped[str] = mapped_column(String(128), nullable=True)
    required_tools: Mapped[str] = mapped_column(Text, default="[]", nullable=False)
    safety_instructions: Mapped[str] = mapped_column(Text, default="", nullable=False)
    status: Mapped[str] = mapped_column(Enum(ProgramStatus), default=ProgramStatus.draft, nullable=False)
    # Поля для витрины (личного кабинета/каталога): расчёт материалов и квиз
    materials_calc: Mapped[str] = mapped_column(Text, default=None, nullable=True)
    quiz_title: Mapped[str] = mapped_column(String(255), default=None, nullable=True)
    quiz_questions_count: Mapped[int] = mapped_column(Integer, default=0, nullable=True)
    video_url: Mapped[str] = mapped_column(String(512), default=None, nullable=True)
    presentation_url: Mapped[str] = mapped_column(String(512), default=None, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, nullable=False)
    creator_id: Mapped[int] = mapped_column(ForeignKey("users.id"), nullable=True)

    creator: Mapped["User"] = relationship(back_populates="programs")
    materials: Mapped[list["Material"]] = relationship(back_populates="program", cascade="all, delete-orphan")


class Material(Base):
    __tablename__ = "materials"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    program_id: Mapped[str] = mapped_column(ForeignKey("programs.id"), index=True, nullable=False)
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    material_type: Mapped[str] = mapped_column(Enum(MaterialType), nullable=False)
    url: Mapped[str] = mapped_column(String(512), nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, nullable=False)

    program: Mapped["Program"] = relationship(back_populates="materials")


class Session(Base):
    __tablename__ = "sessions"

    id: Mapped[str] = mapped_column(String(64), primary_key=True)
    specialist_id: Mapped[int] = mapped_column(ForeignKey("users.id"), index=True, nullable=False)
    program_id: Mapped[str] = mapped_column(ForeignKey("programs.id"), index=True, nullable=False)
    date: Mapped[datetime] = mapped_column(DateTime, nullable=False)
    venue: Mapped[str] = mapped_column(String(255), nullable=False)
    participants_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    comment: Mapped[str] = mapped_column(Text, nullable=True)