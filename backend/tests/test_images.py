"""Image upload and download API tests with synthetic content (T07)."""

import io
from types import SimpleNamespace

import pytest
from PIL import Image as PillowImage

from app.services import storage
from tests.test_studies import api  # noqa: F401


def png_bytes() -> bytes:
    output = io.BytesIO()
    PillowImage.new("RGB", (4, 4), "blue").save(output, format="PNG")
    return output.getvalue()


@pytest.fixture
def image_api(request, monkeypatch):
    client, sessions, upload_dir = request.getfixturevalue("api")
    monkeypatch.setattr(
        storage,
        "get_settings",
        lambda: SimpleNamespace(upload_dir=str(upload_dir), max_upload_bytes=1024 * 1024),
    )
    return client, sessions, upload_dir


def study_id(client):
    response = client.post(
        "/api/studies", json={"subject_code": "synthetic-001", "laterality": "left"}
    )
    assert response.status_code == 201
    return response.json()["id"]


def upload(client, study, angle="0", modality="b_mode", content=None):
    return client.post(
        f"/api/studies/{study}/images",
        data={"angle": angle, "modality": modality},
        files={"file": ("scan.png", png_bytes() if content is None else content, "image/png")},
    )


def test_valid_upload_and_private_download(image_api):
    client, _, upload_dir = image_api
    study = study_id(client)

    response = upload(client, study)

    assert response.status_code == 201
    image = response.json()
    assert image["study_id"] == study
    assert image["angle"] == 0
    assert image["modality"] == "b_mode"
    assert len(list(upload_dir.iterdir())) == 1

    download = client.get(f"/api/images/{image['id']}")
    assert download.status_code == 200
    assert download.headers["content-type"] == "image/png"
    assert download.headers["cache-control"] == "no-store"
    with PillowImage.open(io.BytesIO(download.content)) as decoded:
        assert decoded.size == (4, 4)
    assert client.get(f"/uploads/{next(upload_dir.iterdir()).name}").status_code == 404


def test_multiple_images_per_study_and_angle(image_api):
    client, _, _ = image_api
    study = study_id(client)

    first = upload(client, study, modality="b_mode")
    second = upload(client, study, modality="color_doppler")

    assert first.status_code == second.status_code == 201
    assert first.json()["id"] != second.json()["id"]
    detail = client.get(f"/api/studies/{study}").json()
    assert len(detail["images"]) == 2
    assert {item["modality"] for item in detail["images"]} == {
        "b_mode", "color_doppler"
    }


@pytest.mark.parametrize(
    ("angle", "modality"),
    [("45", "b_mode"), ("90", "mri")],
)
def test_invalid_angle_or_modality_returns_422_without_file(image_api, angle, modality):
    client, _, upload_dir = image_api
    study = study_id(client)

    response = upload(client, study, angle=angle, modality=modality)

    assert response.status_code == 422
    assert not upload_dir.exists()


def test_text_file_returns_422_without_file(image_api):
    client, _, upload_dir = image_api
    study = study_id(client)

    response = upload(client, study, content=b"not an image")

    assert response.status_code == 422
    assert "PNG" in response.json()["detail"]
    assert not upload_dir.exists()


def test_missing_study_and_image_return_404(image_api):
    client, _, upload_dir = image_api

    assert upload(client, 999).status_code == 404
    assert client.get("/api/images/999").status_code == 404
    assert not upload_dir.exists()


def test_oversized_image_returns_413(image_api, monkeypatch):
    client, _, upload_dir = image_api
    study = study_id(client)
    monkeypatch.setattr(
        storage,
        "get_settings",
        lambda: SimpleNamespace(upload_dir=str(upload_dir), max_upload_bytes=16),
    )

    assert upload(client, study).status_code == 413
    assert not upload_dir.exists()
