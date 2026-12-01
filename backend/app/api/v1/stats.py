from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.core.security import require_admin
from app.db.session import get_db
from app.services.admin_service import compute_overview

router = APIRouter(prefix="/api/v1/stats", tags=["stats"])


@router.get("/overview")
def stats_overview(db: Session = Depends(get_db), _: None = Depends(require_admin)):
    return compute_overview(db)