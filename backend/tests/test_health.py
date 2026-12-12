"""Phase 1 health-check and error envelope tests."""

from fastapi.testclient import TestClient

from app.main import create_app


def test_health_endpoint_returns_expected_contract() -> None:
    app = create_app()
    with TestClient(app) as client:
        response = client.get("/api/health")
        assert response.status_code == 200
        data = response.json()
        assert data["status"] in {"ok", "degraded"}
        assert "NEXAURA" in data["service"]
        assert "mongodb" in data
        assert "llm_mode" in data
        assert "timestamp" in data
