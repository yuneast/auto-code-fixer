"""알림 플러그인 시스템 테스트."""

import asyncio

import pytest


def test_notification_payload_creation():
    """NotificationPayload가 올바르게 생성되어야 한다."""
    from app.notifications.base import NotificationPayload

    payload = NotificationPayload(
        event_type="autofix_success",
        pr_url="https://github.com/org/repo/pull/42",
        pr_number=42,
        repo="org/repo",
        branch="autofix/2025-01-01-fix-null",
        error_summary="NullPointerException at line 10",
        fix_summary="null 체크 추가",
        task_id="abc-123",
    )
    assert payload.event_type == "autofix_success"
    assert payload.pr_number == 42


def test_console_notifier_send():
    """ConsoleNotifier는 항상 True를 반환하고 로그에 기록해야 한다."""
    from app.notifications.console import ConsoleNotifier
    from app.notifications.base import NotificationPayload

    notifier = ConsoleNotifier()
    payload = NotificationPayload(
        event_type="autofix_success",
        pr_url="https://github.com/org/repo/pull/1",
        repo="org/repo",
        task_id="test-1",
    )
    result = asyncio.new_event_loop().run_until_complete(notifier.send(payload))
    assert result is True


def test_console_notifier_format_success():
    """성공 이벤트의 메시지에 PR URL이 포함되어야 한다."""
    from app.notifications.console import ConsoleNotifier
    from app.notifications.base import NotificationPayload

    notifier = ConsoleNotifier()
    payload = NotificationPayload(
        event_type="autofix_success",
        pr_url="https://github.com/org/repo/pull/5",
        repo="org/repo",
        task_id="test-2",
    )
    msg = notifier.format_message(payload)
    assert "https://github.com/org/repo/pull/5" in msg


def test_console_notifier_format_failure():
    """실패 이벤트의 메시지에 에러 요약이 포함되어야 한다."""
    from app.notifications.console import ConsoleNotifier
    from app.notifications.base import NotificationPayload

    notifier = ConsoleNotifier()
    payload = NotificationPayload(
        event_type="autofix_failure",
        error_summary="SDK timeout",
        repo="org/repo",
        task_id="test-3",
    )
    msg = notifier.format_message(payload)
    assert "SDK timeout" in msg


def test_notification_manager_default_console():
    """기본 NOTIFICATION_BACKEND=console일 때 ConsoleNotifier를 사용해야 한다."""
    from app.notifications.manager import NotificationManager
    from app.notifications.console import ConsoleNotifier

    manager = NotificationManager(backend="console")
    assert isinstance(manager._notifier, ConsoleNotifier)


def test_notification_manager_notify_success():
    """NotificationManager.notify()가 성공적으로 동작해야 한다."""
    from app.notifications.manager import NotificationManager
    from app.notifications.base import NotificationPayload

    manager = NotificationManager(backend="console")
    payload = NotificationPayload(
        event_type="autofix_success",
        pr_url="https://github.com/org/repo/pull/99",
        repo="org/repo",
        task_id="test-4",
    )
    result = asyncio.new_event_loop().run_until_complete(manager.notify(payload))
    assert result is True
