"""Pydantic 요청/응답 모델."""

from typing import Optional

from pydantic import BaseModel, Field


class AutofixRequest(BaseModel):
    """자동수정 트리거 요청."""

    error_log: str = Field(..., description="에러 로그/스택트레이스")
    repo: Optional[str] = Field(None, description="GitHub 레포 (owner/repo). 미입력 시 설정값 사용")
    target_branch: Optional[str] = Field(None, description="PR 타겟 브랜치. 미입력 시 설정값 사용")
    callback_url: Optional[str] = Field(None, description="완료 시 결과를 POST할 URL")


class AutofixResponse(BaseModel):
    """자동수정 트리거 응답."""

    task_id: str
    status: str  # "queued" | "duplicate"
    message: str
