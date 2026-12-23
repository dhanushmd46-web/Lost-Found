from datetime import date

import httpx

from app.core.config import Settings, get_settings
from app.core.rate_limit import rate_limiter


def test_postgres_database_url_normalization():
    s1 = Settings(
        DATABASE_URL="postgres://user:pass@db.example.com:5432/lostfound",
        SECRET_KEY="a-very-long-production-secret-key-12345",
        ENVIRONMENT="production",
    )
    assert s1.DATABASE_URL == "postgresql+psycopg://user:pass@db.example.com:5432/lostfound"

    s2 = Settings(
        DATABASE_URL="postgresql://user:pass@db.example.com:5432/lostfound",
        SECRET_KEY="a-very-long-production-secret-key-12345",
        ENVIRONMENT="production",
    )
    assert s2.DATABASE_URL == "postgresql+psycopg://user:pass@db.example.com:5432/lostfound"


def test_rate_limit_blocks_excessive_login_attempts(client):
    rate_limiter.clear()
    # Login limit is 15 requests per 60 seconds per IP
    for _ in range(15):
        resp = client.post(
            "/api/auth/login",
            json={"username_or_email": "nobody", "password": "WrongPassword123"},
        )
        assert resp.status_code == 401

    limited = client.post(
        "/api/auth/login",
        json={"username_or_email": "nobody", "password": "WrongPassword123"},
    )
    assert limited.status_code == 429
    rate_limiter.clear()


def test_cloudinary_upload_when_configured(client, monkeypatch):
    reg = client.post(
        "/api/auth/register",
        json={
            "full_name": "Cloud Tester",
            "username": "cloudtester",
            "email": "cloud@example.com",
            "password": "Password123",
        },
    )
    token = reg.json()["access_token"]

    monkeypatch.setenv("CLOUDINARY_CLOUD_NAME", "demo-cloud")
    monkeypatch.setenv("CLOUDINARY_API_KEY", "123456")
    monkeypatch.setenv("CLOUDINARY_API_SECRET", "super-secret")
    get_settings.cache_clear()

    class FakeResp:
        def raise_for_status(self):
            return None

        def json(self):
            return {"secure_url": "https://res.cloudinary.com/demo-cloud/image/upload/v1/item.png"}

    class FakeAsyncClient:
        def __init__(self, *args, **kwargs):
            pass

        async def __aenter__(self):
            return self

        async def __aexit__(self, *args):
            return False

        async def post(self, url, data=None, files=None):
            assert "api.cloudinary.com/v1_1/demo-cloud/image/upload" in url
            assert data["api_key"] == "123456"
            assert "signature" in data
            return FakeResp()

    monkeypatch.setattr(httpx, "AsyncClient", FakeAsyncClient)

    valid_png = b"\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR\x00\x00\x00\x01"
    resp = client.post(
        "/api/found-items",
        headers={"Authorization": f"Bearer {token}"},
        data={
            "item_name": "Silver Watch",
            "category": "Jewellery",
            "description": "Found silver wristwatch near campus gate.",
            "colour": "Silver",
            "location": "Campus Gate",
            "found_date": str(date.today()),
        },
        files={"image": ("watch.png", valid_png, "image/png")},
    )
    get_settings.cache_clear()

    assert resp.status_code == 201
    assert resp.json()["image_path"] == "https://res.cloudinary.com/demo-cloud/image/upload/v1/item.png"
