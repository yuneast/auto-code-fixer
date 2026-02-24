"""Slack 알림 플러그인.

Slack Incoming Webhook을 사용하여 알림을 전송합니다.
별도 SDK 없이 HTTP POST만으로 동작합니다.
"""

import logging

import httpx

from app.notifications.base import BaseNotifier, NotificationPayload

logger = logging.getLogger(__name__)


class SlackNotifier(BaseNotifier):
    """Slack Incoming Webhook 기반 알림 백엔드."""

    def __init__(self, webhook_url: str):
        self.webhook_url = webhook_url

    async def send(self, payload: NotificationPayload) -> bool:
        """Slack 웹훅으로 메시지를 전송한다."""
        message = self.format_message(payload)
        try:
            async with httpx.AsyncClient(timeout=10) as client:
                resp = await client.post(
                    self.webhook_url,
                    json={"text": message},
                )
                return resp.status_code == 200
        except Exception as e:
            logger.error("Slack 알림 전송 실패: %s", e)
            return False

    def format_message(self, payload: NotificationPayload) -> str:
        """Slack mrkdwn 형식으로 메시지를 포맷팅한다."""
        if payload.event_type == "autofix_success":
            return (
                f":white_check_mark: *Auto-fix PR 생성 완료*\n"
                f"*레포:* {payload.repo}\n"
                f"*PR:* <{payload.pr_url}|#{payload.pr_number}>\n"
                f"*브랜치:* `{payload.branch}`\n"
                f"*수정 내용:* {payload.fix_summary}"
            )
        elif payload.event_type == "autofix_failure":
            return (
                f":x: *Auto-fix 실패*\n"
                f"*레포:* {payload.repo}\n"
                f"*에러:* {payload.error_summary}"
            )
        return f":information_source: 이벤트: {payload.event_type}"
