"""태스크 유틸리티 모듈.

중복방지(dedupe), 임시 작업 디렉토리, PR URL 추출 등
자동수정 태스크에서 사용하는 공통 유틸리티를 제공합니다.
"""

import hashlib
import json
import logging
import os
import re
import shutil
import tempfile
import time
from typing import Any, Dict, List, Optional

from app.core.config import settings

logger = logging.getLogger(__name__)


# ---- SDK 환경변수 설정 ----

def prepare_env_for_sdk(
    anthropic_api_key: str = "",
    github_token: str = "",
    github_repo: str = "",
) -> None:
    """Claude Code SDK 실행에 필요한 환경변수를 설정한다.

    Anthropic API 직접 연동 방식을 사용합니다 (Bedrock 아님).
    """
    os.environ["ANTHROPIC_API_KEY"] = anthropic_api_key or settings.ANTHROPIC_API_KEY
    os.environ["GITHUB_TOKEN"] = github_token or settings.GITHUB_TOKEN
    os.environ["GITHUB_REPO"] = github_repo or settings.GITHUB_REPO


# ---- 텍스트 정규화 및 시그니처 ----

def _normalize_text_for_signature(text: str) -> str:
    """시그니처 생성을 위해 로그 텍스트를 정규화한다.

    타임스탬프, IP, UUID, 변동성 JSON 필드를 제거/마스킹하여
    같은 의미의 에러가 동일 해시를 갖도록 처리합니다.
    """
    if not text:
        return ""

    t = str(text).lower()

    # ISO 타임스탬프 제거: [2025-09-04T12:52:34.112092+09:00]
    t = re.sub(r"\[\d{4}-\d{2}-\d{2}t[^\]]+\]", "", t)
    # 날짜 패턴 제거: 2025-09-04 12:52:34
    t = re.sub(r"\b\d{4}-\d{2}-\d{2}\s+\d{2}:\d{2}(:\d{2})?\b", "", t)

    # UUID 제거
    t = re.sub(r"\b[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}\b", "", t)
    t = re.sub(r'"request_id"\s*:\s*"[^"]+"', '"request_id":""', t)

    # IP 주소 제거
    t = re.sub(r"\b\d{1,3}(?:\.\d{1,3}){3}\b", "", t)

    # 변동성 JSON 필드 마스킹
    volatile_fields = [
        "domain", "hostip", "clientip", "loginid", "agent",
        "url", "email", "phone", "pr_url",
    ]
    for f in volatile_fields:
        t = re.sub(rf'"{f}"\s*:\s*"[^"]*"', f'"{f}":""', t)

    # SQL 문자열 마스킹
    t = re.sub(r"'[^']*'", "''", t)
    # 숫자 마스킹
    t = re.sub(r"\b\d+\b", "0", t)

    # 공백 정리
    t = re.sub(r"\s+", " ", t).strip()
    return t


def compute_error_signature(text: str, scope: str) -> str:
    """에러 텍스트의 안정적인 시그니처를 계산한다.

    반환 형식: "{scope}:{sha1_digest}"
    """
    base = _normalize_text_for_signature(text)
    digest = hashlib.sha1(base.encode("utf-8")).hexdigest()
    sig = f"{scope}:{digest}"
    logger.debug("[dedupe] scope=%s digest=%s", scope, digest)
    return sig


# ---- 중복방지 (Dedupe) ----

def _get_redis_client():
    """Redis 클라이언트를 생성한다. 실패 시 None 반환."""
    try:
        from redis import Redis
        return Redis(
            host=settings.REDIS_HOST,
            port=settings.REDIS_PORT,
            db=settings.REDIS_DB,
            password=settings.REDIS_PASSWORD or None,
            socket_timeout=1.5,
            socket_connect_timeout=1.5,
            decode_responses=True,
        )
    except Exception:
        return None


def acquire_dedupe_token(signature: str, ttl_seconds: int) -> bool:
    """중복 처리 방지 토큰을 획득한다.

    - True: 처리 진행 허용 (락 획득 성공)
    - False: 최근 처리됨, 스킵

    Redis NX+EX를 우선 사용하고, 실패 시 /tmp 기반 파일시스템 폴백을 사용합니다.
    """
    # 1) Redis 시도
    try:
        r = _get_redis_client()
        if r is not None:
            key = f"acf:dedupe:{signature}"
            ok = r.set(name=key, value="1", nx=True, ex=ttl_seconds)
            result = bool(ok)
            logger.debug("[dedupe] redis key=%s acquired=%s", key, result)
            return result
    except Exception:
        logger.debug("[dedupe] redis 실패; 파일시스템 폴백")

    # 2) 파일시스템 폴백: mkdir 원자적 락 + TTL
    base_dir = "/tmp/acf_dedupe"
    try:
        os.makedirs(base_dir, exist_ok=True)
    except Exception:
        return True  # 마지막 수단: 락 없이 진행

    lock_dir = os.path.join(base_dir, f"{signature}.lock")
    now = time.time()

    try:
        os.mkdir(lock_dir)
        logger.debug("[dedupe] fs key=%s acquired=True", lock_dir)
        return True
    except FileExistsError:
        try:
            age = now - os.path.getmtime(lock_dir)
            if age >= ttl_seconds:
                # TTL 만료: 제거 후 재시도
                shutil.rmtree(lock_dir, ignore_errors=True)
                try:
                    os.mkdir(lock_dir)
                    return True
                except Exception:
                    return False
            return False  # TTL 내
        except Exception:
            return False
    except Exception:
        return True  # 알 수 없는 오류: 안전하게 진행


# ---- 임시 작업 디렉토리 ----

def make_temp_workdir(prefix: str = "work_") -> str:
    """/tmp 하위에 고유한 임시 작업 디렉토리를 생성하고 경로를 반환한다."""
    return tempfile.mkdtemp(prefix=f"acf_{prefix}", dir="/tmp")


def cleanup_workdir(path: Optional[str]) -> None:
    """임시 작업 디렉토리를 삭제한다. /tmp 범위 내에서만 동작합니다."""
    if not path:
        return
    try:
        abs_path = os.path.abspath(path)
        if abs_path.startswith("/tmp/"):
            shutil.rmtree(abs_path, ignore_errors=True)
            logger.debug("[workdir] 삭제: %s", abs_path)
    except Exception:
        pass


# ---- PR URL 추출 ----

def extract_github_pr_url(text: str) -> Optional[str]:
    """텍스트에서 GitHub PR URL을 추출한다."""
    if not text:
        return None
    m = re.search(r"https?://github\.com/[^\s\"']+/pull/\d+", text)
    return m.group(0) if m else None


def _extract_json_fields(text: str, fields: List[str]) -> Dict[str, Optional[str]]:
    """텍스트에서 JSON 형식의 필드를 추출한다."""
    results: Dict[str, Optional[str]] = {f: None for f in fields}
    if not text:
        return results

    for field in fields:
        m = re.search(rf'"{field}":\s*"([^"]+)"', text, re.IGNORECASE)
        if m:
            results[field] = m.group(1)

    return results


def _extract_json_from_tool_result(content: str) -> Optional[Dict[str, Any]]:
    """도구 실행 결과에서 JSON 객체를 추출한다."""
    if not content:
        return None
    try:
        data = json.loads(content)
        if isinstance(data, dict):
            return data
    except (json.JSONDecodeError, Exception):
        pass
    return None


def extract_pr_url_from_response(
    block_text: str = "",
    tool_result: Optional[str] = None,
) -> Optional[str]:
    """Claude SDK 응답에서 PR URL을 추출한다.

    텍스트 블록의 JSON 필드와 도구 결과에서 순차적으로 검색합니다.
    """
    pr_url = None

    # 텍스트 블록에서 추출
    if block_text:
        fields = _extract_json_fields(block_text, ["prUrl", "url"])
        pr_url = fields.get("prUrl") or fields.get("url")
        if not pr_url:
            pr_url = extract_github_pr_url(block_text)

    # 도구 결과에서 추출
    if not pr_url and tool_result:
        json_data = _extract_json_from_tool_result(tool_result)
        if json_data:
            pr_url = json_data.get("prUrl") or json_data.get("url")

    return pr_url
