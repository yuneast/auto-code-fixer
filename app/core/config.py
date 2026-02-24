"""애플리케이션 설정 모듈.

모든 설정은 환경변수 또는 .env 파일에서 로드됩니다.
"""

import os
from typing import Literal

from pydantic import ConfigDict
from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    # 실행 환경
    ENV: Literal["dev", "prod"] = "dev"

    # API 서버
    API_HOST: str = "0.0.0.0"
    API_PORT: int = 8000

    # Redis (Celery 브로커 + 중복방지)
    REDIS_HOST: str = "localhost"
    REDIS_PORT: int = 6379
    REDIS_DB: int = 0
    REDIS_PASSWORD: str = ""

    # GitHub (필수)
    GITHUB_TOKEN: str = ""
    GITHUB_REPO: str = ""  # owner/repo 형식
    GITHUB_DEFAULT_BRANCH: str = "main"  # PR 타겟 브랜치

    # Anthropic API (필수)
    ANTHROPIC_API_KEY: str = ""

    # Claude Code SDK
    CLAUDE_SDK_PERMISSION_MODE: str = "acceptEdits"
    CLAUDE_SDK_ALLOWED_TOOLS: str = "Read,Write,Grep,Bash,Edit,MultiEdit"
    CLAUDE_SDK_SYSTEM_PROMPT: str = (
        "You are a senior engineer. Apply minimal, safe fixes. "
        "Write changes directly to files. Avoid unnecessary refactors."
    )

    # Git 커밋 사용자 정보
    GIT_USER_NAME: str = "auto-code-fixer"
    GIT_USER_EMAIL: str = "auto-code-fixer@users.noreply.github.com"

    # 중복방지 TTL (초)
    DEDUP_TTL_SECONDS: int = 60

    # 알림 플러그인
    NOTIFICATION_BACKEND: str = "console"  # console|slack|discord|teams|webhook
    NOTIFICATION_WEBHOOK_URL: str = ""
    NOTIFICATION_WEBHOOK_SECRET: str = ""  # generic webhook용 HMAC 시크릿

    # Autofix 커스터마이징
    AUTOFIX_BRANCH_PREFIX: str = "autofix"  # autofix/YYYY-MM-DD-설명 형태
    AUTOFIX_PROMPT_TEMPLATE: str = ""  # 커스텀 프롬프트 파일 경로 (비어있으면 기본 프롬프트)

    model_config = ConfigDict(
        extra="ignore",
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=True,
    )


# 전역 설정 인스턴스
settings = Settings()


def get_redis_url(s: "Settings | None" = None) -> str:
    """Redis 연결 URL을 생성한다."""
    if s is None:
        s = settings
    auth = f":{s.REDIS_PASSWORD}@" if s.REDIS_PASSWORD else ""
    return f"redis://{auth}{s.REDIS_HOST}:{s.REDIS_PORT}/{s.REDIS_DB}"
