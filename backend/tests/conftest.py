"""Pytest fixtures providing isolated MongoDB, ChromaDB, and simulated state per test session."""

import os
import shutil
import tempfile
import uuid
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app.agents.llm import set_force_llm_failure
from app.auth.seed import get_demo_seed_users, seed_demo_users
from app.core.config import get_settings
from app.core.database import ensure_indexes, get_db, get_mongo_client, set_database_override
from app.main import create_app
from app.rag.store import seed_sample_knowledge_base, set_chroma_path_override
from app.security.guardrails import reset_rate_limits
from app.tools.base import SIM_STATE

TEST_DEMO_ENV = {
    "LANGUAGE_DETECTION_MODE": "heuristic_only",
    "DEV_DEMO_REVEAL_PIN": "9942",
    "SUPER_ADMIN_EMAIL": "",
    "SUPER_ADMIN_PASSWORD": "",
    "SUPER_ADMIN_ID": "",
    "DEMO_EMP_ALEX_PASSWORD": "TestEmpAlex!2026",
    "DEMO_EMP_MAYA_PASSWORD": "TestEmpMaya!2026",
    "DEMO_ENG_JORDAN_PASSWORD": "TestEngJord!2026",
    "DEMO_ADM_SAM_PASSWORD": "TestAdmSamr!2026",
    "DEMO_SA_PASSWORD": "TestSaRoot!2026",
    "DEMO_EMP_ALEX_ID": "EMP-100001",
    "DEMO_EMP_MAYA_ID": "EMP-100002",
    "DEMO_ENG_JORDAN_ID": "SUP-200001",
    "DEMO_ADM_SAM_ID": "ADM-300001",
    "DEMO_SA_ID": "SA-900001",
}


@pytest.fixture(scope="session")
def test_env_setup():
    for k, v in TEST_DEMO_ENV.items():
        os.environ[k] = v
    get_settings.cache_clear()

    test_db_name = f"nexaura_test_{uuid.uuid4().hex[:8]}"
    temp_dir = Path(tempfile.mkdtemp(prefix="nexaura_test_"))
    chroma_dir = temp_dir / "chroma"
    set_database_override(test_db_name)
    set_chroma_path_override(chroma_dir)

    db = get_db()
    ensure_indexes(db)
    seed_demo_users(db)
    seed_sample_knowledge_base(db)

    yield {"db_name": test_db_name, "temp_dir": temp_dir}

    get_mongo_client().drop_database(test_db_name)
    set_database_override(None)
    set_chroma_path_override(None)
    get_settings.cache_clear()
    shutil.rmtree(temp_dir, ignore_errors=True)


@pytest.fixture(autouse=True)
def reset_sim_and_llm():
    SIM_STATE.reset()
    set_force_llm_failure(False)
    reset_rate_limits()
    yield
    SIM_STATE.reset()
    set_force_llm_failure(False)
    reset_rate_limits()


@pytest.fixture()
def client(test_env_setup):
    app = create_app()
    with TestClient(app) as c:
        yield c


def auth_headers(client: TestClient, email: str, password: str, id_number: str) -> dict:
    resp = client.post(
        "/api/auth/login",
        json={"email": email, "password": password, "id_number": id_number},
    )
    assert resp.status_code == 200, resp.text
    token = resp.json()["access_token"]
    return {"Authorization": f"Bearer {token}"}


@pytest.fixture()
def employee_alex_headers(client: TestClient) -> dict:
    u = get_demo_seed_users()[0]
    return auth_headers(client, u["email"], u["demo_password"], u["demo_id_number"])


@pytest.fixture()
def employee_maya_headers(client: TestClient) -> dict:
    u = get_demo_seed_users()[1]
    return auth_headers(client, u["email"], u["demo_password"], u["demo_id_number"])


@pytest.fixture()
def engineer_headers(client: TestClient) -> dict:
    u = get_demo_seed_users()[2]
    return auth_headers(client, u["email"], u["demo_password"], u["demo_id_number"])


@pytest.fixture()
def admin_headers(client: TestClient) -> dict:
    u = get_demo_seed_users()[3]
    return auth_headers(client, u["email"], u["demo_password"], u["demo_id_number"])


@pytest.fixture()
def super_admin_headers(client: TestClient) -> dict:
    u = get_demo_seed_users()[4]
    return auth_headers(client, u["email"], u["demo_password"], u["demo_id_number"])
