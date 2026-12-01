import json
import uuid
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.security import hash_password, require_admin, get_current_user
from app.db.session import get_db
from app.models.models import User, UserRole, Session as SessionModel, Program
from app.schemas.schemas import AdminSessionOut, RegisterRequest, UserOut
from app.services.admin_service import create_program, publish_program, attach_material, compute_overview

router = APIRouter(prefix="/api/v1/admin", tags=["admin"])


def _user_out(user: User) -> UserOut:
    return UserOut(
        id=user.id,
        full_name=user.full_name,
        email=user.email,
        role=user.role if isinstance(user.role, UserRole) else UserRole(user.role),
        org_name=user.org_name,
        is_admin=user.is_admin,
    )


@router.get("/sessions", response_model=list[AdminSessionOut])
def list_admin_sessions(
    program_id: str | None = None,
    specialist_id: str | None = None,
    db: Session = Depends(get_db),
    _: None = Depends(require_admin),
):
    """Список отчётов о занятиях для админ-панели (со специалистом и программой)."""
    query = db.query(SessionModel, Program, User).join(Program, SessionModel.program_id == Program.id)
    query = query.outerjoin(User, SessionModel.specialist_id == User.id)
    if program_id:
        query = query.filter(SessionModel.program_id == program_id)
    if specialist_id and specialist_id.isdigit():
        query = query.filter(SessionModel.specialist_id == int(specialist_id))

    rows = query.order_by(SessionModel.date.desc()).all()
    result = []
    for session, program, specialist in rows:
        result.append(
            AdminSessionOut(
                id=session.id,
                program_id=session.program_id,
                program_title=program.title if program else None,
                specialist_id=session.specialist_id,
                specialist_name=specialist.full_name if specialist else None,
                date=session.date.isoformat(),
                venue=session.venue,
                participants_count=session.participants_count,
                comment=session.comment,
            )
        )
    return result


@router.post("/bootstrap", include_in_schema=False)
def bootstrap_admin(db: Session = Depends(get_db)):
    """Создаёт тестового администратора. Доступен только в development."""
    if settings.app_env.lower() == "production":
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Not found")
    existing = db.query(User).filter(User.email == settings.bootstrap_admin_email).first()
    if existing:
        return {"status": "already_exists"}
    admin = User(
        full_name=settings.bootstrap_admin_full_name,
        email=settings.bootstrap_admin_email,
        hashed_password=hash_password(settings.bootstrap_admin_password),
        role=UserRole.teacher,
        org_name=settings.bootstrap_admin_org_name,
        is_admin=True,
    )
    db.add(admin)
    db.commit()
    return {"status": "created"}