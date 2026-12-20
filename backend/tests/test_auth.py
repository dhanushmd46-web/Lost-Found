import os


ADMIN_KEY = os.environ["ADMIN_SETUP_KEY"]
ADMIN_EMAIL = os.environ["ADMIN_EMAIL"]


def test_scenario_1_admin_registration_success(client):
    resp = client.post(
        "/api/auth/register",
        json={
            "full_name": "David Samson",
            "username": "DavidSamson",
            "email": ADMIN_EMAIL,
            "password": "AdminPassword123",
            "admin_setup_key": ADMIN_KEY,
        },
    )
    assert resp.status_code == 201
    data = resp.json()
    assert data["user"]["role"] == "admin"
    assert data["user"]["username"] == "DavidSamson"
    assert "password_hash" not in data["user"]
    assert "admin_setup_key" not in data["user"]
    assert "access_token" in data


def test_admin_username_case_insensitive_registration(client):
    resp = client.post(
        "/api/auth/register",
        json={
            "full_name": "David Samson",
            "username": "davidsamson",
            "email": ADMIN_EMAIL,
            "password": "AdminPassword123",
            "admin_setup_key": ADMIN_KEY,
        },
    )
    assert resp.status_code == 201
    assert resp.json()["user"]["role"] == "admin"


def test_scenario_2_admin_registration_missing_setup_key_rejected(client):
    resp = client.post(
        "/api/auth/register",
        json={
            "full_name": "David Samson",
            "username": "DavidSamson",
            "email": ADMIN_EMAIL,
            "password": "AdminPassword123",
        },
    )
    assert resp.status_code == 403


def test_scenario_3_admin_registration_wrong_setup_key_rejected(client):
    resp = client.post(
        "/api/auth/register",
        json={
            "full_name": "David Samson",
            "username": "DAVIDSAMSON",
            "email": ADMIN_EMAIL,
            "password": "AdminPassword123",
            "admin_setup_key": "wrong-setup-key",
        },
    )
    assert resp.status_code == 403


def test_admin_registration_wrong_email_rejected(client):
    resp = client.post(
        "/api/auth/register",
        json={
            "full_name": "David Samson",
            "username": "DavidSamson",
            "email": "attacker@example.com",
            "password": "AdminPassword123",
            "admin_setup_key": ADMIN_KEY,
        },
    )
    assert resp.status_code == 403


def test_scenario_4_normal_user_registration(client):
    resp = client.post(
        "/api/auth/register",
        json={
            "full_name": "John Doe",
            "username": "John123",
            "email": "john@example.com",
            "password": "UserPassword123",
        },
    )
    assert resp.status_code == 201
    assert resp.json()["user"]["role"] == "user"


def test_scenario_5_normal_user_submitting_role_admin_gets_user_only(client):
    resp = client.post(
        "/api/auth/register",
        json={
            "full_name": "Malicious User",
            "username": "John123",
            "email": "john@example.com",
            "password": "UserPassword123",
            "role": "admin",
            "admin_setup_key": ADMIN_KEY,
        },
    )
    assert resp.status_code == 201
    assert resp.json()["user"]["role"] == "user"


def test_scenario_7_normal_user_cannot_change_own_role(client):
    reg = client.post(
        "/api/auth/register",
        json={
            "full_name": "John Doe",
            "username": "John123",
            "email": "john@example.com",
            "password": "UserPassword123",
        },
    )
    token = reg.json()["access_token"]
    resp = client.patch(
        "/api/auth/me",
        headers={"Authorization": f"Bearer {token}"},
        json={"role": "admin"},
    )
    assert resp.status_code == 422

    me = client.get("/api/auth/me", headers={"Authorization": f"Bearer {token}"})
    assert me.status_code == 200
    assert me.json()["role"] == "user"


def test_scenario_8_duplicate_admin_prevention(client):
    first = client.post(
        "/api/auth/register",
        json={
            "full_name": "David Samson",
            "username": "DavidSamson",
            "email": ADMIN_EMAIL,
            "password": "AdminPassword123",
            "admin_setup_key": ADMIN_KEY,
        },
    )
    assert first.status_code == 201

    second = client.post(
        "/api/auth/register",
        json={
            "full_name": "Fake David",
            "username": "davidsamson",
            "email": ADMIN_EMAIL,
            "password": "AdminPassword123",
            "admin_setup_key": ADMIN_KEY,
        },
    )
    assert second.status_code == 409


def test_duplicate_username_email_and_login_flows(client):
    client.post(
        "/api/auth/register",
        json={
            "full_name": "Alice Smith",
            "username": "Alice",
            "email": "alice@example.com",
            "password": "Password123",
        },
    )
    dup_user = client.post(
        "/api/auth/register",
        json={
            "full_name": "Alice Two",
            "username": "alice",
            "email": "alice2@example.com",
            "password": "Password123",
        },
    )
    assert dup_user.status_code == 409

    dup_email = client.post(
        "/api/auth/register",
        json={
            "full_name": "Alice Three",
            "username": "Alice3",
            "email": "ALICE@example.com",
            "password": "Password123",
        },
    )
    assert dup_email.status_code == 409

    login_by_username = client.post(
        "/api/auth/login",
        json={"username_or_email": "alice", "password": "Password123"},
    )
    assert login_by_username.status_code == 200

    login_by_email = client.post(
        "/api/auth/login",
        json={"username_or_email": "alice@example.com", "password": "Password123"},
    )
    assert login_by_email.status_code == 200

    bad_login = client.post(
        "/api/auth/login",
        json={"username_or_email": "alice", "password": "WrongPassword123"},
    )
    assert bad_login.status_code == 401
