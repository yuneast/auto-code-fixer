"""헬스체크 엔드포인트."""

from fastapi import APIRouter

router = APIRouter()


@router.get("/")
async def health_check():
    """기본 헬스체크. 서비스 정상 여부를 반환한다."""
    return {"status": "ok"}


@router.get("/detailed")
async def health_detailed():
    """상세 헬스체크. 각 컴포넌트의 상태를 확인한다."""
    components = {"api": "ok"}

    # Redis 연결 확인
    try:
        from redis import Redis
        from app.core.config import settings

        r = Redis(
            host=settings.REDIS_HOST,
            port=settings.REDIS_PORT,
            db=settings.REDIS_DB,
            password=settings.REDIS_PASSWORD or None,
            socket_timeout=2,
            socket_connect_timeout=2,
        )
        r.ping()
        components["redis"] = "ok"
    except Exception:
        components["redis"] = "unavailable"

    # Celery 워커 확인
    try:
        from app.core.celery_app import celery_app

        inspector = celery_app.control.inspect(timeout=2)
        active = inspector.active()
        components["celery"] = "ok" if active else "no_workers"
    except Exception:
        components["celery"] = "unavailable"

    overall = "ok" if all(v == "ok" for v in components.values()) else "degraded"

    return {
        "status": overall,
        "components": components,
    }
