import json

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.models.models import MaterialType, Program, ProgramStatus
from app.schemas.schemas import (
    CatalogMaterialOut,
    CatalogProgramDetailOut,
    CatalogProgramOut,
    QuizOut,
)

router = APIRouter(prefix="/api/v1/programs", tags=["catalog"])


def program_to_card(program: Program) -> CatalogProgramOut:
    return CatalogProgramOut(
        id=program.id,
        title=program.title,
        description=program.description,
        age_min=program.age_min,
        age_max=program.age_max,
        duration_minutes=program.duration_minutes,
        tree_type=program.tree_type,
        craft_type=program.craft_type,
    )


@router.get("", response_model=list[CatalogProgramOut])
def list_programs(
    age: int | None = None,
    tree_type: str | None = None,
    max_duration: int | None = None,
    db: Session = Depends(get_db),
):
    query = db.query(Program).filter(Program.status == ProgramStatus.published)
    if age is not None:
        query = query.filter(Program.age_min <= age, Program.age_max >= age)
    if tree_type:
        query = query.filter(Program.tree_type == tree_type)
    if max_duration is not None:
        query = query.filter(Program.duration_minutes <= max_duration)

    programs = query.order_by(Program.title).all()
    return [program_to_card(p) for p in programs]


@router.get("/{program_id}", response_model=CatalogProgramDetailOut)
def get_program(program_id: str, db: Session = Depends(get_db)):
    program = db.get(Program, program_id)
    if program is None or program.status != ProgramStatus.published:
        raise HTTPException(status_code=404, detail="Программа не найдена")

    materials = [
        CatalogMaterialOut(name=m.name, material_type=m.material_type.value, url=m.url)
        for m in program.materials
    ]
    quiz = (
        QuizOut(title=program.quiz_title, questions_count=program.quiz_questions_count or 0)
        if program.quiz_title
        else None
    )
    try:
        required_tools = json.loads(program.required_tools) if program.required_tools else []
    except json.JSONDecodeError:
        required_tools = []

    return CatalogProgramDetailOut(
        id=program.id,
        title=program.title,
        description=program.description,
        age_min=program.age_min,
        age_max=program.age_max,
        duration_minutes=program.duration_minutes,
        tree_type=program.tree_type,
        craft_type=program.craft_type,
        scenario=program.scenario,
        required_tools=required_tools,
        safety_instructions=program.safety_instructions,
        video_url=program.video_url,
        presentation_url=program.presentation_url,
        quiz=quiz,
        materials=materials,
    )