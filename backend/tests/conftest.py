import os
import sys

os.environ["APP_ENV"] = "test"
os.environ["DATABASE_URL"] = "sqlite:///./test_korni.db"
os.environ["JWT_SECRET_KEY"] = "test-secret"
os.environ["BOOTSTRAP_ADMIN_EMAIL"] = "admin@test.ru"
os.environ["BOOTSTRAP_ADMIN_PASSWORD"] = "AdminTest123!"

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.core.security import hash_password
from app.db.session import Base, engine, get_db
from app.main import app
from app.models.models import User, UserRole


@pytest.fixture()
def db_client():
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)
    db = Session(bind=engine)

    admin = User(
        full_name="Админ",
        email="admin@test.ru",
        hashed_password=hash_password("AdminTest123!"),
        role=UserRole.teacher,
        org_name="АНО",
        is_admin=True,
    )
    spec = User(
        full_name="Специалист",
        email="spec@test.ru",
        hashed_password=hash_password("SpecTest123!"),
        role=UserRole.librarian,
        org_name="Библиотека",
        is_admin=False,
    )
    db.add_all([admin, spec])
    db.commit()

    def override_get_db():
        yield db

    app.dependency_overrides[get_db] = override_get_db
    with TestClient(app) as c:
        yield c, db
    app.dependency_overrides.clear()
    db.close()
    engine.dispose()


@pytest.fixture()
def client(db_client):
    return db_client[0]


@pytest.fixture()
def db(db_client):
    return db_client[1]


@pytest.fixture()
def admin_token(db_client):
    client, _ = db_client
    return get_token(client, "admin@test.ru", "AdminTest123!")


@pytest.fixture()
def spec_token(db_client):
    client, _ = db_client
    return get_token(client, "spec@test.ru", "SpecTest123!")


def get_token(client, email, password):
    r = client.post("/api/v1/auth/login", json={"email": email, "password": password})
    assert r.status_code == 200, r.text
    return r.json()["access_token"]


def auth(token):
    return {"Authorization": f"Bearer {token}"}


def valid_program():
    return {
        "title": "Резьба по сосне",
        "description": "Описание",
        "age_min": 9,
        "age_max": 11,
        "duration_minutes": 60,
        "scenario": "Сценарий занятия",
        "tree_type": "сосна",
        "craft_type": "резьба",
        "required_tools": ["нож"],
        "safety_instructions": "Работать в перчатках",
    }