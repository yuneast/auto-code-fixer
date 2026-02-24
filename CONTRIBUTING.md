# Contributing to auto-code-fixer

Thank you for your interest in contributing!

## Development Setup

```bash
# 레포 클론
git clone https://github.com/yuneast/auto-code-fixer.git
cd auto-code-fixer

# 가상환경 생성
python -m venv .venv
source .venv/bin/activate

# 의존성 설치
pip install -r requirements.txt

# 테스트 실행
pytest tests/ -v
```

## Commit Convention

[Conventional Commits](https://www.conventionalcommits.org/) 사용:

- `feat:` 새로운 기능
- `fix:` 버그 수정
- `refactor:` 리팩토링 (기능 변경 없음)
- `test:` 테스트 추가/수정
- `docs:` 문서 작업
- `chore:` 빌드/설정 변경

## Pull Request

1. Fork 후 feature 브랜치 생성
2. 변경사항 커밋 (Conventional Commits)
3. 테스트 추가 및 전체 테스트 통과 확인
4. PR 생성

## Code Style

- Python 3.11+
- ruff를 사용한 린팅
- 주석은 한국어로 작성
