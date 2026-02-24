"""API 엔드포인트 테스트."""

import pytest
from unittest.mock import patch, MagicMock


@pytest.fixture
def client():
    """FastAPI TestClient를 생성한다."""
    from fastapi.testclient import TestClient
    from app.main import app
    return TestClient(app)


def test_root_endpoint(client):
    """루트 엔드포인트가 서비스 정보를 반환해야 한다."""
    resp = client.get("/")
    assert resp.status_code == 200
    data = resp.json()
    assert data["service"] == "auto-code-fixer"
    assert "version" in data


def test_health_check(client):
    """헬스체크가 정상 응답해야 한다."""
    resp = client.get("/api/v1/health/")
    assert resp.status_code == 200
    data = resp.json()
    assert data["status"] == "ok"


def test_health_detailed(client):
    """상세 헬스체크가 컴포넌트 상태를 포함해야 한다."""
    resp = client.get("/api/v1/health/detailed")
    assert resp.status_code == 200
    data = resp.json()
    assert "components" in data
    assert "api" in data["components"]


def test_autofix_trigger_missing_error_log(client):
    """error_log 없이 요청하면 422 에러를 반환해야 한다."""
    resp = client.post("/api/v1/autofix/trigger", json={})
    assert resp.status_code == 422


@patch("app.api.v1.endpoints.autofix.trigger_autofix")
def test_autofix_trigger_success(mock_task, client):
    """유효한 요청 시 태스크가 큐에 등록되어야 한다."""
    mock_result = MagicMock()
    mock_result.id = "test-task-id-123"
    mock_task.delay.return_value = mock_result

    resp = client.post(
        "/api/v1/autofix/trigger",
        json={"error_log": "NullPointerException at line 42"},
    )
    assert resp.status_code == 200
    data = resp.json()
    assert data["task_id"] == "test-task-id-123"
    assert data["status"] == "queued"


@patch("app.api.v1.endpoints.autofix.trigger_autofix")
def test_autofix_trigger_with_options(mock_task, client):
    """repo, target_branch, callback_url 옵션이 전달되어야 한다."""
    mock_result = MagicMock()
    mock_result.id = "task-456"
    mock_task.apply_async.return_value = mock_result

    resp = client.post(
        "/api/v1/autofix/trigger",
        json={
            "error_log": "TypeError: undefined is not a function",
            "repo": "my-org/my-app",
            "target_branch": "develop",
            "callback_url": "https://example.com/callback",
        },
    )
    assert resp.status_code == 200
    data = resp.json()
    assert data["task_id"] == "task-456"


def test_task_status_not_found(client):
    """존재하지 않는 태스크 조회 시 적절한 응답을 반환해야 한다."""
    resp = client.get("/api/v1/tasks/nonexistent-id")
    assert resp.status_code == 200
    data = resp.json()
    assert "status" in data
