"""알림 매니저.

설정에 따라 적절한 알림 백엔드를 생성하고 알림을 라우팅합니다.
"""

import logging

from app.notifications.base import BaseNotifier, NotificationPayload
from app.notifications.console import ConsoleNotifier
from app.notifications.discord import DiscordNotifier
from app.notifications.generic_webhook import GenericWebhookNotifier
from app.notifications.slack import SlackNotifier
from app.notifications.teams import TeamsNotifier

logger = logging.getLogger(__name__)


class NotificationManager:
    """알림 백엔드 팩토리 및 라우터."""

    def __init__(
        self,
        backend: str = "console",
        webhook_url: str = "",
        webhook_secret: str = "",
    ):
        self._notifier = self._create_notifier(backend, webhook_url, webhook_secret)

    def _create_notifier(
        self,
        backend: str,
        webhook_url: str,
        webhook_secret: str,
    ) -> BaseNotifier:
        """설정에 따라 알림 백엔드 인스턴스를 생성한다."""
        backend = backend.lower()

        if backend == "slack":
            return SlackNotifier(webhook_url=webhook_url)
        elif backend == "discord":
            return DiscordNotifier(webhook_url=webhook_url)
        elif backend == "teams":
            return TeamsNotifier(webhook_url=webhook_url)
        elif backend == "webhook":
            return GenericWebhookNotifier(
                webhook_url=webhook_url,
                secret=webhook_secret,
            )
        else:
            # 기본값: 콘솔
            return ConsoleNotifier()

    async def notify(self, payload: NotificationPayload) -> bool:
        """설정된 백엔드로 알림을 전송한다."""
        try:
            return await self._notifier.send(payload)
        except Exception as e:
            logger.error("알림 전송 실패: %s", e)
            return False


def get_notification_manager() -> NotificationManager:
    """설정에서 NotificationManager 인스턴스를 생성한다."""
    from app.core.config import settings

    return NotificationManager(
        backend=settings.NOTIFICATION_BACKEND,
        webhook_url=settings.NOTIFICATION_WEBHOOK_URL,
        webhook_secret=settings.NOTIFICATION_WEBHOOK_SECRET,
    )
