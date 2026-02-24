"""자동수정 Celery 태스크.

에러 로그를 받아 Claude Code SDK로 자동 수정 후 GitHub PR을 생성합니다.
"""

import asyncio
import logging
import os
import re
from typing import Any, Dict, Optional

from app.core.celery_app import celery_app
from app.core.config import settings
from app.tasks.task_utils import (
    acquire_dedupe_token,
    cleanup_workdir,
    compute_error_signature,
    extract_pr_url_from_response,
    make_temp_workdir,
    prepare_env_for_sdk,
)

logger = logging.getLogger(__name__)

# Claude Code SDK 임포트 (설치되어 있지 않으면 None)
try:
    from claude_code_sdk import ClaudeCodeOptions, query
    logger.debug("[SDK] Claude Code SDK 임포트 성공")
except Exception as e:
    logger.debug("[SDK] Claude Code SDK 임포트 실패: %s", e)
    query = None
    ClaudeCodeOptions = None


def _build_autofix_prompt(
    repo: str,
    target_branch: str,
    error_log: str,
    branch_prefix: str,
) -> str:
    """자동수정 프롬프트를 생성한다.

    커스텀 프롬프트 템플릿이 설정되어 있으면 해당 파일을 사용하고,
    없으면 기본 프롬프트를 반환합니다.
    """
    # 커스텀 프롬프트 템플릿 파일이 있으면 로드
    if settings.AUTOFIX_PROMPT_TEMPLATE:
        try:
            with open(settings.AUTOFIX_PROMPT_TEMPLATE, "r") as f:
                template = f.read()
            return template.format(
                repo=repo,
                target_branch=target_branch,
                error_log=error_log,
                branch_prefix=branch_prefix,
            )
        except Exception as e:
            logger.warning("[SDK] 커스텀 프롬프트 로드 실패, 기본 프롬프트 사용: %s", e)

    return f"""You are tasked with fixing a code error in a GitHub repository.

[Repository]
- Repo: {repo}
- Clone: git clone https://x-access-token:$GITHUB_TOKEN@github.com/{repo}.git
- Target branch: {target_branch}

[Instructions]
1. Clone the repository
2. Checkout the target branch: {target_branch}
3. Analyze the error log below and identify the root cause
4. Create a new branch: {branch_prefix}/$(date +%Y-%m-%d)-short-description
5. Apply the minimal, safe fix — do not refactor unrelated code
6. Commit with a clear message describing the fix
7. Push the branch
8. Create a Pull Request targeting {target_branch} using the GitHub API
   (gh CLI is not available, use curl with $GITHUB_TOKEN)
9. Output the PR URL

[Error Log]
{error_log}

[Output Format]
After creating the PR, output exactly:
"prUrl": "<the PR URL>"
"""


async def _run_autofix_sdk(prompt: str, cwd: str) -> Optional[str]:
    """Claude Code SDK를 실행하고 PR URL을 추출한다."""
    if query is None:
        return None

    options = ClaudeCodeOptions(
        cwd=cwd,
        allowed_tools=[
            t.strip()
            for t in settings.CLAUDE_SDK_ALLOWED_TOOLS.split(",")
            if t.strip()
        ],
        permission_mode=settings.CLAUDE_SDK_PERMISSION_MODE,
        system_prompt=settings.CLAUDE_SDK_SYSTEM_PROMPT,
    )

    pr_url: Optional[str] = None
    msg_count = 0

    # SDK 실행 및 응답 스트리밍
    async for message in query(prompt=prompt, options=options):
        msg_count += 1

        if not hasattr(message, "content"):
            continue

        for block in message.content:
            if hasattr(block, "text"):
                block_text = str(block.text)
                pr_url_found = extract_pr_url_from_response(block_text)
                if pr_url_found:
                    pr_url = pr_url_found
                    logger.info("[SDK] PR URL 발견: %s", pr_url)

            elif hasattr(block, "content"):
                block_content = str(block.content)
                pr_url_found = extract_pr_url_from_response("", block_content)
                if pr_url_found:
                    pr_url = pr_url_found
                    logger.info("[SDK] 도구 결과에서 PR URL 발견: %s", pr_url)

    logger.info("[SDK] 처리 완료: 메시지 %d개", msg_count)
    return pr_url


def _send_notification(
    result: Dict[str, Any],
    repo: str,
    task_id: str = "",
) -> None:
    """알림 플러그인을 통해 결과를 전송한다."""
    try:
        from app.notifications.base import NotificationPayload
        from app.notifications.manager import get_notification_manager

        pr_url = result.get("prUrl")
        pr_number = None
        if pr_url:
            m = re.search(r"/pull/(\d+)", pr_url)
            pr_number = int(m.group(1)) if m else None

        payload = NotificationPayload(
            event_type="autofix_success" if pr_url else "autofix_failure",
            pr_url=pr_url,
            pr_number=pr_number,
            repo=repo,
            branch=result.get("branch", ""),
            error_summary=result.get("error", ""),
            fix_summary=result.get("summary", "Auto-fix applied"),
            task_id=task_id,
        )

        manager = get_notification_manager()
        asyncio.run(manager.notify(payload))
        logger.info("[SDK] 알림 전송 완료")
    except Exception as e:
        logger.error("[SDK] 알림 전송 실패: %s", e, exc_info=True)


def _send_callback(callback_url: str, result: Dict[str, Any]) -> None:
    """완료 콜백 URL로 결과를 POST한다."""
    if not callback_url:
        return
    try:
        import httpx
        httpx.post(callback_url, json=result, timeout=10)
        logger.info("[SDK] 콜백 전송 완료: %s", callback_url)
    except Exception as e:
        logger.error("[SDK] 콜백 전송 실패: %s", e)


@celery_app.task(bind=True, max_retries=3)
def trigger_autofix(
    self,
    error_log: str,
    repo: Optional[str] = None,
    target_branch: Optional[str] = None,
    callback_url: Optional[str] = None,
) -> Dict[str, Any]:
    """에러 로그를 받아 Claude Code SDK로 자동 수정 후 PR을 생성한다.

    Args:
        error_log: 에러 로그/스택트레이스
        repo: GitHub 레포 (owner/repo). None이면 설정값 사용
        target_branch: PR 타겟 브랜치. None이면 설정값 사용
        callback_url: 완료 시 결과를 POST할 URL (선택)

    Returns:
        {"status": "success|duplicate|error|not_configured", ...}
    """
    repo = repo or settings.GITHUB_REPO
    target_branch = target_branch or settings.GITHUB_DEFAULT_BRANCH
    task_id = self.request.id or ""

    try:
        # 1. 중복방지 확인
        try:
            sig = compute_error_signature(error_log or "", scope="autofix")
            ttl = settings.DEDUP_TTL_SECONDS
            if not acquire_dedupe_token(sig, ttl_seconds=ttl):
                logger.info("[SDK] 중복 에러 스킵 (sig=%s)", sig)
                return {"status": "duplicate", "skipped": True, "signature": sig}
        except Exception as e:
            logger.warning("[SDK] 중복방지 확인 실패 (계속 진행): %s", e)

        # 2. SDK 사용 가능 확인
        if query is None:
            return {"status": "not_configured", "message": "claude-code-sdk not available"}

        # 3. 필수 설정 확인
        if not settings.GITHUB_TOKEN or not repo:
            return {"status": "not_configured", "message": "GITHUB_TOKEN or GITHUB_REPO missing"}

        if not settings.ANTHROPIC_API_KEY:
            return {"status": "not_configured", "message": "ANTHROPIC_API_KEY missing"}

        # 4. 환경변수 설정
        prepare_env_for_sdk()

        # 5. 프롬프트 생성
        prompt = _build_autofix_prompt(
            repo=repo,
            target_branch=target_branch,
            error_log=error_log,
            branch_prefix=settings.AUTOFIX_BRANCH_PREFIX,
        )

        # 6. 임시 작업 디렉토리에서 SDK 실행
        workdir: Optional[str] = None
        try:
            workdir = make_temp_workdir(prefix="autofix_")
            logger.info("[SDK] 자동수정 시작 (cwd=%s, repo=%s)", workdir, repo)
            pr_url = asyncio.run(_run_autofix_sdk(prompt, cwd=workdir))
            logger.info("[SDK] 완료, PR URL: %s", pr_url or "없음")
        finally:
            cleanup_workdir(workdir)

        result: Dict[str, Any] = {
            "status": "success",
            "prUrl": pr_url if pr_url and str(pr_url).lower() != "none" else None,
        }

        # 7. 알림 전송
        _send_notification(result, repo, task_id)

        # 8. 콜백 전송
        _send_callback(callback_url or "", result)

        return result

    except Exception as e:
        logger.error("[SDK] trigger_autofix 오류: %s", e, exc_info=True)
        if self.request.retries < self.max_retries:
            raise self.retry(exc=e, countdown=60)
        return {"status": "error", "error": str(e)}
