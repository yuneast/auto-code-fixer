"""Celery 애플리케이션 설정.

Redis를 브로커/백엔드로 사용하며, autofix 태스크만 등록합니다.
"""

import logging

from celery import Celery
from kombu import Exchange, Queue

from app.core.config import get_redis_url

REDIS_URL = get_redis_url()

celery_app = Celery(
    "auto_code_fixer",
    broker=REDIS_URL,
    backend=REDIS_URL,
    include=["app.tasks.autofix_tasks"],
)

celery_app.conf.update(
    task_serializer="json",
    accept_content=["json"],
    result_serializer="json",
    timezone="UTC",
    enable_utc=True,
    # 기본 큐 설정
    task_default_queue="celery",
    task_default_exchange="celery",
    task_default_routing_key="celery",
    task_queues=(
        Queue("celery", Exchange("celery"), routing_key="celery"),
    ),
    task_create_missing_queues=True,
    # 브로커 연결 재시도 설정
    broker_connection_retry_on_startup=True,
    broker_connection_max_retries=100,
    broker_heartbeat=30,
    broker_pool_limit=None,
    task_publish_retry=True,
    task_publish_retry_policy={
        "max_retries": 5,
        "interval_start": 0.2,
        "interval_step": 0.2,
        "interval_max": 1.0,
    },
    # Celery 로깅 위임 (중복 핸들러 방지)
    worker_hijack_root_logger=True,
    worker_redirect_stdouts=True,
    worker_redirect_stdouts_level="INFO",
)

_logger = logging.getLogger(__name__)
try:
    _logger.info("[Celery] 브로커: %s | 기본 큐: %s", REDIS_URL, celery_app.conf.task_default_queue)
except Exception:
    pass
