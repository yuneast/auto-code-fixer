"""로깅 유틸리티.

루트 로거 초기화, 중복 핸들러 방지, uvicorn/celery 로그 정리를 제공합니다.
"""

import logging
import sys
from typing import Optional


def setup_logging(
    level: str = "DEBUG",
    fmt: Optional[str] = None,
) -> None:
    """기본 로깅을 1회 초기화한다.

    - 루트 핸들러를 초기화하여 중복 출력 방지
    - 콘솔(Stream) 핸들러만 연결
    """
    if fmt is None:
        fmt = "%(asctime)s - %(name)s - %(levelname)s - %(message)s"

    root = logging.getLogger()
    # 기존 핸들러 모두 제거 (중복 방지)
    for h in list(root.handlers):
        root.removeHandler(h)

    logging.basicConfig(
        level=getattr(logging, level.upper()),
        format=fmt,
        handlers=[logging.StreamHandler(sys.stdout)],
        force=True,
    )


def _dedupe_handlers(logger: logging.Logger) -> None:
    """동일 타입/스트림 핸들러가 중복 연결된 경우 제거한다."""
    seen: set = set()
    unique = []
    for h in logger.handlers:
        key = (type(h), getattr(h, "stream", None))
        if key not in seen:
            unique.append(h)
            seen.add(key)
    logger.handlers = unique


def prevent_duplicate_uvicorn_logs() -> None:
    """uvicorn 로그(access/error)의 중복 출력을 방지한다."""
    for name in ("uvicorn.access", "uvicorn.error"):
        lg = logging.getLogger(name)
        _dedupe_handlers(lg)
        lg.propagate = False


def prevent_duplicate_celery_logs() -> None:
    """Celery 관련 로거의 중복 출력을 방지한다."""
    for name in ("celery", "celery.app.trace", "celery.redirected", "kombu"):
        lg = logging.getLogger(name)
        _dedupe_handlers(lg)
        lg.propagate = False


def get_logger(name: str) -> logging.Logger:
    """이름으로 로거 인스턴스를 반환한다."""
    return logging.getLogger(name)
