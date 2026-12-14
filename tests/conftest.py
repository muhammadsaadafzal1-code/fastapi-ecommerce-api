"""Test fixtures: isolated in-memory-style SQLite DB per test session run.

Each test gets a fresh database (tables dropped/recreated) so tests are
independent. The app's get_db dependency is overridden to use the test DB.
"""
import os

os.environ["ADMIN_API_KEY"] = "test-admin-key"

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.database import Base, get_db
from app.main import app

engine = create_engine(
    "sqlite://",
    connect_args={"check_same_thread": False},
    poolclass=StaticPool,
)
TestingSession = sessionmaker(autocommit=False, autoflush=False, bind=engine)

ADMIN = {"X-Admin-Key": "test-admin-key"}
ALICE = {"X-User-Id": "alice"}
BOB = {"X-User-Id": "bob"}


def override_get_db():
    db = TestingSession()
    try:
        yield db
    finally:
        db.close()


app.dependency_overrides[get_db] = override_get_db


@pytest.fixture()
def client():
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)
    # Note: no `with` block, so the startup seed does not run in tests.
    return TestClient(app)


@pytest.fixture()
def make_product(client):
    def _make(name="Widget", price=10.0, stock=5, category_id=None, description="A widget"):
        r = client.post("/products", headers=ADMIN, json={
            "name": name, "description": description, "price": price,
            "stock": stock, "category_id": category_id,
        })
        assert r.status_code == 201, r.text
        return r.json()
    return _make
