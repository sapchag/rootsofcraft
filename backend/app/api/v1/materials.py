import json

from fastapi import APIRouter, Depends, status, HTTPException
from sqlalchemy.orm import Session

from app.core.security import require_admin
from app.db.session import get_db
from app.models.models import Material
from app.schemas.schemas import MaterialCreate, MaterialOut
from app.services.admin_service import attach_material

router = APIRouter(prefix="/api/v1/materials", tags=["materials"])


@router.post("", response_model=MaterialOut, status_code=status.HTTP_201_CREATED)
def create_material_endpoint(payload: MaterialCreate, program_id: str, db: Session = Depends(get_db), _: None = Depends(require_admin)):
    material = attach_material(db, payload, program_id)
    return MaterialOut.model_validate(material)


@router.delete("/{material_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_material_endpoint(material_id: int, db: Session = Depends(get_db), _: None = Depends(require_admin)):
    material = db.get(Material, material_id)
    if material is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Материал не найден")
    db.delete(material)
    db.commit()