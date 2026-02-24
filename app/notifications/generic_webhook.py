"""범용 웹훅 알림 플러그인.

JSON 페이로드를 지정된 URL로 POST합니다.
선택적으로 HMAC-SHA256 서명 헤더를 포함할 수 있습니다.
"""

import hashlib
import hmac
import logging

import httpx

from app.notifications.base import BaseNotifier, NotificationPayload

logger = logging.getLogger(__name__)


class GenericWebhookNotifier(BaseNotifier):
    """범용 HTTP Webhook 기반 알림 백엔드."""

    def __init__(self, webhook_url: str, secret: str = ""):
        self.webhook_url = webhook_url
        self.secret = secret

    async def send(self, payload: NotificationPayload) -> bool:
        """웹훅 URL로 JSON 페이로드를 전송한다."""
        body = payload.model_dump_json()
        headers = {"Content-Type": "application/json"}

        # HMAC 서명이 설정된 경우 헤더에 추가
        if self.secret:
            sig = hmac.new(
                self.secret.encode(),
                body.encode(),
                hashlib.sha256,
            ).hexdigest()
            headers["X-Signature-256"] = f"sha256={sig}"

        try:
            async with httpx.AsyncClient(timeout=10) as client:
                resp = await client.post(
                    self.webhook_url,
                    content=body,
                    headers=headers,
                )
                return 200 <= resp.status_code < 300
        except Exception as e:
            logger.error("웹훅 알림 전송 실패: %s", e)
            return False

    def format_message(self, payload: NotificationPayload) -> str:
        """JSON 직렬화 형태로 메시지를 반환한다."""
        return payload.model_dump_json()
