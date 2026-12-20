import os
from datetime import date


ADMIN_KEY = os.environ["ADMIN_SETUP_KEY"]
ADMIN_EMAIL = os.environ["ADMIN_EMAIL"]


def _reg(client, username: str, email: str, setup_key: str | None = None):
    payload = {
        "full_name": f"{username} Full",
        "username": username,
        "email": email,
        "password": "Password123",
    }
    if setup_key is not None:
        payload["admin_setup_key"] = setup_key
    r = client.post("/api/auth/register", json=payload)
    assert r.status_code == 201
    return r.json()["access_token"]


def test_ai_matching_wallet_example_and_duplicate_prevention(client):
    token_a = _reg(client, "userA", "usera@example.com")
    token_b = _reg(client, "userB", "userb@example.com")

    lost_resp = client.post(
        "/api/lost-items",
        headers={"Authorization": f"Bearer {token_a}"},
        json={
            "item_name": "Leather Wallet",
            "category": "Wallets and purses",
            "description": "Black leather wallet with a small red logo, lost near the college library.",
            "colour": "Black",
            "location": "College Library",
            "lost_date": str(date.today()),
            "additional_identifying_info": "Student card inside",
        },
    )
    assert lost_resp.status_code == 201

    found_resp = client.post(
        "/api/found-items",
        headers={"Authorization": f"Bearer {token_b}"},
        json={
            "item_name": "Leather Wallet",
            "category": "Wallets and purses",
            "description": "Dark brown leather wallet with a red symbol, discovered close to the library.",
            "colour": "Dark Brown",
            "location": "Library",
            "found_date": str(date.today()),
            "additional_identifying_details": "Embroidered initials inside",
        },
    )
    assert found_resp.status_code == 201

    matches_a = client.get("/api/matches", headers={"Authorization": f"Bearer {token_a}"})
    assert matches_a.status_code == 200
    data = matches_a.json()
    assert len(data) == 1
    match = data[0]
    assert match["similarity_score"] >= 60.0
    assert match["match_category"] in ("Possible match", "Strong potential match")
    assert len(match["matching_reasons"]) >= 4

    # Re-running matching must NOT create duplicate match rows
    rerun = client.post("/api/matches/run", headers={"Authorization": f"Bearer {token_a}"})
    assert rerun.status_code == 200
    matches_after = client.get("/api/matches", headers={"Authorization": f"Bearer {token_a}"})
    assert len(matches_after.json()) == 1

    # Both users received notifications
    notif_a = client.get("/api/notifications", headers={"Authorization": f"Bearer {token_a}"})
    notif_b = client.get("/api/notifications", headers={"Authorization": f"Bearer {token_b}"})
    assert len(notif_a.json()) >= 1
    assert len(notif_b.json()) >= 1

    # Mark notification read
    first_notif_id = notif_a.json()[0]["id"]
    mark_read = client.patch(
        f"/api/notifications/{first_notif_id}/read",
        headers={"Authorization": f"Bearer {token_a}"},
    )
    assert mark_read.status_code == 200
    assert mark_read.json()["is_read"] is True


def test_interest_claims_admin_review_and_rbac(client):
    token_admin = _reg(client, "DavidSamson", ADMIN_EMAIL, setup_key=ADMIN_KEY)
    token_a = _reg(client, "claimantA", "claimanta@example.com")
    token_b = _reg(client, "finderB", "finderb@example.com")
    token_c = _reg(client, "strangerC", "strangerc@example.com")

    lost = client.post(
        "/api/lost-items",
        headers={"Authorization": f"Bearer {token_a}"},
        json={
            "item_name": "Silver Laptop",
            "category": "Electronics",
            "description": "Silver 14-inch laptop in a grey sleeve lost near engineering hall.",
            "colour": "Silver",
            "location": "Engineering Hall",
            "lost_date": str(date.today()),
        },
    ).json()

    found = client.post(
        "/api/found-items",
        headers={"Authorization": f"Bearer {token_b}"},
        json={
            "item_name": "Silver Laptop",
            "category": "Electronics",
            "description": "Found silver laptop inside grey padded sleeve at engineering hall.",
            "colour": "Silver",
            "location": "Engineering Hall",
            "found_date": str(date.today()),
        },
    ).json()

    matches = client.get("/api/matches", headers={"Authorization": f"Bearer {token_a}"}).json()
    assert len(matches) == 1
    match_id = matches[0]["id"]

    # Express interest
    interest = client.post(
        f"/api/matches/{match_id}/interest",
        headers={"Authorization": f"Bearer {token_a}"},
    )
    assert interest.status_code == 200
    assert interest.json()["lost_owner_interested"] is True

    # Submit ownership claim (must stay Pending, never auto-approved)
    claim_resp = client.post(
        "/api/claims",
        headers={"Authorization": f"Bearer {token_a}"},
        json={
            "match_id": match_id,
            "private_verification_details": "Sticker of a blue rocket on the bottom cover, serial ends in 7742.",
        },
    )
    assert claim_resp.status_code == 201
    claim = claim_resp.json()
    assert claim["status"] == "Pending"

    # Unrelated user cannot view the private claim
    stranger_view = client.get(
        f"/api/claims/{claim['id']}",
        headers={"Authorization": f"Bearer {token_c}"},
    )
    assert stranger_view.status_code == 403

    # Scenario 6: Normal users receive HTTP 403 on admin endpoints
    assert client.get("/api/admin/users", headers={"Authorization": f"Bearer {token_a}"}).status_code == 403
    assert client.get("/api/admin/reports", headers={"Authorization": f"Bearer {token_a}"}).status_code == 403
    assert client.get("/api/admin/statistics", headers={"Authorization": f"Bearer {token_a}"}).status_code == 403
    assert (
        client.patch(
            f"/api/claims/{claim['id']}/review",
            headers={"Authorization": f"Bearer {token_a}"},
            json={"status": "Approved"},
        ).status_code
        == 403
    )

    # Admin reviews and approves the claim
    review_resp = client.patch(
        f"/api/claims/{claim['id']}/review",
        headers={"Authorization": f"Bearer {token_admin}"},
        json={"status": "Approved", "review_notes": "Serial number verified."},
    )
    assert review_resp.status_code == 200
    assert review_resp.json()["status"] == "Approved"
    assert review_resp.json()["reviewer_username"] == "DavidSamson"

    # Lost and found items are now Resolved
    assert client.get(f"/api/lost-items/{lost['id']}").json()["status"] == "Resolved"
    assert client.get(f"/api/found-items/{found['id']}").json()["status"] == "Resolved"

    # Admin statistics reflect platform data
    stats = client.get("/api/admin/statistics", headers={"Authorization": f"Bearer {token_admin}"})
    assert stats.status_code == 200
    assert stats.json()["total_administrators"] == 1
    assert stats.json()["total_users"] == 3
    assert stats.json()["approved_claims"] == 1

    # Admin cannot review their own claim
    manual = client.post(
        "/api/matches/manual",
        headers={"Authorization": f"Bearer {token_admin}"},
        json={"lost_item_id": lost["id"], "found_item_id": found["id"]},
    )
    assert manual.status_code == 201

    # Admin suspends strangerC
    users = client.get("/api/admin/users", headers={"Authorization": f"Bearer {token_admin}"}).json()
    stranger = next(u for u in users if u["username"] == "strangerC")
    suspend = client.patch(
        f"/api/admin/users/{stranger['id']}/status",
        headers={"Authorization": f"Bearer {token_admin}"},
        json={"is_active": False},
    )
    assert suspend.status_code == 200
    assert suspend.json()["is_active"] is False

    # Suspended user is blocked from logging in or calling APIs
    assert (
        client.post(
            "/api/auth/login",
            json={"username_or_email": "strangerC", "password": "Password123"},
        ).status_code
        == 403
    )
    assert client.get("/api/auth/me", headers={"Authorization": f"Bearer {token_c}"}).status_code == 403


def test_admin_cannot_review_own_claim(client):
    token_admin = _reg(client, "DavidSamson", ADMIN_EMAIL, setup_key=ADMIN_KEY)
    token_b = _reg(client, "finderB", "finderb@example.com")

    lost = client.post(
        "/api/lost-items",
        headers={"Authorization": f"Bearer {token_admin}"},
        json={
            "item_name": "Keys",
            "category": "Keys",
            "description": "Keychain with brass house key and red tag.",
            "colour": "Brass",
            "location": "Cafeteria",
            "lost_date": str(date.today()),
        },
    ).json()

    found = client.post(
        "/api/found-items",
        headers={"Authorization": f"Bearer {token_b}"},
        json={
            "item_name": "Keys",
            "category": "Keys",
            "description": "Found keychain with brass key and red tag in cafeteria.",
            "colour": "Brass",
            "location": "Cafeteria",
            "found_date": str(date.today()),
        },
    ).json()

    matches = client.get("/api/matches", headers={"Authorization": f"Bearer {token_admin}"}).json()
    claim = client.post(
        "/api/claims",
        headers={"Authorization": f"Bearer {token_admin}"},
        json={
            "match_id": matches[0]["id"],
            "private_verification_details": "Tag has apartment number 4B written in marker.",
        },
    ).json()

    self_review = client.patch(
        f"/api/claims/{claim['id']}/review",
        headers={"Authorization": f"Bearer {token_admin}"},
        json={"status": "Approved"},
    )
    assert self_review.status_code == 403
