from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from app.core.security import require_admin
from app.db.session import get_db
from app.models.models import Program
from app.schemas.schemas import AdminProgramOut, ProgramCreate, ProgramOut
from app.services.admin_service import create_program, publish_program

router = APIRouter(prefix="/api/v1/programs", tags=["programs"])


@router.get("/admin", response_model=list[AdminProgramOut])
def list_programs_admin(db: Session = Depends(get_db), _: None = Depends(require_admin)):
    """Список всех программ для админ-панели, включая черновики."""
    programs = db.query(Program).order_by(Program.created_at.desc()).all()
    result = []
    for p in programs:
        result.append(
            AdminProgramOut(
                id=p.id,
                title=p.title,
                description=p.description,
                age_min=p.age_min,
                age_max=p.age_max,
                duration_minutes=p.duration_minutes,
                tree_type=p.tree_type,
                craft_type=p.craft_type,
                safety_instructions=p.safety_instructions,
                status=p.status.value if hasattr(p.status, "value") else p.status,
                materials_count=len(p.materials),
            )
        )
    return result


@router.post("", response_model=ProgramOut, status_code=status.HTTP_201_CREATED)
def create_program_endpoint(payload: ProgramCreate, db: Session = Depends(get_db), _: None = Depends(require_admin)):
    program = create_program(db, payload)
    return ProgramOut.from_orm_with_tools(program)


@router.put("/{program_id}/publish", response_model=ProgramOut)
def publish_program_endpoint(program_id: str, db: Session = Depends(get_db), _: None = Depends(require_admin)):
    program = publish_program(db, program_id)
    return ProgramOut.from_orm_with_tools(program)