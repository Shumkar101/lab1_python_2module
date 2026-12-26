import json
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app import create_app
from service import ReservationService, ServiceError


def make_client(tmp_path: Path, stock: dict[str, int] | None = None) -> TestClient:
    config_file = tmp_path / "config.json"
    config_file.write_text(
        json.dumps({"stock": stock if stock is not None else {"A": 5}}),
        encoding="utf-8",
    )
    return TestClient(create_app(config_file))


def test_service_direct_usage() -> None:
    service = ReservationService({"A": 3, "B": 1})
    assert service.create_reservation("r2", "A", 2) == "r2"
    assert service.create_reservation("r1", "B", 1) == "r1"
    assert service.get_state() == {"available": {"A": 1, "B": 0}, "active_ids": ["r1", "r2"]}

    service.cancel_reservation("r2")
    assert service.get_state() == {"available": {"A": 3, "B": 0}, "active_ids": ["r1"]}

    with pytest.raises(ServiceError) as exc_info:
        service.create_reservation("r2", "A", 1)
    assert exc_info.value.status_code == 409
    assert exc_info.value.code == "duplicate_id"


def test_default_and_env_config(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    default_client = TestClient(create_app())
    resp = default_client.get("/state")
    assert resp.status_code == 200
    assert resp.json() == {"available": {"A": 5}, "active_ids": []}

    custom_file = tmp_path / "custom.json"
    custom_file.write_text(json.dumps({"stock": {"GAME": 2}}), encoding="utf-8")
    monkeypatch.setenv("APP_CONFIG", str(custom_file))

    env_client = TestClient(create_app())
    env_resp = env_client.get("/state")
    assert env_resp.status_code == 200
    assert env_resp.json() == {"available": {"GAME": 2}, "active_ids": []}


def test_create_and_cancel_success(tmp_path: Path) -> None:
    client = make_client(tmp_path, {"A": 5})

    create_resp = client.post("/reservations", json={"id": "r1", "sku": "A", "quantity": 5})
    assert create_resp.status_code == 201
    assert create_resp.json() == {"id": "r1"}

    state_resp = client.get("/state")
    assert state_resp.status_code == 200
    assert state_resp.json() == {"available": {"A": 0}, "active_ids": ["r1"]}

    del_resp = client.delete("/reservations/r1")
    assert del_resp.status_code == 204
    assert del_resp.content == b""

    state_after = client.get("/state")
    assert state_after.status_code == 200
    assert state_after.json() == {"available": {"A": 5}, "active_ids": []}


def test_control_scenario(tmp_path: Path) -> None:
    client = make_client(tmp_path, {"A": 5})

    r1 = client.post("/reservations", json={"id": "r1", "sku": "A", "quantity": 5})
    assert r1.status_code == 201
    assert r1.json() == {"id": "r1"}

    r2_fail = client.post("/reservations", json={"id": "r2", "sku": "A", "quantity": 1})
    assert r2_fail.status_code == 409
    assert r2_fail.json() == {"detail": "insufficient_stock"}

    state_after_fail = client.get("/state")
    assert state_after_fail.json() == {"available": {"A": 0}, "active_ids": ["r1"]}

    cancel_r1 = client.delete("/reservations/r1")
    assert cancel_r1.status_code == 204
    assert cancel_r1.content == b""

    r2_ok = client.post("/reservations", json={"id": "r2", "sku": "A", "quantity": 1})
    assert r2_ok.status_code == 201
    assert r2_ok.json() == {"id": "r2"}

    final_state = client.get("/state")
    assert final_state.status_code == 200
    assert final_state.json() == {"available": {"A": 4}, "active_ids": ["r2"]}


def test_business_errors_and_state_preserved(tmp_path: Path) -> None:
    client = make_client(tmp_path, {"A": 5})

    resp = client.post("/reservations", json={"id": "r_bad_sku", "sku": "Z", "quantity": 1})
    assert resp.status_code == 404
    assert resp.json() == {"detail": "unknown_sku"}
    assert client.get("/state").json() == {"available": {"A": 5}, "active_ids": []}

    resp = client.post("/reservations", json={"id": "r_bad_qty", "sku": "A", "quantity": 0})
    assert resp.status_code == 422
    assert resp.json() == {"detail": "invalid_quantity"}
    assert client.get("/state").json() == {"available": {"A": 5}, "active_ids": []}

    resp = client.post("/reservations", json={"id": "r_too_much", "sku": "A", "quantity": 6})
    assert resp.status_code == 409
    assert resp.json() == {"detail": "insufficient_stock"}
    assert client.get("/state").json() == {"available": {"A": 5}, "active_ids": []}

    resp = client.post("/reservations", json={"id": "r_bad_sku", "sku": "A", "quantity": 1})
    assert resp.status_code == 201

    resp = client.post("/reservations", json={"id": "r_bad_sku", "sku": "A", "quantity": 1})
    assert resp.status_code == 409
    assert resp.json() == {"detail": "duplicate_id"}
    assert client.get("/state").json() == {"available": {"A": 4}, "active_ids": ["r_bad_sku"]}

    assert client.delete("/reservations/r_bad_sku").status_code == 204
    resp = client.post("/reservations", json={"id": "r_bad_sku", "sku": "A", "quantity": 1})
    assert resp.status_code == 409
    assert resp.json() == {"detail": "duplicate_id"}
    assert client.get("/state").json() == {"available": {"A": 5}, "active_ids": []}

    for missing_id in ("r_bad_sku", "never_existed"):
        del_resp = client.delete(f"/reservations/{missing_id}")
        assert del_resp.status_code == 404
        assert del_resp.json() == {"detail": "not_active"}
        assert client.get("/state").json() == {"available": {"A": 5}, "active_ids": []}


def test_error_check_order(tmp_path: Path) -> None:
    client = make_client(tmp_path, {"A": 2})
    assert client.post("/reservations", json={"id": "r1", "sku": "A", "quantity": 1}).status_code == 201

    resp = client.post("/reservations", json={"id": "r1", "sku": "NO_SKU", "quantity": 0})
    assert resp.status_code == 409
    assert resp.json() == {"detail": "duplicate_id"}

    resp = client.post("/reservations", json={"id": "r2", "sku": "NO_SKU", "quantity": -5})
    assert resp.status_code == 404
    assert resp.json() == {"detail": "unknown_sku"}

    resp = client.post("/reservations", json={"id": "r3", "sku": "A", "quantity": 0})
    assert resp.status_code == 422
    assert resp.json() == {"detail": "invalid_quantity"}


def test_validation_errors(tmp_path: Path) -> None:
    client = make_client(tmp_path, {"A": 5})

    resp = client.post("/reservations", json={"id": "r1", "sku": "A"})
    assert resp.status_code == 422
    assert isinstance(resp.json()["detail"], list)

    resp = client.post(
        "/reservations",
        content="{not valid json",
        headers={"Content-Type": "application/json"},
    )
    assert resp.status_code == 422
    assert isinstance(resp.json()["detail"], list)

    resp = client.post("/reservations", json={"id": "плохой id!", "sku": "A", "quantity": 1})
    assert resp.status_code == 422
    assert isinstance(resp.json()["detail"], list)
