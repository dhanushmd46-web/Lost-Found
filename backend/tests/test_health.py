from fastapi.testclient import TestClient
from sqlalchemy import inspect

import app.models  # noqa: F401
from app.database import engine
from app.main import app


def test_health_and_tables():
    with TestClient(app) as client:
        response = client.get("/api/health")
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "ok"
        assert data["database"] == "connected"

    tables = sorted(inspect(engine).get_table_names())
    assert tables == ["claims", "found_items", "lost_items", "matches", "notifications", "users"]
