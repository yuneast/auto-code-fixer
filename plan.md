# auto-code-fixer 구현 체크리스트

> TDD 방식: 테스트 하나 작성 → 통과시키기 → 구조 개선 → 전체 테스트 실행
> 커밋 컨벤션: Conventional Commits (feat:, fix:, refactor:, docs:, chore:, test:)

## Phase 0: 프로젝트 초기화
- [ ] 새 GitHub 레포지토리 생성 (yundongjun/auto-code-fixer)
- [ ] git init + 기본 파일 (.gitignore, LICENSE, pyproject.toml, requirements.txt)
- [ ] 초기 커밋 + 푸시

## Phase 1: Core 모듈
- [ ] app/core/config.py - 간소화된 설정
- [ ] tests/test_config.py - 설정 로드 테스트
- [ ] app/core/celery_app.py - Celery 설정
- [ ] app/core/logging.py - 로깅 설정

## Phase 2: 알림 플러그인 시스템
- [ ] app/notifications/base.py - 추상 인터페이스 + NotificationPayload
- [ ] app/notifications/console.py - 콘솔 알림
- [ ] tests/test_notification_plugins.py - 콘솔 알림 테스트
- [ ] app/notifications/slack.py - Slack 웹훅
- [ ] app/notifications/discord.py - Discord 웹훅
- [ ] app/notifications/teams.py - Teams 웹훅
- [ ] app/notifications/generic_webhook.py - 범용 웹훅
- [ ] app/notifications/manager.py - 팩토리 + 라우팅
- [ ] tests/test_notification_plugins.py 에 manager 테스트 추가

## Phase 3: Tasks
- [ ] app/tasks/task_utils.py - 중복방지, 임시작업공간, PR URL 추출
- [ ] tests/test_task_utils.py - task_utils 테스트
- [ ] app/tasks/autofix_tasks.py - 핵심 자동수정 태스크
- [ ] app/services/error_parser.py - 에러 패턴 감지
- [ ] app/utils/celery_utils.py - Celery 디스패치 헬퍼

## Phase 4: API 엔드포인트
- [ ] app/models/schemas.py - Pydantic 모델
- [ ] app/api/v1/endpoints/health.py - 헬스체크
- [ ] app/api/v1/endpoints/autofix.py - 자동수정 트리거
- [ ] app/api/v1/endpoints/tasks.py - 태스크 상태
- [ ] app/api/v1/router.py - 라우터
- [ ] app/main.py - FastAPI 엔트리포인트
- [ ] tests/test_autofix_endpoint.py - API 테스트

## Phase 5: Docker
- [ ] docker/Dockerfile - API 컨테이너
- [ ] docker/Dockerfile.celery - Celery 워커
- [ ] docker/docker-compose.yml - 기본 구성
- [ ] docker/docker-compose.dev.yml - 개발 오버라이드

## Phase 6: 설정 & 문서
- [ ] config/.env.example - 문서화된 예시 설정
- [ ] README.md - 오픈소스 README
- [ ] CONTRIBUTING.md
- [ ] CLAUDE.md - 프로젝트 가이드
- [ ] .github/workflows/ci.yml - GitHub Actions CI

## Phase 7: 최종 검증
- [ ] 전체 테스트 통과 확인
- [ ] Docker 빌드 확인
- [ ] GitHub 푸시 + 레포 공개 설정
