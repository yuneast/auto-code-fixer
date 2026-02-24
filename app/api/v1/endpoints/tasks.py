"""태스크 상태 조회 엔드포인트."""

import logging
from typing import Any, Dict

from fastapi import APIRouter

from app.core.celery_app import celery_app

logger = logging.getLogger(__name__)

router = APIRouter()


@router.get("/{task_id}")
async def get_task_status(task_id: str) -> Dict[str, Any]:
    """Celery 태스크의 실행 상태를 조회한다.

    상태값: PENDING, STARTED, SUCCESS, FAILURE, RETRY, REVOKED
    """
    try:
        result = celery_app.AsyncResult(task_id)

        response: Dict[str, Any] = {
            "task_id": task_id,
            "status": result.status,
        }

        if result.ready():
            if result.successful():
                response["result"] = result.result
            else:
                response["error"] = str(result.result)

        return response
    except Exception as e:
        logger.warning("태스크 상태 조회 실패 (task_id=%s): %s", task_id, e)
        return {
            "task_id": task_id,
            "status": "UNKNOWN",
            "message": "Backend unavailable",
        }
