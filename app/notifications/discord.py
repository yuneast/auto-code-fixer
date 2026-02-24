"""Discord 알림 플러그인.

Discord Webhook을 사용하여 Embed 형식으로 알림을 전송합니다.
"""

import logging
from typing import Any, Dict

import httpx

from app.notifications.base import BaseNotifier, NotificationPayload

logger = logging.getLogger(__name__)


class DiscordNotifier(BaseNotifier):
    """Discord Webhook 기반 알림 백엔드."""

    def __init__(self, webhook_url: str):
        self.webhook_url = webhook_url

    async def send(self, payload: NotificationPayload) -> bool:
        """Discord 웹훅으로 Embed 메시지를 전송한다."""
        embed = self._build_embed(payload)
        try:
            async with httpx.AsyncClient(timeout=10) as client:
                resp = await client.post(
                    self.webhook_url,
                    json={"embeds": [embed]},
                )
                return resp.status_code in (200, 204)
        except Exception as e:
            logger.error("Discord 알림 전송 실패: %s", e)
            return False

    def format_message(self, payload: NotificationPayload) -> str:
        """텍스트 형식으로 메시지를 포맷팅한다."""
        if payload.event_type == "autofix_success":
            return f"PR 생성 완료: {payload.pr_url} ({payload.repo})"
        elif payload.event_type == "autofix_failure":
            return f"자동수정 실패 ({payload.repo}): {payload.error_summary}"
        return f"이벤트: {payload.event_type}"

    def _build_embed(self, payload: NotificationPayload) -> Dict[str, Any]:
        """Discord Embed 객체를 생성한다."""
        if payload.event_type == "autofix_success":
            return {
                "title": "Auto-fix PR 생성 완료",
                "color": 3066993,  # 녹색
                "fields": [
                    {"name": "레포", "value": payload.repo, "inline": True},
                    {"name": "PR", "value": f"[#{payload.pr_number}]({payload.pr_url})", "inline": True},
                    {"name": "브랜치", "value": f"`{payload.branch}`", "inline": False},
                    {"name": "수정 내용", "value": payload.fix_summary or "-", "inline": False},
                ],
            }
        elif payload.event_type == "autofix_failure":
            return {
                "title": "Auto-fix 실패",
                "color": 15158332,  # 빨간색
                "fields": [
                    {"name": "레포", "value": payload.repo, "inline": True},
                    {"name": "에러", "value": payload.error_summary or "-", "inline": False},
                ],
            }
        return {
            "title": f"이벤트: {payload.event_type}",
            "color": 3447003,  # 파란색
        }
