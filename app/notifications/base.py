"""알림 플러그인 기본 인터페이스.

모든 알림 백엔드는 BaseNotifier를 상속하여 send()와 format_message()를 구현해야 합니다.
"""

from abc import ABC, abstractmethod
from typing import Optional

from pydantic import BaseModel


class NotificationPayload(BaseModel):
    """알림 전송에 사용되는 표준 페이로드."""

    event_type: str = ""  # "autofix_success" | "autofix_failure" | "autofix_duplicate"
    pr_url: Optional[str] = None
    pr_number: Optional[int] = None
    repo: str = ""
    branch: str = ""
    error_summary: str = ""
    fix_summary: str = ""
    task_id: str = ""


class BaseNotifier(ABC):
    """알림 백엔드 추상 클래스."""

    @abstractmethod
    async def send(self, payload: NotificationPayload) -> bool:
        """알림을 전송한다. 성공 시 True 반환."""
        ...

    @abstractmethod
    def format_message(self, payload: NotificationPayload) -> str:
        """페이로드를 메시지 문자열로 포맷팅한다."""
        ...
