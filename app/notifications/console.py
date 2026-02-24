"""콘솔 알림 플러그인.

기본 알림 백엔드로, 알림을 로그에 출력합니다.
외부 의존성이 없어 항상 사용 가능합니다.
"""

import logging

from app.notifications.base import BaseNotifier, NotificationPayload

logger = logging.getLogger(__name__)


class ConsoleNotifier(BaseNotifier):
    """표준 출력(로그)으로 알림을 전송하는 기본 백엔드."""

    async def send(self, payload: NotificationPayload) -> bool:
        """로그에 알림 메시지를 출력한다."""
        message = self.format_message(payload)
        logger.info("[알림] %s", message)
        return True

    def format_message(self, payload: NotificationPayload) -> str:
        """이벤트 타입에 따라 메시지를 포맷팅한다."""
        if payload.event_type == "autofix_success":
            return (
                f"PR 생성 완료: {payload.pr_url} "
                f"(레포: {payload.repo}, 브랜치: {payload.branch})"
            )
        elif payload.event_type == "autofix_failure":
            return (
                f"자동수정 실패 (레포: {payload.repo}): "
                f"{payload.error_summary}"
            )
        elif payload.event_type == "autofix_duplicate":
            return f"중복 에러 건너뜀 (태스크: {payload.task_id})"
        return f"이벤트: {payload.event_type} (태스크: {payload.task_id})"
