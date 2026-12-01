from app.models.models import Program, ProgramStatus
from tests.conftest import admin_token, auth, client, db, spec_token  # noqa: F401


def seed_program(client, db, published=True):
    program = Program(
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
        status=ProgramStatus.published if published else ProgramStatus.draft,
    )
    db.add(program)
    db.commit()


class TestAdminPrograms:
    def test_admin_can_list_programs_including_drafts(self, client, db, admin_token):
        seed_program(client, db, published=True)
        # добавляем черновик с другим id
        draft = Program(
            id="draft_prog", title="Черновик", age_min=5, age_max=8, duration_minutes=30,
            scenario="", safety_instructions="", status=ProgramStatus.draft,
        )
        db.add(draft)
        db.commit()

        r = client.get("/api/v1/programs/admin", headers=auth(admin_token))
        assert r.status_code == 200
        ids = {p["id"] for p in r.json()}
        assert "sosna_rezb" in ids
        assert "draft_prog" in ids

    def test_specialist_cannot_list_admin_programs(self, client, db, spec_token):
        r = client.get("/api/v1/programs/admin", headers=auth(spec_token))
        assert r.status_code == 403
        # без токена
        r = client.get("/api/v1/programs/admin")
        assert r.status_code == 401


class TestAdminSessions:
    def test_admin_can_list_sessions(self, client, db, admin_token):
        seed_program(client, db)
        # создаём отчёт
        from datetime import date

        from app.models.models import Session, User

        spec = db.query(User).filter(User.email == "spec@test.ru").first()
        db.add(Session(id="ses1", specialist_id=spec.id, program_id="sosna_rezb", date=date(2026, 12, 1), venue="Библ", participants_count=12, comment="ok"))
        db.commit()

        r = client.get("/api/v1/admin/sessions", headers=auth(admin_token))
        assert r.status_code == 200
        body = r.json()
        assert len(body) >= 1
        assert body[0]["program_title"] == "Резьба по сосне"
        assert body[0]["specialist_name"] == "Специалист"

    def test_specialist_cannot_access_admin_sessions(self, client, db, spec_token):
        r = client.get("/api/v1/admin/sessions", headers=auth(spec_token))
        assert r.status_code == 403


class TestAdminMaterials:
    def test_admin_can_delete_material(self, client, db, admin_token):
        seed_program(client, db, published=True)
        client.put("/api/v1/programs/sosna_rezb/publish", headers=auth(admin_token))
        r = client.post(
            "/api/v1/materials?program_id=sosna_rezb",
            json={"name": "Видео", "material_type": "видео", "url": "https://example.com/v"},
            headers=auth(admin_token),
        )
        assert r.status_code == 201
        mid = r.json()["id"]

        r = client.delete(f"/api/v1/materials/{mid}", headers=auth(admin_token))
        assert r.status_code == 204

        r = client.delete(f"/api/v1/materials/{mid}", headers=auth(admin_token))
        assert r.status_code == 404