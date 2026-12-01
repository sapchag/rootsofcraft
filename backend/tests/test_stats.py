import uuid
from datetime import datetime

from app.models.models import Program, Session
from app.services.admin_service import compute_overview
from tests.conftest import admin_token, auth, db, db_client  # noqa: F401


def seed_sessions(db):
    spec = db.query(__import__("app.models.models", fromlist=["User"]).User).filter(
        __import__("app.models.models", fromlist=["User"]).User.email == "spec@test.ru"
    ).first()
    programs = [
        Program(
            id="p1", title="Программа 1", age_min=5, age_max=10, duration_minutes=30,
            scenario="s", safety_instructions="tb", status="опубликована",
            description="d", required_tools="[]",
        ),
        Program(
            id="p2", title="Программа 2", age_min=5, age_max=10, duration_minutes=30,
            scenario="s", safety_instructions="tb", status="опубликована",
            description="d", required_tools="[]",
        ),
    ]
    db.add_all(programs)
    db.flush()
    rows = [
        Session(id=f"ses_{uuid.uuid4().hex[:8]}", specialist_id=spec.id, program_id="p1",
                date=datetime.now(), venue="V", participants_count=12),
        Session(id=f"ses_{uuid.uuid4().hex[:8]}", specialist_id=spec.id, program_id="p1",
                date=datetime.now(), venue="V", participants_count=12),
        Session(id=f"ses_{uuid.uuid4().hex[:8]}", specialist_id=spec.id, program_id="p2",
                date=datetime.now(), venue="V", participants_count=7),
    ]
    db.add_all(rows)
    db.commit()


def test_stats_overview_admin_only(client, spec_token):
    r = client.get("/api/v1/stats/overview", headers=auth(spec_token))
    assert r.status_code == 403


def test_stats_overview_values(client, db, admin_token):
    seed_sessions(db)
    r = client.get("/api/v1/stats/overview", headers=auth(admin_token))
    assert r.status_code == 200, r.text
    body = r.json()
    assert body["programs_total"] == 2
    assert body["programs_published"] == 2
    assert body["specialists_total"] == 1
    assert body["sessions_total"] == 3
    assert body["participants_total"] == 31
    assert body["top_programs"][0] == {"program_id": "p1", "sessions": 2, "participants": 24}


def test_compute_overview_deterministic(db):
    seed_sessions(db)
    stats = compute_overview(db)
    assert stats["participants_total"] == 31
    assert stats["top_programs"][0] == {"program_id": "p1", "sessions": 2, "participants": 24}
    assert compute_overview(db) == stats