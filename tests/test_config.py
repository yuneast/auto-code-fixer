"""app.core.config 모듈 테스트."""

import os
import pytest


def test_settings_loads_defaults():
    """환경변수 없이 기본값으로 Settings가 로드되어야 한다."""
    env_vars_to_clear = [
        "GITHUB_TOKEN", "GITHUB_REPO", "ANTHROPIC_API_KEY",
        "REDIS_HOST", "REDIS_PORT", "REDIS_DB", "REDIS_PASSWORD",
    ]
    saved = {}
    for var in env_vars_to_clear:
        if var in os.environ:
            saved[var] = os.environ.pop(var)

    try:
        from app.core.config import Settings
        s = Settings()

        assert s.ENV == "dev"
        assert s.API_HOST == "0.0.0.0"
        assert s.API_PORT == 8000
        assert s.REDIS_HOST == "localhost"
        assert s.REDIS_PORT == 6379
        assert s.REDIS_DB == 0
        assert s.REDIS_PASSWORD == ""
        assert s.GITHUB_TOKEN == ""
        assert s.GITHUB_REPO == ""
        assert s.GITHUB_DEFAULT_BRANCH == "main"
        assert s.ANTHROPIC_API_KEY == ""
        assert s.NOTIFICATION_BACKEND == "console"
        assert s.AUTOFIX_BRANCH_PREFIX == "autofix"
        assert s.DEDUP_TTL_SECONDS == 60
    finally:
        os.environ.update(saved)


def test_get_redis_url_without_password():
    """비밀번호 없는 Redis URL에는 인증 세그먼트가 포함되지 않아야 한다."""
    from app.core.config import get_redis_url, Settings

    s = Settings(REDIS_HOST="localhost", REDIS_PORT=6379, REDIS_DB=0, REDIS_PASSWORD="")
    url = get_redis_url(s)
    assert url == "redis://localhost:6379/0"


def test_get_redis_url_with_password():
    """비밀번호가 있는 Redis URL에는 :password@ 세그먼트가 포함되어야 한다."""
    from app.core.config import get_redis_url, Settings

    s = Settings(REDIS_HOST="myhost", REDIS_PORT=6380, REDIS_DB=2, REDIS_PASSWORD="secret")
    url = get_redis_url(s)
    assert url == "redis://:secret@myhost:6380/2"
