"""Microsoft Teams 알림 플러그인.

Teams Incoming Webhook을 사용하여 MessageCard 형식으로 알림을 전송합니다.
"""

import logging
from typing import Any, Dict

import httpx

from app.notifications.base import BaseNotifier, NotificationPayload

logger = logging.getLogger(__name__)


class TeamsNotifier(BaseNotifier):
    """Microsoft Teams Webhook 기반 알림 백엔드."""

    def __init__(self, webhook_url: str):
        self.webhook_url = webhook_url

    async def send(self, payload: NotificationPayload) -> bool:
        """Teams 웹훅으로 MessageCard를 전송한다."""
        card = self._build_card(payload)
        try:
            async with httpx.AsyncClient(timeout=10) as client:
                resp = await client.post(self.webhook_url, json=card)
                return resp.status_code == 200
        except Exception as e:
            logger.error("Teams 알림 전송 실패: %s", e)
            return False

    def format_message(self, payload: NotificationPayload) -> str:
        """텍스트 형식으로 메시지를 포맷팅한다."""
        if payload.event_type == "autofix_success":
            return f"PR 생성 완료: {payload.pr_url} ({payload.repo})"
        elif payload.event_type == "autofix_failure":
            return f"자동수정 실패 ({payload.repo}): {payload.error_summary}"
        return f"이벤트: {payload.event_type}"

    def _build_card(self, payload: NotificationPayload) -> Dict[str, Any]:
        """Teams MessageCard 객체를 생성한다."""
        if payload.event_type == "autofix_success":
            return {
                "@type": "MessageCard",
                "themeColor": "00C853",
                "summary": "Auto-fix PR 생성 완료",
                "sections": [{
                    "activityTitle": "Auto-fix PR 생성 완료",
                    "facts": [
                        {"name": "레포", "value": payload.repo},
                        {"name": "PR", "value": f"[#{payload.pr_number}]({payload.pr_url})"},
                        {"name": "브랜치", "value": payload.branch},
                        {"name": "수정 내용", "value": payload.fix_summary or "-"},
                    ],
                }],
            }
        elif payload.event_type == "autofix_failure":
            return {
                "@type": "MessageCard",
                "themeColor": "FF1744",
                "summary": "Auto-fix 실패",
                "sections": [{
                    "activityTitle": "Auto-fix 실패",
                    "facts": [
                        {"name": "레포", "value": payload.repo},
                        {"name": "에러", "value": payload.error_summary or "-"},
                    ],
                }],
            }
        return {
            "@type": "MessageCard",
            "summary": f"이벤트: {payload.event_type}",
            "sections": [{"activityTitle": payload.event_type}],
        }
