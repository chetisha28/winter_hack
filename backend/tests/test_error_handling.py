"""Tests for structured FastAPI error responses."""

from fastapi import APIRouter, HTTPException, status
from fastapi.testclient import TestClient
from pydantic import BaseModel

from app.main import create_application


def test_not_found_returns_structured_error(client: TestClient) -> None:
    response = client.get("/api/v1/does-not-exist")
    assert response.status_code == 404
    body = response.json()
    assert body["success"] is False
    assert body["error"]["code"] == "HTTP_404"
    assert body["error"]["message"] == "Not Found"


def test_http_and_validation_errors_are_structured() -> None:
    test_app = create_application()
    probe_router = APIRouter()

    class SamplePayload(BaseModel):
        amount: int

    @probe_router.get("/probe-error")
    def raise_http() -> None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Expense not found"
        )

    @probe_router.post("/probe-validate")
    def validate_body(payload: SamplePayload) -> SamplePayload:
        return payload

    test_app.include_router(probe_router, prefix="/api/v1")

    with TestClient(test_app) as test_client:
        err_res = test_client.get("/api/v1/probe-error")
        assert err_res.status_code == 404
        assert err_res.json() == {
            "success": False,
            "error": {
                "code": "HTTP_404",
                "message": "Expense not found",
                "details": None,
            },
        }

        val_res = test_client.post(
            "/api/v1/probe-validate", json={"amount": "not-an-int"}
        )
        assert val_res.status_code == 422
        val_body = val_res.json()
        assert val_body["success"] is False
        assert val_body["error"]["code"] == "VALIDATION_ERROR"
        assert isinstance(val_body["error"]["details"], list)
