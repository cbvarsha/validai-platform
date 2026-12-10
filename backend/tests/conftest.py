"""Pytest fixtures: isolated SQLite test database, fresh tables per test."""
import os
import sys
from pathlib import Path

# Point the app at a throwaway SQLite file BEFORE importing the app.
TEST_DB = Path(__file__).resolve().parent / "test_validai.db"
os.environ["DATABASE_URL"] = f"sqlite:///{TEST_DB}"

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import pytest  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402

from app.database import engine  # noqa: E402
from app.main import app  # noqa: E402
from app.models import Base  # noqa: E402

AUTHOR = {"X-User-Role": "Author", "X-User-Name": "alice-author"}
QA = {"X-User-Role": "QA Reviewer", "X-User-Name": "quinn-qa"}
ADMIN = {"X-User-Role": "Administrator", "X-User-Name": "ada-admin"}


@pytest.fixture(autouse=True)
def fresh_db():
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)
    yield
    Base.metadata.drop_all(bind=engine)


@pytest.fixture()
def client():
    return TestClient(app)


@pytest.fixture()
def project(client):
    r = client.post("/api/v1/projects", json={"name": "Test Project", "description": "d", "system_type": "Dashboard"}, headers=AUTHOR)
    assert r.status_code == 201, r.text
    return r.json()


@pytest.fixture()
def requirement(client, project):
    r = client.post(
        f"/api/v1/projects/{project['id']}/requirements",
        json={"title": "Login must be user-friendly and fast",
              "description": "The system should be user-friendly and fast as needed etc.",
              "category": "Security", "priority": "High", "acceptance_criteria": ""},
        headers=AUTHOR,
    )
    assert r.status_code == 201, r.text
    return r.json()
