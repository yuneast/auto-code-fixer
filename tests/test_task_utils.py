"""app.tasks.task_utils 모듈 테스트."""

import os
import shutil

import pytest


def test_normalize_text_removes_timestamps():
    """타임스탬프가 정규화 과정에서 제거되어야 한다."""
    from app.tasks.task_utils import _normalize_text_for_signature

    text = "[2025-09-04T12:52:34.112092+09:00] ERROR: something failed"
    result = _normalize_text_for_signature(text)
    assert "2025" not in result
    assert "12:52" not in result


def test_normalize_text_removes_ips():
    """IP 주소가 정규화 과정에서 제거되어야 한다."""
    from app.tasks.task_utils import _normalize_text_for_signature

    text = "Connection from 192.168.0.1 refused"
    result = _normalize_text_for_signature(text)
    assert "192.168.0.1" not in result


def test_normalize_text_removes_uuids():
    """UUID가 정규화 과정에서 제거되어야 한다."""
    from app.tasks.task_utils import _normalize_text_for_signature

    text = "request_id: 550e8400-e29b-41d4-a716-446655440000"
    result = _normalize_text_for_signature(text)
    assert "550e8400" not in result


def test_compute_error_signature_stable():
    """동일 에러 텍스트는 동일 시그니처를 생성해야 한다."""
    from app.tasks.task_utils import compute_error_signature

    sig1 = compute_error_signature("NullPointerException at line 42", "autofix")
    sig2 = compute_error_signature("NullPointerException at line 42", "autofix")
    assert sig1 == sig2
    assert sig1.startswith("autofix:")


def test_compute_error_signature_ignores_timestamps():
    """타임스탬프만 다른 에러는 동일 시그니처를 가져야 한다."""
    from app.tasks.task_utils import compute_error_signature

    sig1 = compute_error_signature("[2025-01-01T10:00:00+09:00] ERROR: fail", "autofix")
    sig2 = compute_error_signature("[2025-06-15T23:59:59+09:00] ERROR: fail", "autofix")
    assert sig1 == sig2


def test_make_temp_workdir_creates_dir():
    """임시 작업 디렉토리가 /tmp 아래에 생성되어야 한다."""
    from app.tasks.task_utils import make_temp_workdir, cleanup_workdir

    path = make_temp_workdir("test_")
    try:
        assert os.path.isdir(path)
        assert path.startswith("/tmp/")
        assert "acf_test_" in path
    finally:
        cleanup_workdir(path)


def test_cleanup_workdir_removes_dir():
    """cleanup_workdir이 디렉토리를 올바르게 삭제해야 한다."""
    from app.tasks.task_utils import make_temp_workdir, cleanup_workdir

    path = make_temp_workdir("test_")
    assert os.path.isdir(path)
    cleanup_workdir(path)
    assert not os.path.exists(path)


def test_cleanup_workdir_ignores_non_tmp():
    """cleanup_workdir이 /tmp 외부의 경로를 삭제하지 않아야 한다."""
    from app.tasks.task_utils import cleanup_workdir

    # /tmp 밖의 경로는 삭제하면 안 됨
    cleanup_workdir("/home/user/important")  # 아무 일도 일어나지 않아야 함


def test_extract_github_pr_url():
    """텍스트에서 GitHub PR URL을 올바르게 추출해야 한다."""
    from app.tasks.task_utils import extract_github_pr_url

    text = "PR created: https://github.com/org/repo/pull/42 done"
    assert extract_github_pr_url(text) == "https://github.com/org/repo/pull/42"


def test_extract_github_pr_url_none():
    """PR URL이 없는 텍스트에서 None을 반환해야 한다."""
    from app.tasks.task_utils import extract_github_pr_url

    assert extract_github_pr_url("no pr here") is None
    assert extract_github_pr_url("") is None
    assert extract_github_pr_url(None) is None


def test_extract_pr_url_from_response_json():
    """JSON 형식의 prUrl 필드에서 PR URL을 추출해야 한다."""
    from app.tasks.task_utils import extract_pr_url_from_response

    text = '결과: "prUrl": "https://github.com/org/repo/pull/99"'
    assert extract_pr_url_from_response(text) == "https://github.com/org/repo/pull/99"


def test_extract_pr_url_from_response_tool_result():
    """도구 결과 JSON에서 PR URL을 추출해야 한다."""
    from app.tasks.task_utils import extract_pr_url_from_response

    tool_result = '{"prUrl": "https://github.com/org/repo/pull/55"}'
    assert extract_pr_url_from_response("", tool_result) == "https://github.com/org/repo/pull/55"


def test_prepare_env_for_sdk():
    """SDK 환경변수가 올바르게 설정되어야 한다."""
    from app.tasks.task_utils import prepare_env_for_sdk

    # 테스트용 값 설정
    os.environ["ANTHROPIC_API_KEY"] = ""
    os.environ["GITHUB_TOKEN"] = ""

    prepare_env_for_sdk(
        anthropic_api_key="test-key",
        github_token="test-token",
        github_repo="test/repo",
    )

    assert os.environ.get("ANTHROPIC_API_KEY") == "test-key"
    assert os.environ.get("GITHUB_TOKEN") == "test-token"
    assert os.environ.get("GITHUB_REPO") == "test/repo"

    # 정리
    for key in ["ANTHROPIC_API_KEY", "GITHUB_TOKEN", "GITHUB_REPO"]:
        os.environ.pop(key, None)


def test_acquire_dedupe_token_fs_fallback():
    """Redis 없이 파일시스템 폴백으로 중복방지가 동작해야 한다."""
    from app.tasks.task_utils import acquire_dedupe_token

    sig = "test:unique_signature_12345"
    lock_dir = f"/tmp/acf_dedupe/{sig}.lock"

    # 사전 정리
    if os.path.exists(lock_dir):
        shutil.rmtree(lock_dir, ignore_errors=True)

    # 첫 번째 호출: 획득 성공
    assert acquire_dedupe_token(sig, ttl_seconds=60) is True
    # 두 번째 호출: TTL 내이므로 스킵
    assert acquire_dedupe_token(sig, ttl_seconds=60) is False

    # 정리
    if os.path.exists(lock_dir):
        shutil.rmtree(lock_dir, ignore_errors=True)
