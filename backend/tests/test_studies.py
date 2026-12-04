"""API contract for study CRUD, including bilateral studies (T09)."""

from pathlib import Path
from types import SimpleNamespace

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, event, select
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.api import studies
from app.database import get_db
from app.main import app
from app.models import Base, Evaluation, Image, Study


@pytest.fixture
def api(tmp_path, monkeypatch):
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )

    @event.listens_for(engine, "connect")
    def enable_foreign_keys(connection, _record):
        connection.execute("PRAGMA foreign_keys=ON")

    Base.metadata.create_all(engine)
    sessions = sessionmaker(bind=engine, expire_on_commit=False)

    def test_db():
        with sessions() as session:
            yield session

    app.dependency_overrides[get_db] = test_db
    upload_dir = tmp_path / "uploads"
    monkeypatch.setattr(studies, "get_settings", lambda: SimpleNamespace(upload_dir=str(upload_dir)))
    try:
        with TestClient(app) as client:
            yield client, sessions, upload_dir
    finally:
        app.dependency_overrides.clear()
        Base.metadata.drop_all(engine)
        engine.dispose()


def create(client, code="subject-001", side="left"):
    return client.post("/api/studies", json={"subject_code": code, "laterality": side})


def test_openapi_documents_four_study_endpoints(api):
    client, _, _ = api
    paths = client.get("/openapi.json").json()["paths"]
    assert {"post", "get"} <= paths["/api/studies"].keys()
    assert {"get", "delete"} <= paths["/api/studies/{study_id}"].keys()


def test_create_and_read_study_with_children(api):
    client, sessions, _ = api
    response = create(client)
    assert response.status_code == 201
    study = response.json()
    assert study["subject_code"] == "subject-001"
    assert study["laterality"] == "left"
    assert study["images"] == []
    assert study["measurements"] == []
    assert study["created_at"]

    with sessions() as db:
        db.add(Image(study_id=study["id"], angle=0, modality="b_mode", storage_key="image-1"))
        db.commit()
    detail = client.get(f"/api/studies/{study['id']}")
    assert detail.status_code == 200
    assert detail.json()["images"][0]["angle"] == 0
    assert "storage_key" not in detail.json()["images"][0]


def test_list_pagination_and_order(api):
    client, _, _ = api
    ids = [create(client, f"subject-{n:03d}").json()["id"] for n in range(3)]
    response = client.get("/api/studies", params={"limit": 1, "offset": 1})
    assert response.status_code == 200
    assert [study["id"] for study in response.json()] == [ids[1]]
    assert client.get("/api/studies", params={"limit": 0}).status_code == 422
    assert client.get("/api/studies", params={"offset": -1}).status_code == 422


def test_list_reports_latest_evaluation_status(api):
    client, sessions, _ = api
    study_id = create(client).json()["id"]
    with sessions() as db:
        db.add_all([
            Evaluation(study_id=study_id, criteria_met=False, status="not_evaluable",
                       rule_version="1.0", measurements_snapshot={}),
            Evaluation(study_id=study_id, criteria_met=True, status="criteria_met",
                       rule_version="1.0", measurements_snapshot={}),
        ])
        db.commit()

    response = client.get("/api/studies")
    assert response.status_code == 200
    assert response.json()[0]["latest_evaluation_status"] == "criteria_met"


def test_list_filters_on_latest_evaluation_and_study_fields(api):
    client, sessions, _ = api
    left_id = create(client, code="demo-A", side="left").json()["id"]
    right_id = create(client, code="demo-A", side="right").json()["id"]
    other_id = create(client, code="other", side="left").json()["id"]
    with sessions() as db:
        db.add_all([
            Evaluation(study_id=left_id, criteria_met=False, status="not_evaluable",
                       rule_version="1.0", review_status="outdated", measurements_snapshot={}),
            Evaluation(study_id=left_id, criteria_met=True, status="criteria_met",
                       rule_version="1.0", review_status="confirmed", measurements_snapshot={}),
            Evaluation(study_id=right_id, criteria_met=False, status="criteria_not_met",
                       rule_version="1.0", review_status="pending", measurements_snapshot={}),
        ])
        db.commit()

    def ids(**params):
        response = client.get("/api/studies", params=params)
        assert response.status_code == 200
        return [item["id"] for item in response.json()]

    assert ids(laterality="right") == [right_id]
    assert ids(subject_code="DEMO") == [right_id, left_id]
    assert ids(evaluation_status="criteria_met") == [left_id]
    assert ids(evaluation_status="not_evaluable") == []
    assert ids(review_status="confirmed") == [left_id]
    assert ids(evaluation_status="criteria_not_met", review_status="pending") == [right_id]
    assert ids(evaluation_status="none") == [other_id]
    assert ids(evaluation_status="none", review_status="pending") == []
    assert client.get("/api/studies", params={"laterality": "both"}).status_code == 422


def test_bilateral_studies_are_independent_and_duplicate_side_conflicts(api):
    client, _, _ = api
    left = create(client, side="left")
    right = create(client, side="right")
    duplicate = create(client, side="left")
    assert left.status_code == right.status_code == 201
    assert left.json()["id"] != right.json()["id"]
    assert duplicate.status_code == 409
    assert len(client.get("/api/studies").json()) == 2


@pytest.mark.parametrize("payload", [
    {"subject_code": "subject-001", "laterality": "both"},
    {"subject_code": "patient name", "laterality": "left"},
    {"subject_code": "x" * 33, "laterality": "left"},
    {"subject_code": "", "laterality": "left"},
])
def test_invalid_input_returns_422(api, payload):
    client, _, _ = api
    assert client.post("/api/studies", json=payload).status_code == 422


def test_missing_study_returns_404(api):
    client, _, _ = api
    assert client.get("/api/studies/999").status_code == 404
    assert client.delete("/api/studies/999").status_code == 404


def test_delete_removes_study_rows_and_image_files(api):
    client, sessions, upload_dir = api
    study_id = create(client).json()["id"]
    upload_dir.mkdir()
    image_path = upload_dir / "image-1"
    image_path.write_bytes(b"synthetic image")
    with sessions() as db:
        db.add(Image(study_id=study_id, angle=0, modality="b_mode", storage_key="image-1"))
        db.commit()

    response = client.delete(f"/api/studies/{study_id}")

    assert response.status_code == 204
    assert not image_path.exists()
    assert client.get(f"/api/studies/{study_id}").status_code == 404
    with sessions() as db:
        assert db.scalar(select(Study).where(Study.id == study_id)) is None
        assert db.scalar(select(Image).where(Image.study_id == study_id)) is None


def test_delete_rejects_storage_key_outside_upload_dir(api, tmp_path: Path):
    client, sessions, _ = api
    study_id = create(client).json()["id"]
    outside = tmp_path / "outside.png"
    outside.write_bytes(b"synthetic image")
    with sessions() as db:
        db.add(Image(study_id=study_id, angle=0, modality="b_mode", storage_key="../outside.png"))
        db.commit()

    assert client.delete(f"/api/studies/{study_id}").status_code == 500
    assert outside.exists()
    assert client.get(f"/api/studies/{study_id}").status_code == 200
