"""auto-code-fixer FastAPI 애플리케이션.

에러 로그를 수신하여 Claude Code SDK로 자동 수정 후 GitHub PR을 생성하는 서비스입니다.
"""

import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.api.v1.router import api_router
from app.core.config import settings
from app.core.logging import (
    prevent_duplicate_uvicorn_logs,
    setup_logging,
)

logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """앱 시작/종료 시 실행되는 라이프사이클 매니저."""
    setup_logging(level="DEBUG" if settings.ENV == "dev" else "INFO")
    prevent_duplicate_uvicorn_logs()
    logger.info("auto-code-fixer 시작 (env=%s)", settings.ENV)

    # Celery 워커 연결 확인
    try:
        from app.core.celery_app import celery_app

        inspector = celery_app.control.inspect(timeout=3)
        active = inspector.active()
        if active:
            logger.info("Celery 워커 연결 확인: %d개 워커", len(active))
        else:
            logger.warning("Celery 워커가 감지되지 않음 (태스크 큐잉은 가능)")
    except Exception as e:
        logger.warning("Celery 연결 확인 실패: %s", e)

    yield

    logger.info("auto-code-fixer 종료")


app = FastAPI(
    title="auto-code-fixer",
    description="Automated code fixing via Claude Code SDK - receive errors, create PRs",
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc",
    lifespan=lifespan,
)

# CORS 설정
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# 전역 예외 핸들러
@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    """처리되지 않은 예외를 500 응답으로 변환한다."""
    logger.error("처리되지 않은 예외: %s", exc, exc_info=True)
    return JSONResponse(
        status_code=500,
        content={"detail": "Internal server error"},
    )


# 루트 엔드포인트
@app.get("/")
async def root():
    """서비스 정보를 반환한다."""
    return {
        "service": "auto-code-fixer",
        "version": "1.0.0",
        "description": "Automated code fixing via Claude Code SDK",
        "docs": "/docs",
    }


# API v1 라우터 등록
app.include_router(api_router, prefix="/api/v1")
