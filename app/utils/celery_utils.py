"""Celery 태스크 디스패치 유틸리티.

브로커 연결 초기화 중 태스크 발행 실패를 방지하기 위한
재시도 로직을 제공합니다.
"""

import logging
from time import sleep
from typing import Any, Dict, List, Optional

logger = logging.getLogger(__name__)


def dispatch_with_retry(
    task,
    *,
    args: Optional[List] = None,
    kwargs: Optional[Dict[str, Any]] = None,
    max_retries: int = 5,
    base_delay: float = 0.2,
):
    """Celery 태스크를 백오프 재시도와 함께 발행한다.

    브로커 연결이 아직 준비되지 않은 초기 상태에서의
    발행 실패를 방지합니다.
    """
    try:
        from kombu.exceptions import OperationalError
    except ImportError:
        OperationalError = Exception

    args = args or []
    kwargs = kwargs or {}

    for attempt in range(max_retries):
        try:
            result = task.apply_async(args=args, kwargs=kwargs)
            if attempt > 0:
                logger.info("태스크 %s 발행 성공 (%d회 시도)", task.name, attempt + 1)
            return result
        except OperationalError as exc:
            if attempt < max_retries - 1:
                delay = base_delay * (attempt + 1)
                logger.warning(
                    "태스크 %s 발행 실패 (%d/%d), %ss 후 재시도: %s",
                    task.name, attempt + 1, max_retries, delay, exc,
                )
                sleep(delay)

    # 마지막 시도: 예외 전파
    logger.error("태스크 %s 발행 실패 (%d회 시도 후)", task.name, max_retries)
    return task.apply_async(args=args, kwargs=kwargs)
