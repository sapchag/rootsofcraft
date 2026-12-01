import pytest


def seed_program(client, db):
    """Создаёт и публикует программу с витринными полями для витрины."""
    from app.core.security import hash_password
    from app.models.models import Program, ProgramStatus, User, UserRole
    from tests.conftest import admin_token

    prog = Program(
        id="sosna_rezb",
        title="Резьба по сосне",
        description="Описание",
        age_min=9,
        age_max=11,
        duration_minutes=60,
        scenario="Сценарий занятия",
        tree_type="сосна",
        craft_type="резьба",
        required_tools='["нож-копировальник", "молоток", "стусло"]',
        safety_instructions="Работать в перчатках",
        status=ProgramStatus.published,
        video_url="https://example.com/video",
        presentation_url=None,
        quiz_title="Квиз",
        quiz_questions_count=5,
        materials_calc='[{"name": "Заготовка из сосны", "per_person": 2, "unit": "шт"}]',
    )
    db.add(prog)
    db.commit()
    return prog


class TestCatalog:
    def test_list_programs_filters(self, client, db):
        seed_program(client, db)
        r = client.get("/api/v1/programs")
        assert r.status_code == 200
        assert any(p["id"] == "sosna_rezb" for p in r.json())

        # фильтр по неверному возрасту — пусто
        r = client.get("/api/v1/programs", params={"age": 3})
        assert r.status_code == 200
        assert r.json() == []

    def test_get_program_detail(self, client, db):
        seed_program(client, db)
        r = client.get("/api/v1/programs/sosna_rezb")
        assert r.status_code == 200
        body = r.json()
        assert body["video_url"] == "https://example.com/video"
        assert body["presentation_url"] is None
        assert body["quiz"]["questions_count"] == 5
        assert body["safety_instructions"] == "Работать в перчатках"
        assert "нож-копировальник" in body["required_tools"]

    def test_get_program_not_found(self, client, db):
        r = client.get("/api/v1/programs/non_existent")
        assert r.status_code == 404


class TestMaterials:
    def test_list_materials(self, client, db):
        seed_program(client, db)
        r = client.get("/api/v1/materials", params={"program_id": "sosna_rezb"})
        assert r.status_code == 200

    def test_materials_404(self, client, db):
        r = client.get("/api/v1/materials", params={"program_id": "no_such"})
        assert r.status_code == 404


class TestMatch:
    def test_match_finds_program(self, client, db):
        seed_program(client, db)
        r = client.post(
            "/api/v1/programs/match",
            json={"age": 10, "participants_count": 12, "duration_minutes": 60,
                  "available_tools": ["нож-копировальник", "молоток", "стусло"]},
        )
        assert r.status_code == 200
        body = r.json()
        assert any(m["program_id"] == "sosna_rezb" for m in body["matches"])

    def test_match_no_result(self, client, db):
        seed_program(client, db)
        r = client.post(
            "/api/v1/programs/match",
            json={"age": 3, "participants_count": 5, "duration_minutes": 30, "available_tools": []},
        )
        assert r.status_code == 200
        body = r.json()
        assert body["matches"] == []
        assert body["data_gaps"] != []


class TestAiChat:
    def test_chat_knowledge_base(self, client, db):
        seed_program(client, db)
        r = client.post("/api/v1/ai/chat", json={"question": "Какая техника безопасности при работе с ножом?", "context": {}})
        assert r.status_code == 200
        body = r.json()
        assert body["confidence"] >= 0.9
        assert body["sources"]

    def test_chat_out_of_scope(self, client, db):
        r = client.post("/api/v1/ai/chat", json={"question": "Как приготовить борщ?", "context": {}})
        assert r.status_code == 200
        assert r.json()["confidence"] < 0.5


class TestCalculator:
    def test_calculator_items(self, client, db):
        seed_program(client, db)
        r = client.get("/api/v1/calculator/materials", params={"program_id": "sosna_rezb", "participants_count": 10})
        assert r.status_code == 200
        body = r.json()
        assert body["items"] and body["items"][0]["name"] == "Заготовка из сосны"
        assert body["items"][0]["total_quantity"] == 20

    def test_calculator_zero_invalid(self, client, db):
        seed_program(client, db)
        r = client.get("/api/v1/calculator/materials", params={"program_id": "sosna_rezb", "participants_count": 0})
        assert r.status_code == 422


class TestSessions:
    def test_create_session(self, client, db):
        seed_program(client, db)
        r = client.post(
            "/api/v1/sessions",
            json={"specialist_id": "1", "program_id": "sosna_rezb", "date": "2026-12-01",
                  "venue": "Библиотека", "participants_count": 12, "comment": "Прошло хорошо"},
        )
        assert r.status_code == 201
        body = r.json()
        assert body["id"]
        assert body["quality"] == []

    def test_create_session_missing_venue(self, client, db):
        seed_program(client, db)
        r = client.post(
            "/api/v1/sessions",
            json={"specialist_id": "1", "program_id": "sosna_rezb", "date": "2026-12-01",
                  "venue": "", "participants_count": 5, "comment": ""},
        )
        assert r.status_code == 201
        assert any("площадка" in q for q in r.json()["quality"])

    def test_create_session_zero_invalid(self, client, db):
        seed_program(client, db)
        r = client.post(
            "/api/v1/sessions",
            json={"specialist_id": "1", "program_id": "sosna_rezb", "date": "2026-12-01",
                  "venue": "Библ", "participants_count": 0, "comment": ""},
        )
        assert r.status_code == 422

    def test_list_sessions(self, client, db):
        seed_program(client, db)
        client.post("/api/v1/sessions",
                    json={"specialist_id": "1", "program_id": "sosna_rezb", "date": "2026-12-01",
                          "venue": "Библ", "participants_count": 12, "comment": ""})
        r = client.get("/api/v1/sessions")
        assert r.status_code == 200
        assert len(r.json()) >= 1