"""Загрузка демонстрационных данных: администратор, программы, специалисты, сессии.

Запуск: python -m app.db.seed
"""
import json
import uuid
from datetime import datetime, timedelta, timezone

from app.core.config import settings
from app.core.security import hash_password
from app.db.session import Base, SessionLocal, engine
from app.models.models import (
    Material,
    MaterialType,
    Program,
    ProgramStatus,
    Session,
    User,
    UserRole,
)

ADMIN = "admin"
PROGRAMS = [
    {
        "id": "sosna_rezb",
        "title": "Резьба по сосне: фигурки животных",
        "description": "Знакомство с резьбой по мягкой сосне, создание простых фигурок животных.",
        "age_min": 9,
        "age_max": 11,
        "duration_minutes": 60,
        "scenario": "1) Техника безопасности. 2) Подготовка заготовки. 3) Нанесение эскиза. 4) Резьба. 5) Демонстрация.",
        "tree_type": "сосна",
        "craft_type": "резьба",
        "required_tools": json.dumps(["нож-копировальник", "молоток", "стусло"], ensure_ascii=False),
        "safety_instructions": "Работать в перчатках. Нож остриём от себя. Стол закрепить струбцинами. Стружку убирать щёткой.",
        "status": ProgramStatus.published,
        "video_url": "https://example.com/video/sosna",
        "presentation_url": "https://example.com/pres/sosna",
        "quiz_title": "Резьба по сосне",
        "quiz_questions_count": 5,
        # Полная программа: возможность расчёта материалов
        "materials_calc": json.dumps(
            [
                {"name": "Заготовка из сосны", "per_person": 2, "unit": "шт"},
                {"name": "Стружка (расход)", "per_person": 1, "unit": "кг"},
            ],
            ensure_ascii=False,
        ),
        "materials": [
            {"name": "Видео: резьба по сосне", "material_type": MaterialType.video, "url": "https://example.com/video/sosna"},
            {"name": "Презентация", "material_type": MaterialType.presentation, "url": "https://example.com/pres/sosna"},
            {"name": "Квиз", "material_type": MaterialType.quiz, "url": "https://example.com/quiz/sosna"},
            {"name": "Сценарий", "material_type": MaterialType.text, "url": "https://example.com/text/sosna"},
            {"name": "Инструкция по ТБ", "material_type": MaterialType.instruction, "url": "https://example.com/tb/sosna"},
        ],
    },
    {
        "id": "dub_pletenie",
        "title": "Плетение из дубовых прутьев",
        "description": "Базовое плетение корзин из дубовых прутьев.",
        "age_min": 5,
        "age_max": 7,
        "duration_minutes": 45,
        "scenario": "1) Подготовка прутьев. 2) Плетение дна. 3) Борта. 4) Ручка.",
        "tree_type": "дуб",
        "craft_type": "плетение",
        "required_tools": json.dumps(["ножницы", "клеевой пистолет"], ensure_ascii=False),
        "safety_instructions": "Клеевой пистолет использует только взрослый. Прутья проверить на сучки.",
        "status": ProgramStatus.published,
        # Нет видео, презентации, квиза (мало данных) — имитация состояния "мало данных"
        "video_url": None,
        "presentation_url": None,
        "quiz_title": None,
        "quiz_questions_count": 0,
        "materials_calc": json.dumps(
            [
                {"name": "Дубовые прутья", "per_person": 6, "unit": "шт"},
                {"name": "Клей ПВА", "per_person": 0.5, "unit": "мл"},
            ],
            ensure_ascii=False,
        ),
        "materials": [
            {"name": "Перечень материалов", "material_type": MaterialType.materials_list, "url": "https://example.com/mat/dub"},
        ],
    },
    {
        "id": "bereza_rospis",
        "title": "Роспись бересты",
        "description": "Роспись листов бересты акриловыми красками.",
        "age_min": 7,
        "age_max": 12,
        "duration_minutes": 90,
        "scenario": "1) Подготовка бересты. 2) Эскиз. 3) Роспись. 4) Покрытие.",
        "tree_type": "берёза",
        "craft_type": "роспись",
        "required_tools": json.dumps([], ensure_ascii=False),
        "safety_instructions": "Пользоваться кистями аккуратно. Рабочее место застелить плёнкой.",
        "status": ProgramStatus.published,
        "video_url": "https://example.com/video/ber",
        "presentation_url": None,
        "quiz_title": None,
        "quiz_questions_count": 0,
        "materials_calc": json.dumps(
            [
                {"name": "Лист бересты", "per_person": 3, "unit": "шт"},
                {"name": "Акриловые краски", "per_person": 1, "unit": "комплект"},
            ],
            ensure_ascii=False,
        ),
        "materials": [
            {"name": "Видео: роспись бересты", "material_type": MaterialType.video, "url": "https://example.com/video/ber"},
            {"name": "Перечень материалов", "material_type": MaterialType.materials_list, "url": "https://example.com/mat/ber"},
        ],
    },
    {
        "id": "el_mozaika",
        "title": "Мозаика из еловой коры",
        "description": "Мозаика из коры ели, шаблоны и клей ПВА.",
        "age_min": 8,
        "age_max": 10,
        "duration_minutes": 50,
        "scenario": "1) Подготовка коры. 2) Наклейка на шаблон. 3) Оформление.",
        "tree_type": "ель",
        "craft_type": "мозаика",
        "required_tools": json.dumps(["клей ПВА", "шаблоны"], ensure_ascii=False),
        "safety_instructions": "Клей использовать аккуратно, проветривать помещение.",
        "status": ProgramStatus.published,
        "video_url": None,
        "presentation_url": None,
        "quiz_title": None,
        "quiz_questions_count": 0,
        "materials_calc": json.dumps(
            [{"name": "Кора еловая", "per_person": 4, "unit": "шт"}],
            ensure_ascii=False,
        ),
        "materials": [
            {"name": "Инструкция по ТБ", "material_type": MaterialType.instruction, "url": "https://example.com/tb/el"},
        ],
    },
    {
        "id": "lipa_vypilovka",
        "title": "Выпиловка по липе",
        "description": "Выпиливание фигур из липы лобзиком.",
        "age_min": 10,
        "age_max": 12,
        "duration_minutes": 75,
        "scenario": "1) Перенос шаблона. 2) Выпиливание. 3) Шлифовка.",
        "tree_type": "липа",
        "craft_type": "выпиловка",
        "required_tools": json.dumps(["лобзик", "наждачная бумага"], ensure_ascii=False),
        "safety_instructions": "Работать лобзиком только под контролем взрослого. Стол закрепить.",
        "status": ProgramStatus.draft,
        "video_url": None,
        "presentation_url": None,
        "quiz_title": None,
        "quiz_questions_count": 0,
        "materials_calc": None,  # нет данных о расходе
        "materials": [],
    },
]

SPECIALISTS = [
    {"full_name": "Анна Иванова", "email": "anna@example.com", "role": UserRole.librarian, "org_name": "Библиотека №1"},
    {"full_name": "Пётр Смирнов", "email": "peter@example.com", "role": UserRole.teacher, "org_name": "Дом культуры"},
    {"full_name": "Мария Кузнецова", "email": "maria@example.com", "role": UserRole.social_worker, "org_name": "Центр соцпомощи"},
]

# Сессии: sosna_rezb — 2 занятия (24 участника), dub_pletenie — 1 занятие (7 участников)
SESSIONS = [
    {"program_id": "sosna_rezb", "participants_count": 12, "offset_days": 1},
    {"program_id": "sosna_rezb", "participants_count": 12, "offset_days": 3},
    {"program_id": "dub_pletenie", "participants_count": 7, "offset_days": 2},
]


def run():
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()

    admin = User(
        full_name=settings.bootstrap_admin_full_name,
        email=settings.bootstrap_admin_email,
        hashed_password=hash_password(settings.bootstrap_admin_password),
        role=UserRole.teacher,
        org_name=settings.bootstrap_admin_org_name,
        is_admin=True,
    )
    db.add(admin)

    specialists = []
    for sp in SPECIALISTS:
        user = User(
            full_name=sp["full_name"],
            email=sp["email"],
            hashed_password=hash_password("specialist1234"),
            role=sp["role"],
            org_name=sp["org_name"],
            is_admin=False,
        )
        db.add(user)
        specialists.append(user)
    db.flush()

    for pr in PROGRAMS:
        program = Program(**pr)
        db.add(program)
        db.flush()
        for mat in pr["materials"]:
            db.add(Material(program_id=program.id, name=mat["name"], material_type=mat["material_type"], url=mat["url"]))

    today = datetime.now(timezone.utc).date()
    session_rows = 0
    for row in SESSIONS:
        db.add(
            Session(
                id=f"ses_{uuid.uuid4().hex[:8]}",
                specialist_id=specialists[session_rows % len(specialists)].id,
                program_id=row["program_id"],
                date=datetime.combine(today - timedelta(days=row["offset_days"]), datetime.min.time()),
                venue="Библиотека №1",
                participants_count=row["participants_count"],
                comment="Занятие проведено",
            )
        )
        session_rows += 1

    db.commit()
    db.close()
    print("Seed завершён: администратор, программы, специалисты и сессии созданы.")


if __name__ == "__main__":
    run()