from datetime import date


def _register_user(client, username: str, email: str):
    resp = client.post(
        "/api/auth/register",
        json={
            "full_name": f"{username} Full",
            "username": username,
            "email": email,
            "password": "Password123",
        },
    )
    assert resp.status_code == 201
    return resp.json()["access_token"]


def test_lost_item_crud_and_authorization(client):
    token_a = _register_user(client, "userA", "usera@example.com")
    token_b = _register_user(client, "userB", "userb@example.com")

    # Create lost item with private identifying info
    create_resp = client.post(
        "/api/lost-items",
        headers={"Authorization": f"Bearer {token_a}"},
        json={
            "item_name": "Black Leather Wallet",
            "category": "Wallets and purses",
            "description": "Black leather wallet with a small red logo, lost near the college library.",
            "colour": "Black",
            "location": "College Library",
            "lost_date": str(date.today()),
            "additional_identifying_info": "Contains student ID #99881 and two coffee punch cards",
        },
    )
    assert create_resp.status_code == 201
    item_id = create_resp.json()["id"]
    assert create_resp.json()["additional_identifying_info"] is not None

    # Public list hides sensitive identifying info
    list_resp = client.get("/api/lost-items")
    assert list_resp.status_code == 200
    assert list_resp.json()["total"] == 1
    assert "additional_identifying_info" not in list_resp.json()["items"][0]

    # Another user fetching detail does NOT see private identifying info
    other_detail = client.get(
        f"/api/lost-items/{item_id}",
        headers={"Authorization": f"Bearer {token_b}"},
    )
    assert other_detail.status_code == 200
    assert "additional_identifying_info" not in other_detail.json()

    # Another user cannot edit or delete
    edit_forbidden = client.put(
        f"/api/lost-items/{item_id}",
        headers={"Authorization": f"Bearer {token_b}"},
        json={"colour": "Blue"},
    )
    assert edit_forbidden.status_code == 403

    delete_forbidden = client.delete(
        f"/api/lost-items/{item_id}",
        headers={"Authorization": f"Bearer {token_b}"},
    )
    assert delete_forbidden.status_code == 403

    # Owner can edit
    edit_ok = client.put(
        f"/api/lost-items/{item_id}",
        headers={"Authorization": f"Bearer {token_a}"},
        json={"colour": "Charcoal Black"},
    )
    assert edit_ok.status_code == 200
    assert edit_ok.json()["colour"] == "Charcoal Black"

    # Owner can delete
    del_ok = client.delete(
        f"/api/lost-items/{item_id}",
        headers={"Authorization": f"Bearer {token_a}"},
    )
    assert del_ok.status_code == 200


def test_found_item_upload_filtering_and_privacy(client):
    token_a = _register_user(client, "finderA", "findera@example.com")
    token_b = _register_user(client, "viewerB", "viewerb@example.com")

    # Minimal valid PNG header + bytes
    valid_png = b"\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR\x00\x00\x00\x01"
    resp = client.post(
        "/api/found-items",
        headers={"Authorization": f"Bearer {token_a}"},
        data={
            "item_name": "Dark Brown Wallet",
            "category": "Wallets and purses",
            "description": "Dark brown leather wallet with a red symbol, discovered close to the library.",
            "colour": "Dark Brown",
            "location": "Main Library Entrance",
            "found_date": str(date.today()),
            "additional_identifying_details": "Has initials D.S. embossed inside",
        },
        files={"image": ("wallet.png", valid_png, "image/png")},
    )
    assert resp.status_code == 201
    created = resp.json()
    assert created["image_path"].startswith("/uploads/")
    assert created["additional_identifying_details"] == "Has initials D.S. embossed inside"

    # Invalid file upload rejected
    bad_upload = client.post(
        "/api/found-items",
        headers={"Authorization": f"Bearer {token_a}"},
        data={
            "item_name": "Fake Upload",
            "category": "Other",
            "description": "Trying to upload an executable script as png.",
            "colour": "Grey",
            "location": "Cafeteria",
            "found_date": str(date.today()),
        },
        files={"image": ("malware.exe", b"MZ\x90\x00\x03\x00\x00\x00\x04\x00\x00\x00", "application/octet-stream")},
    )
    assert bad_upload.status_code == 400

    # Search and filter
    search_resp = client.get("/api/found-items?search=library&category=Wallets%20and%20purses")
    assert search_resp.status_code == 200
    assert search_resp.json()["total"] == 1
    assert "additional_identifying_details" not in search_resp.json()["items"][0]

    # Viewer cannot see sensitive identifying details
    detail_b = client.get(
        f"/api/found-items/{created['id']}",
        headers={"Authorization": f"Bearer {token_b}"},
    )
    assert detail_b.status_code == 200
    assert "additional_identifying_details" not in detail_b.json()


def test_found_item_live_location_sharing_and_privacy(client):
    token_finder = _register_user(client, "finderLoc", "finderloc@example.com")
    token_owner = _register_user(client, "lostLoc", "lostloc@example.com")

    # Create a matching lost item first
    lost_resp = client.post(
        "/api/lost-items",
        headers={"Authorization": f"Bearer {token_owner}"},
        json={
            "item_name": "Blue Backpack",
            "category": "Bags",
            "description": "Navy blue backpack with laptop sleeve lost near central station.",
            "colour": "Blue",
            "location": "Central Station",
            "lost_date": str(date.today()),
        },
    )
    assert lost_resp.status_code == 201

    # Create found item initially without live location
    found_resp = client.post(
        "/api/found-items",
        headers={"Authorization": f"Bearer {token_finder}"},
        data={
            "item_name": "Blue Backpack",
            "category": "Bags",
            "description": "Found navy blue backpack with padded laptop compartment near central station.",
            "colour": "Blue",
            "location": "Central Station",
            "found_date": str(date.today()),
            "live_location_enabled": "false",
        },
    )
    assert found_resp.status_code == 201
    found_id = found_resp.json()["id"]
    assert found_resp.json()["live_location_enabled"] is False

    # Other user cannot update live location
    forbidden = client.patch(
        f"/api/found-items/{found_id}/live-location",
        headers={"Authorization": f"Bearer {token_owner}"},
        json={"live_location_enabled": True, "latitude": 12.9716, "longitude": 77.5946},
    )
    assert forbidden.status_code == 403

    # Invalid coordinates rejected
    bad_coords = client.patch(
        f"/api/found-items/{found_id}/live-location",
        headers={"Authorization": f"Bearer {token_finder}"},
        json={"live_location_enabled": True, "latitude": 999.0, "longitude": 77.5946},
    )
    assert bad_coords.status_code == 422

    # Finder enables live location sharing while travelling
    enable_resp = client.patch(
        f"/api/found-items/{found_id}/live-location",
        headers={"Authorization": f"Bearer {token_finder}"},
        json={
            "live_location_enabled": True,
            "latitude": 12.9716,
            "longitude": 77.5946,
            "live_location_label": "Near Metro Gate 2",
        },
    )
    assert enable_resp.status_code == 200
    assert enable_resp.json()["live_location_enabled"] is True
    assert enable_resp.json()["latitude"] == 12.9716
    assert enable_resp.json()["live_location_label"] == "Near Metro Gate 2"
    assert enable_resp.json()["live_location_updated_at"] is not None

    # Public browsing & matches now expose shared live location
    public_item = client.get(f"/api/found-items/{found_id}").json()
    assert public_item["live_location_enabled"] is True
    assert public_item["latitude"] == 12.9716

    matches = client.get("/api/matches", headers={"Authorization": f"Bearer {token_owner}"}).json()
    assert len(matches) == 1
    assert matches[0]["found_item"]["live_location_enabled"] is True
    assert matches[0]["found_item"]["longitude"] == 77.5946

    # Matched lost-item owner received notification about live location sharing
    notifs = client.get("/api/notifications", headers={"Authorization": f"Bearer {token_owner}"}).json()
    assert any("Live Location Shared" in n["title"] for n in notifs)

    # Disabling live location hides coordinates from public responses
    disable_resp = client.patch(
        f"/api/found-items/{found_id}/live-location",
        headers={"Authorization": f"Bearer {token_finder}"},
        json={"live_location_enabled": False, "latitude": 12.9716, "longitude": 77.5946},
    )
    assert disable_resp.status_code == 200
    public_after = client.get(f"/api/found-items/{found_id}").json()
    assert public_after["live_location_enabled"] is False
    assert public_after["latitude"] is None
    assert public_after["longitude"] is None


def test_place_search_lost_item_coords_and_directions(client, monkeypatch):
    import httpx

    class FakeResponse:
        def __init__(self, payload):
            self._payload = payload

        def raise_for_status(self):
            return None

        def json(self):
            return self._payload

    class FakeAsyncClient:
        def __init__(self, *args, **kwargs):
            pass

        async def __aenter__(self):
            return self

        async def __aexit__(self, *args):
            return False

        async def get(self, url, params=None):
            if "nominatim.openstreetmap.org/search" in url:
                return FakeResponse(
                    [
                        {
                            "display_name": "Kengeri, Bengaluru, Karnataka, India",
                            "lat": "12.9081",
                            "lon": "77.4828",
                            "type": "village",
                            "address": {"village": "Kengeri", "city": "Bengaluru", "state": "Karnataka"},
                        }
                    ]
                )
            if "router.project-osrm.org" in url:
                return FakeResponse(
                    {
                        "code": "Ok",
                        "routes": [
                            {
                                "distance": 15400.0,
                                "duration": 1380.0,
                                "geometry": {
                                    "coordinates": [[77.4828, 12.9081], [77.5946, 12.9716]]
                                },
                                "legs": [
                                    {
                                        "steps": [
                                            {
                                                "name": "Mysore Road",
                                                "distance": 15400.0,
                                                "duration": 1380.0,
                                                "maneuver": {"type": "depart", "modifier": "straight"},
                                            },
                                            {
                                                "name": "",
                                                "distance": 0.0,
                                                "duration": 0.0,
                                                "maneuver": {"type": "arrive"},
                                            },
                                        ]
                                    }
                                ],
                            }
                        ],
                    }
                )
            raise httpx.HTTPError("Unexpected URL")

    monkeypatch.setattr(httpx, "AsyncClient", FakeAsyncClient)

    # 1. Search village name
    search_res = client.get("/api/locations/search?q=Kengeri")
    assert search_res.status_code == 200
    places = search_res.json()
    assert len(places) == 1
    assert "Kengeri" in places[0]["short_name"]
    assert places[0]["latitude"] == 12.9081

    # 2. Save lost item with picked village coordinates
    token_owner = _register_user(client, "villagerA", "villagera@example.com")
    lost_res = client.post(
        "/api/lost-items",
        headers={"Authorization": f"Bearer {token_owner}"},
        json={
            "item_name": "Leather Purse",
            "category": "Wallets and purses",
            "description": "Brown purse lost near village bus stop.",
            "colour": "Brown",
            "location": places[0]["short_name"],
            "lost_date": str(date.today()),
            "latitude": places[0]["latitude"],
            "longitude": places[0]["longitude"],
        },
    )
    assert lost_res.status_code == 201
    assert lost_res.json()["latitude"] == 12.9081

    # 3. Get live directions from lost place to found live location
    dir_res = client.get(
        "/api/locations/directions",
        params={
            "from_lat": 12.9081,
            "from_lon": 77.4828,
            "to_lat": 12.9716,
            "to_lon": 77.5946,
            "mode": "driving",
        },
    )
    assert dir_res.status_code == 200
    route = dir_res.json()
    assert route["provider"] == "osrm"
    assert route["distance_km"] == 15.4
    assert len(route["coordinates"]) == 2
    assert len(route["steps"]) == 2


