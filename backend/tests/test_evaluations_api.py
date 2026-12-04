"""API tests for measurements, evaluations and specialist review (T07, T08, T09)."""

import pytest

from tests.test_studies import api, create  # noqa: F401  (fixture reuse)


def put(client, study_id, angle, **values):
    return client.put(f"/api/studies/{study_id}/measurements/{angle}", json=values)


ADEQUATE_T01 = {
    0: {"diameter_mm": 7.4, "velocity_cm_s": 30, "quality": "adequate", "patency": "patent"},
    180: {"diameter_mm": 0, "velocity_cm_s": 0, "quality": "adequate", "patency": "occluded"},
}


def record(client, study_id, values=ADEQUATE_T01):
    for angle, payload in values.items():
        assert put(client, study_id, angle, **payload).status_code == 200


def test_upsert_creates_then_updates_single_measurement(api):  # noqa: F811
    client, _, _ = api
    study_id = create(client).json()["id"]
    first = put(client, study_id, 90, diameter_mm=5.0, quality="adequate")
    assert first.status_code == 200
    second = put(client, study_id, 90, diameter_mm=5.5, quality="limited")
    assert second.status_code == 200
    assert first.json()["id"] == second.json()["id"]

    measurements = client.get(f"/api/studies/{study_id}").json()["measurements"]
    assert len(measurements) == 1
    assert measurements[0]["diameter_mm"] == 5.5
    assert measurements[0]["quality"] == "limited"


def test_upsert_is_idempotent(api):  # noqa: F811
    client, _, _ = api
    study_id = create(client).json()["id"]
    a = put(client, study_id, 0, diameter_mm=7.0).json()
    b = put(client, study_id, 0, diameter_mm=7.0).json()
    assert {k: v for k, v in a.items() if k != "updated_at"} == {
        k: v for k, v in b.items() if k != "updated_at"
    }


def test_null_and_zero_are_distinct(api):  # noqa: F811
    client, _, _ = api
    study_id = create(client).json()["id"]
    response = put(client, study_id, 180, diameter_mm=0, velocity_cm_s=None)
    assert response.json()["diameter_mm"] == 0
    assert response.json()["velocity_cm_s"] is None


@pytest.mark.parametrize("angle, payload", [
    (45, {"diameter_mm": 1}),
    (0, {"diameter_mm": -1}),
    (0, {"velocity_cm_s": -0.5}),
    (0, {"quality": "excellent"}),
    (0, {"patency": "open"}),
])
def test_t07_invalid_measurement_rejected(api, angle, payload):  # noqa: F811
    client, _, _ = api
    study_id = create(client).json()["id"]
    assert put(client, study_id, angle, **payload).status_code == 422


def test_measurement_for_missing_study_is_404(api):  # noqa: F811
    client, _, _ = api
    assert put(client, 999, 0, diameter_mm=1).status_code == 404


def test_create_and_list_evaluations_with_snapshot(api):  # noqa: F811
    client, _, _ = api
    study_id = create(client, side="right").json()["id"]
    record(client, study_id)

    response = client.post(f"/api/studies/{study_id}/evaluations")
    assert response.status_code == 201
    body = response.json()
    assert body["laterality"] == "right"
    assert body["diameter_0_mm"] == 7.4
    assert body["diameter_180_mm"] == 0
    assert body["velocity_180_cm_s"] == 0
    assert body["compression_pct"] == pytest.approx(100.0)
    assert body["criteria_met"] is True
    assert body["status"] == "criteria_met"
    assert body["rule_version"] == "1.0"
    assert body["review_status"] == "pending"
    assert body["measurements_snapshot"]["90"] is None

    second = client.post(f"/api/studies/{study_id}/evaluations").json()
    listed = client.get(f"/api/studies/{study_id}/evaluations").json()
    assert [item["id"] for item in listed] == [second["id"], body["id"]]


def test_snapshot_does_not_change_when_measurements_change(api):  # noqa: F811
    client, _, _ = api
    study_id = create(client).json()["id"]
    record(client, study_id)
    original = client.post(f"/api/studies/{study_id}/evaluations").json()

    put(client, study_id, 180, diameter_mm=4, velocity_cm_s=35, quality="adequate")
    stored = client.get(f"/api/studies/{study_id}/evaluations").json()[0]
    assert stored["measurements_snapshot"] == original["measurements_snapshot"]
    assert stored["status"] == "criteria_met"


def test_evaluation_without_measurements_is_not_evaluable(api):  # noqa: F811
    client, _, _ = api
    study_id = create(client).json()["id"]
    body = client.post(f"/api/studies/{study_id}/evaluations").json()
    assert body["status"] == "not_evaluable"
    assert body["compression_pct"] is None
    assert body["reasons"]


def test_evaluations_for_missing_study_are_404(api):  # noqa: F811
    client, _, _ = api
    assert client.post("/api/studies/999/evaluations").status_code == 404
    assert client.get("/api/studies/999/evaluations").status_code == 404


def test_review_confirm_and_correct(api):  # noqa: F811
    client, _, _ = api
    study_id = create(client).json()["id"]
    record(client, study_id)
    evaluation_id = client.post(f"/api/studies/{study_id}/evaluations").json()["id"]

    confirmed = client.patch(
        f"/api/evaluations/{evaluation_id}/review", json={"review_status": "confirmed"}
    )
    assert confirmed.status_code == 200
    assert confirmed.json()["review_status"] == "confirmed"
    assert confirmed.json()["reviewed_at"]

    no_notes = client.patch(
        f"/api/evaluations/{evaluation_id}/review", json={"review_status": "corrected"}
    )
    assert no_notes.status_code == 422
    corrected = client.patch(
        f"/api/evaluations/{evaluation_id}/review",
        json={"review_status": "corrected", "review_notes": "Ajustar diámetro basal"},
    )
    assert corrected.json()["review_notes"] == "Ajustar diámetro basal"
    assert [event["status"] for event in corrected.json()["review_history"]] == [
        "confirmed", "corrected"
    ]
    assert corrected.json()["review_history"][0]["notes"] is None
    assert corrected.json()["review_history"][1]["notes"] == "Ajustar diámetro basal"
    assert client.get(f"/api/studies/{study_id}/evaluations").json()[0]["review_status"] == "corrected"


@pytest.mark.parametrize("payload", [{"review_status": "pending"}, {"review_status": "outdated"}])
def test_review_rejects_non_review_states(api, payload):  # noqa: F811
    client, _, _ = api
    study_id = create(client).json()["id"]
    evaluation_id = client.post(f"/api/studies/{study_id}/evaluations").json()["id"]
    assert client.patch(f"/api/evaluations/{evaluation_id}/review", json=payload).status_code == 422


def test_review_missing_evaluation_is_404(api):  # noqa: F811
    client, _, _ = api
    response = client.patch("/api/evaluations/999/review", json={"review_status": "confirmed"})
    assert response.status_code == 404


def test_t08_modified_measurement_outdates_reviewed_evaluation(api):  # noqa: F811
    client, _, _ = api
    study_id = create(client).json()["id"]
    record(client, study_id)
    evaluation_id = client.post(f"/api/studies/{study_id}/evaluations").json()["id"]
    client.patch(f"/api/evaluations/{evaluation_id}/review", json={"review_status": "confirmed"})

    # Notes-only change keeps the review valid.
    put(client, study_id, 180, **ADEQUATE_T01[180], notes="solo una nota")
    assert client.get(f"/api/studies/{study_id}/evaluations").json()[0]["review_status"] == "confirmed"

    put(client, study_id, 180, diameter_mm=2, velocity_cm_s=0, quality="adequate")
    history = client.get(f"/api/studies/{study_id}/evaluations").json()
    assert len(history) == 1
    assert history[0]["review_status"] == "outdated"
    assert [event["status"] for event in history[0]["review_history"]] == [
        "confirmed", "outdated"
    ]

    blocked = client.patch(
        f"/api/evaluations/{evaluation_id}/review", json={"review_status": "confirmed"}
    )
    assert blocked.status_code == 409

    fresh = client.post(f"/api/studies/{study_id}/evaluations").json()
    assert fresh["review_status"] == "pending"
    assert fresh["status"] == "criteria_not_met"
    assert len(client.get(f"/api/studies/{study_id}/evaluations").json()) == 2


def test_t09_bilateral_studies_are_evaluated_independently(api):  # noqa: F811
    client, _, _ = api
    left = create(client, side="left").json()["id"]
    right = create(client, side="right").json()["id"]
    record(client, left)
    put(client, right, 0, diameter_mm=8, quality="adequate")
    put(client, right, 180, diameter_mm=4, velocity_cm_s=35, quality="adequate")

    assert client.post(f"/api/studies/{left}/evaluations").json()["status"] == "criteria_met"
    right_eval = client.post(f"/api/studies/{right}/evaluations").json()
    assert right_eval["status"] == "criteria_not_met"
    assert right_eval["laterality"] == "right"
    assert len(client.get(f"/api/studies/{left}/evaluations").json()) == 1
