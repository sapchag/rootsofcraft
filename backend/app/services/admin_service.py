import json
from typing import Optional

from fastapi import HTTPException, status
from sqlalchemy import func
from sqlalchemy.orm import Session

from app.models.models import Material, Program, ProgramStatus, Session, User


def slugify(title: str) -> str:
    slug = "".join(ch for ch in title.lower() if ch.isalnum() or ch in "-_")
    return slug or "program"


def generate_program_id(db: Session, title: str) -> str:
    base = slugify(title)
    candidate = base
    counter = 1
    while db.get(Program, candidate) is not None:
        candidate = f"{base}_{counter}"
        counter += 1
    return candidate


def create_program(db: Session, data) -> Program:
    if data.age_max < data.age_min:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail="age_max должен быть >= age_min")
    if data.duration_minutes <= 0:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail="duration_minutes должен быть > 0")
    if not data.safety_instructions.strip():
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="safety_instructions обязателен и непустой",
        )

    program = Program(
        id=generate_program_id(db, data.title),
        title=data.title,
        description=data.description,
        age_min=data.age_min,
        age_max=data.age_max,
        duration_minutes=data.duration_minutes,
        scenario=data.scenario,
        tree_type=data.tree_type,
        craft_type=data.craft_type,
        required_tools=json.dumps(data.required_tools, ensure_ascii=False),
        safety_instructions=data.safety_instructions,
        status=ProgramStatus.draft,
    )
    db.add(program)
    db.commit()
    db.refresh(program)
    return program


def publish_program(db: Session, program_id: str) -> Program:
    program = db.get(Program, program_id)
    if program is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Программа не найдена")
    if program.status == ProgramStatus.published:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Программа уже опубликована")

    missing = [f for f in ("scenario", "safety_instructions", "description") if not getattr(program, f).strip()]
    if missing:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail={"missing_fields": missing},
        )

    program.status = ProgramStatus.published
    db.commit()
    db.refresh(program)
    return program


def attach_material(db: Session, data, program_id: str) -> Material:
    if not data.url.startswith("https://"):
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail="URL должен начинаться с https://")
    from app.models.models import MaterialType

    try:
        mtype = MaterialType(data.material_type)
    except ValueError:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail="Некорректный тип материала")

    program = db.get(Program, program_id)
    if program is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Программа не найдена")
    if program.status != ProgramStatus.published:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Материалы можно привязывать к опубликованным программам")

    material = Material(program_id=program_id, name=data.name, material_type=mtype, url=data.url)
    db.add(material)
    db.commit()
    db.refresh(material)
    return material


def compute_overview(db: Session) -> dict:
    programs_total = db.query(func.count(Program.id)).scalar()
    programs_published = db.query(func.count(Program.id)).filter(Program.status == ProgramStatus.published).scalar()
    specialists_total = db.query(func.count(User.id)).filter(User.is_admin.is_(False)).scalar()
    sessions_total = db.query(func.count(Session.id)).scalar()
    participants_total = db.query(func.coalesce(func.sum(Session.participants_count), 0)).scalar()

    top_raw = (
        db.query(
            Session.program_id,
            func.count(Session.id).label("sessions"),
            func.coalesce(func.sum(Session.participants_count), 0).label("participants"),
        )
        .group_by(Session.program_id)
        .order_by(func.count(Session.id).desc(), func.coalesce(func.sum(Session.participants_count), 0).desc())
        .limit(5)
        .all()
    )
    top_programs = [{"program_id": p, "sessions": s, "participants": pt} for p, s, pt in top_raw]

    return {
        "programs_total": programs_total or 0,
        "programs_published": programs_published or 0,
        "specialists_total": specialists_total or 0,
        "sessions_total": sessions_total or 0,
        "participants_total": int(participants_total or 0),
        "top_programs": top_programs,
    }


def load_sessions_fixture(db: Session, sessions: list[dict]):
    for row in sessions:
        db.add(Session(**row))
    db.commit()