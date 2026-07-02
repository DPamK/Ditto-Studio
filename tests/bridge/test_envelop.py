"""Tests for JSON-RPC envelope models."""

from ditto_studio.bridge.envelop import (
    INVALID_REQUEST,
    JsonRpcError,
    JsonRpcRequest,
    JsonRpcSuccess,
    make_error,
)


def test_json_rpc_request_defaults_params() -> None:
    request = JsonRpcRequest.model_validate(
        {"jsonrpc": "2.0", "id": "req-1", "method": "core.ping"}
    )

    assert request.params == {}


def test_json_rpc_success_serializes_result() -> None:
    response = JsonRpcSuccess(id="req-1", result={"ok": True})

    assert response.model_dump() == {
        "jsonrpc": "2.0",
        "id": "req-1",
        "result": {"ok": True},
    }


def test_make_error_builds_json_rpc_error() -> None:
    response = make_error("req-1", INVALID_REQUEST, "Invalid request", {"field": "id"})

    assert isinstance(response, JsonRpcError)
    assert response.model_dump() == {
        "jsonrpc": "2.0",
        "id": "req-1",
        "error": {
            "code": INVALID_REQUEST,
            "message": "Invalid request",
            "data": {"field": "id"},
        },
    }
