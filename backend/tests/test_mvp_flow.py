"""Synthetic end-to-end API flow for the research MVP."""

from types import SimpleNamespace

from app.services import storage
from tests.fixtures.synthetic import png_bytes
from tests.test_studies import api  # noqa: F401 - shared fixture


def test_create_upload_measure_evaluate_review_and_retrieve(api, monkeypatch):  # noqa: F811
    client, _, upload_dir = api
    monkeypatch.setattr(
        storage, "get_settings",
        lambda: SimpleNamespace(upload_dir=str(upload_dir), max_upload_bytes=1024 * 1024),
    )

    created = client.post(
        "/api/studies", json={"subject_code": "synthetic-001", "laterality": "left"}
    )
    assert created.status_code == 201
    study_id = created.json()["id"]

    image_ids = []
    for angle in (0, 90, 180):
        response = client.post(
            f"/api/studies/{study_id}/images",
            data={"angle": str(angle), "modality": "b_mode"},
            files={"file": ("synthetic.png", png_bytes(), "image/png")},
        )
        assert response.status_code == 201
        image_ids.append(response.json()["id"])
    assert len(list(upload_dir.iterdir())) == 3
    assert client.get(f"/api/images/{image_ids[0]}").headers["cache-control"] == "no-store"

    for angle, diameter, velocity in ((0, 7.4, 30), (90, 5.2, 18), (180, 0, 0)):
        response = client.put(
            f"/api/studies/{study_id}/measurements/{angle}",
            json={"diameter_mm": diameter, "velocity_cm_s": velocity,
                  "patency": "occluded" if angle == 180 else "patent", "quality": "adequate"},
        )
        assert response.status_code == 200

    evaluation = client.post(f"/api/studies/{study_id}/evaluations")
    assert evaluation.status_code == 201
    first = evaluation.json()
    assert first["status"] == "criteria_met"
    assert first["compression_pct"] == 100
    review = client.patch(
        f"/api/evaluations/{first['id']}/review", json={"review_status": "confirmed"}
    )
    assert review.status_code == 200
    assert review.json()["review_history"][0]["status"] == "confirmed"

    detail = client.get(f"/api/studies/{study_id}").json()
    assert len(detail["images"]) == len(detail["measurements"]) == 3
    assert detail["latest_evaluation_status"] == "criteria_met"
    assert client.get("/api/studies", params={"review_status": "confirmed"}).json()[0]["id"] == study_id

    changed = client.put(
        f"/api/studies/{study_id}/measurements/180",
        json={"diameter_mm": 4, "velocity_cm_s": 25,
              "patency": "patent", "quality": "adequate"},
    )
    assert changed.status_code == 200
    history = client.get(f"/api/studies/{study_id}/evaluations").json()
    assert history[0]["review_status"] == "outdated"
    assert history[0]["measurements_snapshot"] == first["measurements_snapshot"]
    assert [event["status"] for event in history[0]["review_history"]] == ["confirmed", "outdated"]

    fresh = client.post(f"/api/studies/{study_id}/evaluations").json()
    assert fresh["status"] == "criteria_not_met"
    assert len(client.get(f"/api/studies/{study_id}/evaluations").json()) == 2
