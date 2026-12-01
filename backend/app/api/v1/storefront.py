import json
import uuid
from datetime import date

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.models.models import MaterialType, Program, ProgramStatus, Session as SessionModel
from app.schemas.schemas import (
    CalculatorItemOut,
    CalculatorResponse,
    CatalogMaterialOut,
    ChatRequest,
    ChatResponse,
    ChatSourceOut,
    MatchItemOut,
    MatchRequest,
    MatchResponse,
    SessionCreatedOut,
    SessionCreate,
    SessionOut,
)
from app.services.rag import (
    RAGMethodist,
    build_knowledge_from_programs,
    verify_answer_safety,
)

# Общие правила ТБ и методические факты (эталон платформы)
_GENERAL_KB = [
    {"id": "kb_tb", "topic": "техника безопасности", "title": "Общие правила техники безопасности",
     "text": "Техника безопасности: работать в перчатках, режущие инструменты держать остриём от себя, "
             "стол закреплять струбцинами, стружку убирать щёткой. Клеевой пистолет использует только взрослый."},
    {"id": "kb_group", "topic": "организация занятия", "title": "Работа с группой",
     "text": "Группа больше 10 человек — разделить на подгруппы, каждому обеспечить индивидуальный контроль."},
]


def make_rag_metodist_from_knowledge(knowledge: list[dict]) -> RAGMethodist:
    return RAGMethodist(knowledge)

router = APIRouter(prefix="/api/v1", tags=["storefront"])


# ===== Материалы =====
@router.get("/materials", response_model=list[CatalogMaterialOut])
def list_materials(program_id: str, material_type: str | None = None, db: Session = Depends(get_db)):
    program = db.get(Program, program_id)
    if program is None:
        raise HTTPException(status_code=404, detail="Программа не найдена")

    materials = program.materials
    if material_type:
        try:
            mtype = MaterialType(material_type)
        except ValueError:
            mtype = None
        if mtype:
            materials = [m for m in materials if m.material_type == mtype]

    return [CatalogMaterialOut(name=m.name, material_type=m.material_type.value, url=m.url) for m in materials]


# ===== Подбор занятия =====
@router.post("/programs/match", response_model=MatchResponse)
def match_program(payload: MatchRequest, db: Session = Depends(get_db)):
    programs = db.query(Program).filter(Program.status == ProgramStatus.published).all()
    if not programs:
        return MatchResponse(matches=[], data_gaps=["В базе пока нет опубликованных программ"])

    results = []
    for program in programs:
        score, reasons = _score_program(payload, program)
        if score is None:
            continue
        results.append(
            MatchItemOut(
                program_id=program.id,
                title=program.title,
                score=round(score, 3),
                reasons=reasons,
            )
        )

    results.sort(key=lambda r: r.score, reverse=True)
    matches = results[:3]

    data_gaps = []
    if not matches:
        data_gaps = ["Не нашлось программы под заданные параметры. Проверьте возраст, время или доступные инструменты."]

    return MatchResponse(matches=matches, data_gaps=data_gaps)


def _score_program(req: MatchRequest, program: Program):
    """Детерминированная эвристика подбора (аналог DS-модуля recommend_program)."""
    # Жёсткий фильтр по возрасту
    if program.age_min > req.age or program.age_max < req.age:
        return None, []

    age_score = _age_score(req.age, program)
    dur_score = _duration_score(req.duration_minutes, program.duration_minutes)
    tools_score = _tools_score(req.available_tools, program)

    score = 0.45 * age_score + 0.30 * dur_score + 0.25 * tools_score

    reasons = []
    if age_score >= 1.0:
        reasons.append("возраст подходит")
    if dur_score >= 1.0:
        reasons.append("подходит по времени занятия")
    if tools_score >= 1.0:
        reasons.append("все инструменты есть")

    return score, reasons


def _age_score(age: int, program: Program) -> float:
    return 1.0 if program.age_min <= age <= program.age_max else 0.0


def _duration_score(requested: int, actual: int) -> float:
    diff = abs(requested - actual)
    if diff <= 15:
        return 1.0
    return max(0.0, 1.0 - (diff - 15) / 30.0)


def _tools_score(available: list[str], program: Program) -> float:
    try:
        required = json.loads(program.required_tools) if program.required_tools else []
    except json.JSONDecodeError:
        required = []
    if not required:
        return 0.5
    if not available:
        return 0.0
    avail = {t.lower() for t in available}
    matched = sum(1 for t in required if t.lower() in avail)
    return matched / len(required)


# ===== AI-методист (локальный RAG на базе знаний платформы) =====
@router.post("/ai/chat", response_model=ChatResponse)
def ai_chat(payload: ChatRequest, db: Session = Depends(get_db)):
    programs = db.query(Program).filter(Program.status == ProgramStatus.published).all()
    knowledge = build_knowledge_from_programs(programs)
    # Дополнительные общие правила ТБ (см. seed/эталон)
    knowledge.extend(_GENERAL_KB)
    rag = make_rag_metodist_from_knowledge(knowledge)

    result = rag.answer(payload.question, context=payload.context or {})
    answer = result["answer"]

    # Проверка на нарушение техники безопасности
    violations = verify_answer_safety(answer, knowledge)
    if violations:
        return ChatResponse(
            answer="Найден риск нарушения техники безопасности: " + "; ".join(v["detail"] for v in violations)
                   + ". Обратитесь к команде проекта за утверждённой инструкцией.",
            sources=result["sources"],
            confidence=0.2,
        )

    return ChatResponse(
        answer=answer,
        sources=[ChatSourceOut(title=s["title"], relevance=s["relevance"]) for s in result["sources"]],
        confidence=result["confidence"],
    )


# ===== Расчёт материалов =====
@router.get("/calculator/materials", response_model=CalculatorResponse)
def calculator(program_id: str, participants_count: int, db: Session = Depends(get_db)):
    program = db.get(Program, program_id)
    if program is None:
        raise HTTPException(status_code=404, detail="Программа не найдена")

    if participants_count <= 0:
        raise HTTPException(status_code=422, detail="participants_count должен быть положительным")

    notes: list[str] = []
    if participants_count > 20:
        notes.append("Группа больше 20 человек — рекомендуется разделить участников на подгруппы")

    if not program.materials_calc:
        notes.append("Расчет материалов не настроен для этой программы")
        return CalculatorResponse(items=[], notes=notes)

    try:
        calc = json.loads(program.materials_calc)
    except json.JSONDecodeError:
        notes.append("Расчет материалов не настроен для этой программы")
        return CalculatorResponse(items=[], notes=notes)

    items = []
    for row in calc:
        per_person = float(row.get("per_person", 0))
        items.append(
            CalculatorItemOut(
                name=row.get("name", ""),
                quantity_per_person=per_person,
                total_quantity=round(per_person * participants_count, 1),
                unit=row.get("unit", ""),
            )
        )

    return CalculatorResponse(items=items, notes=notes)


# ===== Отчёт о занятии =====
@router.post("/sessions", response_model=SessionCreatedOut, status_code=201)
def create_session(payload: SessionCreate, db: Session = Depends(get_db)):
    if payload.participants_count <= 0:
        raise HTTPException(status_code=422, detail="participants_count должен быть положительным")

    program = db.get(Program, payload.program_id)
    if program is None:
        raise HTTPException(status_code=404, detail="Программа не найдена")

    session = SessionModel(
        id=f"ses_{uuid.uuid4().hex[:8]}",
        specialist_id=int(payload.specialist_id) if payload.specialist_id.isdigit() else None,
        program_id=payload.program_id,
        date=_parse_date(payload.date),
        venue=payload.venue,
        participants_count=payload.participants_count,
        comment=payload.comment,
    )
    db.add(session)

    quality = []
    if not payload.venue:
        quality.append("Не указана площадка занятия")
    if payload.participants_count == 0:
        quality.append("Участники не указаны")
    if not payload.comment:
        quality.append("Нет комментария к занятию")

    db.commit()
    db.refresh(session)
    return SessionCreatedOut(id=session.id, quality=quality)


@router.get("/sessions", response_model=list[SessionOut])
def list_sessions(
    specialist_id: str | None = None,
    program_id: str | None = None,
    date_from: str | None = None,
    date_to: str | None = None,
    db: Session = Depends(get_db),
):
    query = db.query(SessionModel)
    if specialist_id and specialist_id.isdigit():
        query = query.filter(SessionModel.specialist_id == int(specialist_id))
    if program_id:
        query = query.filter(SessionModel.program_id == program_id)
    if date_from:
        query = query.filter(SessionModel.date >= _parse_date(date_from))
    if date_to:
        query = query.filter(SessionModel.date <= _parse_date(date_to))

    sessions = query.order_by(SessionModel.date.desc()).all()
    return [
        SessionOut(
            id=s.id,
            program_id=s.program_id,
            date=s.date.isoformat(),
            venue=s.venue,
            participants_count=s.participants_count,
            comment=s.comment,
        )
        for s in sessions
    ]


def _parse_date(value: str):
    try:
        return date.fromisoformat(value[:10])
    except ValueError:
        return date.today()