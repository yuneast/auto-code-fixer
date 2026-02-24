"""API v1 라우터.

모든 v1 엔드포인트를 하나의 라우터로 조합합니다.
"""

from fastapi import APIRouter

from app.api.v1.endpoints import autofix, health, tasks

api_router = APIRouter()

api_router.include_router(health.router, prefix="/health", tags=["Health"])
api_router.include_router(autofix.router, prefix="/autofix", tags=["Autofix"])
api_router.include_router(tasks.router, prefix="/tasks", tags=["Tasks"])
