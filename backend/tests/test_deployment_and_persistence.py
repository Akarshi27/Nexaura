"""Tests for production configuration, CORS, DB failure handling, URI redaction, and GridFS/Chroma persistence."""

import shutil
import tempfile
import uuid
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app.core.config import Settings, get_settings
from app.core.database import check_mongo_health, get_db, reset_mongo_client
from app.core.logging import redact_text
from app.main import create_app
from app.rag.store import reconcile_chroma_from_storage, retrieve_relevant_chunks, set_chroma_path_override


def test_production_settings_validation_rejects_unsafe_defaults() -> None:
    with pytest.raises(RuntimeError, match="JWT_SECRET_KEY"):
        Settings(
            app_env="production",
            jwt_secret_key="CHANGE_ME_GENERATE_STRONG_RANDOM_SECRET",
            mongodb_uri="mongodb+srv://user:pass@cluster0.example.mongodb.net/?retryWrites=true&w=majority",
        ).validate_production_settings()

    with pytest.raises(RuntimeError, match="MONGODB_URI"):
        Settings(
            app_env="production",
            jwt_secret_key="a-very-strong-production-secret-key-2026",
            mongodb_uri="mongodb://localhost:27017",
        ).validate_production_settings()

    valid = Settings(
        app_env="production",
        jwt_secret_key="a-very-strong-production-secret-key-2026",
        mongodb_uri="mongodb+srv://user:pass@cluster0.example.mongodb.net/?retryWrites=true&w=majority",
        cors_origins="https://nexaura-app.vercel.app/",
        allow_demo_login_hints=False,
        seed_demo_users=False,
    )
    valid.validate_production_settings()
    assert valid.is_production is True
    assert valid.demo_hints_enabled is False
    assert valid.should_seed_demo_users is False
    assert valid.cors_origin_list == ["https://nexaura-app.vercel.app"]

    demo_no_pin = Settings(
        app_env="production",
        jwt_secret_key="a-very-strong-production-secret-key-2026",
        mongodb_uri="mongodb+srv://user:pass@cluster0.example.mongodb.net/?retryWrites=true&w=majority",
        allow_demo_login_hints=True,
        dev_demo_reveal_pin="",
        seed_demo_users=True,
    )
    demo_no_pin.validate_production_settings()
    assert demo_no_pin.demo_hints_enabled is False
    assert demo_no_pin.should_seed_demo_users is True

    demo_enabled = Settings(
        app_env="production",
        jwt_secret_key="a-very-strong-production-secret-key-2026",
        mongodb_uri="mongodb+srv://user:pass@cluster0.example.mongodb.net/?retryWrites=true&w=majority",
        allow_demo_login_hints=True,
        dev_demo_reveal_pin="9942",
        seed_demo_users=True,
    )
    demo_enabled.validate_production_settings()
    assert demo_enabled.demo_hints_enabled is True
    assert demo_enabled.should_seed_demo_users is True


def test_mongo_uri_credentials_are_redacted_in_logs() -> None:
    sample = "Failed to connect to mongodb+srv://atlasUser:SuperSecretPass99@cluster0.abcde.mongodb.net/nexaura_copilot"
    redacted = redact_text(sample)
    assert "SuperSecretPass99" not in redacted
    assert "mongodb+srv://atlasUser:[REDACTED]@cluster0.abcde.mongodb.net" in redacted


def test_production_disables_demo_hints_and_allows_exact_cors_origin(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("APP_ENV", "production")
    monkeypatch.setenv("JWT_SECRET_KEY", "prod-test-secret-key-at-least-32-chars")
    monkeypatch.setenv("MONGODB_URI", "mongodb://10.0.0.1:27017")  # non-localhost string to pass validation
    monkeypatch.setenv("CORS_ORIGINS", "https://nexaura-frontend.vercel.app/")
    monkeypatch.setenv("ALLOW_DEMO_LOGIN_HINTS", "false")
    get_settings.cache_clear()

    try:
        app = create_app()
        # Disable lifespan DB connection side-effects by hitting routes directly without lifespan
        client = TestClient(app, raise_server_exceptions=False)
        demo_resp = client.get("/api/auth/demo-accounts")
        assert demo_resp.status_code == 404

        reveal_resp = client.post(
            "/api/auth/demo-accounts/reveal",
            json={"email": "alex.rivera@northstar.example", "pin": get_settings().dev_demo_reveal_pin or "9942"},
        )
        assert reveal_resp.status_code == 404

        # Without DEV_DEMO_REVEAL_PIN, ALLOW_DEMO_LOGIN_HINTS=true still returns 404
        monkeypatch.setenv("ALLOW_DEMO_LOGIN_HINTS", "true")
        monkeypatch.setenv("DEV_DEMO_REVEAL_PIN", "")
        get_settings.cache_clear()
        demo_no_pin = client.get("/api/auth/demo-accounts")
        assert demo_no_pin.status_code == 404
        reveal_no_pin = client.post(
            "/api/auth/demo-accounts/reveal",
            json={"email": "alex.rivera@northstar.example", "pin": "9942"},
        )
        assert reveal_no_pin.status_code == 404

        # When both ALLOW_DEMO_LOGIN_HINTS=true and DEV_DEMO_REVEAL_PIN are set, opt-in demo showcase works
        monkeypatch.setenv("DEV_DEMO_REVEAL_PIN", "9942")
        get_settings.cache_clear()
        demo_on = client.get("/api/auth/demo-accounts")
        assert demo_on.status_code == 200
        reveal_on = client.post(
            "/api/auth/demo-accounts/reveal",
            json={"email": "alex.rivera@northstar.example", "pin": "9942"},
        )
        assert reveal_on.status_code == 200

        # CORS preflight should allow the configured Vercel origin (trailing slash stripped)
        preflight = client.options(
            "/api/health",
            headers={
                "Origin": "https://nexaura-frontend.vercel.app",
                "Access-Control-Request-Method": "GET",
            },
        )
        assert preflight.status_code == 200
        assert preflight.headers.get("access-control-allow-origin") == "https://nexaura-frontend.vercel.app"
    finally:
        reset_mongo_client()
        get_settings.cache_clear()


def test_database_unavailable_returns_degraded_health_and_503(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("APP_ENV", "development")
    monkeypatch.setenv("MONGODB_URI", "mongodb://127.0.0.1:27099/?serverSelectionTimeoutMS=200")
    get_settings.cache_clear()
    reset_mongo_client()

    try:
        assert check_mongo_health() is False
        app = create_app()
        with TestClient(app) as client:
            health = client.get("/api/health")
            assert health.status_code == 200
            body = health.json()
            assert body["status"] == "degraded"
            assert body["mongodb"] == "unavailable"

            login_resp = client.post(
                "/api/auth/login",
                json={
                    "email": "alex.rivera@northstar.example",
                    "password": get_settings().demo_emp_alex_password or "TestPassword!1",
                    "id_number": "EMP-100001",
                },
            )
            assert login_resp.status_code == 503
            assert login_resp.json()["code"] == "DATABASE_UNAVAILABLE"
    finally:
        reset_mongo_client()
        get_settings.cache_clear()


def test_ephemeral_disk_recovery_via_gridfs_and_chroma_reconciliation(
    client: TestClient,
    employee_alex_headers: dict,
    test_env_setup: dict,
) -> None:
    # Upload a private conversation document
    conv = client.post("/api/conversations", json={"title": "Ephemeral disk test"}, headers=employee_alex_headers).json()
    conv_id = conv["conversation_id"]
    unique_phrase = f"EphemeralToken-{uuid.uuid4().hex[:8]}"
    up = client.post(
        f"/api/conversations/{conv_id}/documents",
        files={"file": ("ephemeral_recovery.txt", f"Recovery guidance: {unique_phrase}".encode("utf-8"), "text/plain")},
        headers=employee_alex_headers,
    )
    assert up.status_code == 200
    doc_id = up.json()["document_id"]

    # Simulate ephemeral container wipe: delete local file from disk and reset ChromaDB to a fresh empty directory
    db = get_db()
    doc_record = db.documents.find_one({"document_id": doc_id})
    assert doc_record is not None
    assert doc_record.get("gridfs_file_id") is not None
    local_file = Path(doc_record["storage_path"])
    if local_file.exists():
        local_file.unlink()

    wiped_chroma = Path(tempfile.mkdtemp(prefix="nexaura_wiped_chroma_"))
    try:
        set_chroma_path_override(wiped_chroma)
        # Reconcile ChromaDB from MongoDB + GridFS backup
        reconciled = reconcile_chroma_from_storage(db)
        assert reconciled >= 1

        hits = retrieve_relevant_chunks(
            query=unique_phrase,
            user_id="usr-emp-alex",
            conversation_id=conv_id,
        )
        assert any(h.document_id == doc_id for h in hits)

        # Download should succeed by restoring from GridFS even though local file was deleted
        dl = client.get(f"/api/documents/{doc_id}/download", headers=employee_alex_headers)
        assert dl.status_code == 200
        assert unique_phrase.encode("utf-8") in dl.content
    finally:
        set_chroma_path_override(test_env_setup["temp_dir"] / "chroma")
        shutil.rmtree(wiped_chroma, ignore_errors=True)
