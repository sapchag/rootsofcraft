from tests.conftest import admin_token, auth, client, spec_token, valid_program  # noqa: F401


def test_specialist_cannot_create_program(client, admin_token, spec_token):
    r = client.post("/api/v1/programs", json=valid_program(), headers=auth(spec_token))
    assert r.status_code == 403


def test_admin_can_create_program(client, admin_token):
    r = client.post("/api/v1/programs", json=valid_program(), headers=auth(admin_token))
    assert r.status_code == 201, r.text
    body = r.json()
    assert body["status"] == "черновик"
    assert body["safety_instructions"] == "Работать в перчатках"
    return body


def test_program_lifecycle_publish(client, admin_token):
    body = test_admin_can_create_program(client, admin_token)
    pid = body["id"]
    r = client.put(f"/api/v1/programs/{pid}/publish", headers=auth(admin_token))
    assert r.status_code == 200, r.text
    assert r.json()["status"] == "опубликована"

    r = client.put(f"/api/v1/programs/{pid}/publish", headers=auth(admin_token))
    assert r.status_code == 409


def test_publish_missing_fields_400(client, admin_token):
    prog = valid_program()
    prog["scenario"] = ""
    prog["description"] = ""
    r = client.post("/api/v1/programs", json=prog, headers=auth(admin_token))
    assert r.status_code == 201
    pid = r.json()["id"]

    r = client.put(f"/api/v1/programs/{pid}/publish", headers=auth(admin_token))
    assert r.status_code == 400
    assert set(r.json()["detail"]["missing_fields"]) == {"scenario", "description"}


def test_duplicate_email_409(client):
    r = client.post(
        "/api/v1/auth/register",
        json={
            "full_name": "Дубль",
            "email": "spec@test.ru",
            "password": "SpecTest123!",
            "role": "библиотекарь",
            "org_name": "Библиотека",
        },
    )
    assert r.status_code == 409


def test_material_to_draft_409_and_admin_only(client, admin_token, spec_token):
    pid = test_admin_can_create_program(client, admin_token)["id"]

    r = client.post(
        f"/api/v1/materials?program_id={pid}",
        json={"name": "Видео", "material_type": "видео", "url": "https://example.com/v"},
        headers=auth(spec_token),
    )
    assert r.status_code == 403

    r = client.post(
        f"/api/v1/materials?program_id={pid}",
        json={"name": "Видео", "material_type": "видео", "url": "https://example.com/v"},
        headers=auth(admin_token),
    )
    assert r.status_code == 409


def test_material_bad_url_422(client, admin_token):
    pid = test_admin_can_create_program(client, admin_token)["id"]
    client.put(f"/api/v1/programs/{pid}/publish", headers=auth(admin_token))

    r = client.post(
        f"/api/v1/materials?program_id={pid}",
        json={"name": "Видео", "material_type": "видео", "url": "http://insecure.example.com"},
        headers=auth(admin_token),
    )
    assert r.status_code == 422


def test_material_attach_success(client, admin_token):
    pid = test_admin_can_create_program(client, admin_token)["id"]
    client.put(f"/api/v1/programs/{pid}/publish", headers=auth(admin_token))

    r = client.post(
        f"/api/v1/materials?program_id={pid}",
        json={"name": "Видео", "material_type": "видео", "url": "https://example.com/v"},
        headers=auth(admin_token),
    )
    assert r.status_code == 201, r.text


def test_register_login_flow(client):
    r = client.post(
        "/api/v1/auth/register",
        json={
            "full_name": "Новый",
            "email": "new@test.ru",
            "password": "NewUser123!",
            "role": "педагог",
            "org_name": "Школа",
        },
    )
    assert r.status_code == 201
    assert "password" not in r.json()["profile"]

    r = client.post("/api/v1/auth/login", json={"email": "new@test.ru", "password": "wrong"})
    assert r.status_code == 401

    r = client.post("/api/v1/auth/login", json={"email": "new@test.ru", "password": "NewUser123!"})
    assert r.status_code == 200
    assert r.json()["token_type"] == "Bearer"
    assert r.json()["expires_in"] > 0