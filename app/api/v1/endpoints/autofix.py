"""자동수정 트리거 엔드포인트.

에러 로그를 받아 Claude Code SDK 자동수정 태스크를 큐에 등록합니다.
"""

import logging

from fastapi import APIRouter

from app.models.schemas import AutofixRequest, AutofixResponse
from app.tasks.autofix_tasks import trigger_autofix

logger = logging.getLogger(__name__)

router = APIRouter()


@router.post("/trigger", response_model=AutofixResponse)
async def autofix_trigger(request: AutofixRequest):
    """에러 로그를 받아 자동수정 태스크를 큐에 등록한다.

    반환된 task_id로 /api/v1/tasks/{task_id}에서 상태를 조회할 수 있습니다.
    """
    # 옵션이 있으면 kwargs로 전달, 없으면 Celery 태스크 내에서 설정값 사용
    kwargs = {"error_log": request.error_log}
    if request.repo:
        kwargs["repo"] = request.repo
    if request.target_branch:
        kwargs["target_branch"] = request.target_branch
    if request.callback_url:
        kwargs["callback_url"] = request.callback_url

    # Celery 태스크 등록
    if request.repo or request.target_branch or request.callback_url:
        result = trigger_autofix.apply_async(kwargs=kwargs)
    else:
        result = trigger_autofix.delay(request.error_log)

    logger.info("[API] 자동수정 태스크 등록: task_id=%s", result.id)

    return AutofixResponse(
        task_id=result.id,
        status="queued",
        message="Autofix task dispatched successfully",
    )
