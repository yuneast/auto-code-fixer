# auto-code-fixer

> Automatically fix code errors using Claude AI and create GitHub Pull Requests.

[![CI](https://github.com/yuneast/auto-code-fixer/actions/workflows/ci.yml/badge.svg)](https://github.com/yuneast/auto-code-fixer/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)
[![Python 3.11+](https://img.shields.io/badge/python-3.11+-blue.svg)](https://www.python.org)

## How It Works

```
Error detected → API receives error log → Claude Code SDK analyzes & fixes → GitHub PR created → Notification sent
```

```mermaid
flowchart LR
    A[Monitoring System] -->|POST /api/v1/autofix/trigger| B[auto-code-fixer API]
    B -->|Queue| C[Celery Worker]
    C -->|Run| D[Claude Code SDK]
    D -->|Clone & Fix| E[GitHub Repository]
    E -->|Create PR| F[Pull Request]
    C -->|Notify| G[Slack / Discord / Teams / Webhook]
```

1. Your monitoring/alerting system detects an error
2. It sends the error log to auto-code-fixer's API
3. Claude Code SDK clones the repo and analyzes the error
4. A minimal fix is applied and a PR is created
5. You get notified via Slack/Discord/Teams/webhook

## Quick Start

### Prerequisites

- Docker & Docker Compose
- [Anthropic API key](https://console.anthropic.com/)
- [GitHub Personal Access Token](https://github.com/settings/tokens) (with `repo` scope)

### Setup

```bash
# 1. Clone
git clone https://github.com/yuneast/auto-code-fixer.git
cd auto-code-fixer

# 2. Configure
cp config/.env.example .env
# Edit .env with your API keys and settings

# 3. Run
docker compose -f docker/docker-compose.yml up -d

# 4. Verify
curl http://localhost:8000/api/v1/health/
```

### Local Development (without Docker)

```bash
# Create virtual environment
python -m venv .venv
source .venv/bin/activate

# Install dependencies
pip install -r requirements.txt

# Start Redis (required)
docker run -d -p 6379:6379 redis:7-alpine

# Terminal 1: Start API server
uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload

# Terminal 2: Start Celery worker
celery -A app.core.celery_app worker --loglevel=info

# Terminal 3: (Optional) Start Flower monitoring
celery -A app.core.celery_app flower --port=5555
```

## API Reference

### POST /api/v1/autofix/trigger

Trigger an automatic code fix.

**Request:**
```json
{
  "error_log": "TypeError: Cannot read property 'map' of undefined\n    at UserList.render (src/components/UserList.tsx:42)",
  "repo": "my-org/my-app",
  "target_branch": "main",
  "callback_url": "https://example.com/webhook"
}
```

Only `error_log` is required. Other fields override settings from `.env`.

**Response:**
```json
{
  "task_id": "a1b2c3d4-e5f6-7890-abcd-ef1234567890",
  "status": "queued",
  "message": "Autofix task dispatched successfully"
}
```

### GET /api/v1/tasks/{task_id}

Check task status.

**Response:**
```json
{
  "task_id": "a1b2c3d4-e5f6-7890-abcd-ef1234567890",
  "status": "SUCCESS",
  "result": {
    "status": "success",
    "prUrl": "https://github.com/my-org/my-app/pull/123"
  }
}
```

### GET /api/v1/health/

Health check. Returns `{"status": "ok"}`.

### GET /api/v1/health/detailed

Detailed health check with component status (API, Redis, Celery).

## Notification Plugins

Configure via `NOTIFICATION_BACKEND` in `.env`:

| Backend | Config |
|---------|--------|
| `console` | Default. Logs to stdout. |
| `slack` | Set `NOTIFICATION_WEBHOOK_URL` to Slack Incoming Webhook URL |
| `discord` | Set `NOTIFICATION_WEBHOOK_URL` to Discord Webhook URL |
| `teams` | Set `NOTIFICATION_WEBHOOK_URL` to Teams Incoming Webhook URL |
| `webhook` | Set `NOTIFICATION_WEBHOOK_URL` to any URL. Optionally set `NOTIFICATION_WEBHOOK_SECRET` for HMAC signing |

## Integration Examples

### Sentry Webhook
Configure a Sentry webhook to POST to `/api/v1/autofix/trigger` with the error details.

### Datadog
Use a Datadog webhook integration to forward alerts.

### CloudWatch Alarm → SNS → Lambda
Set up a Lambda function that receives SNS notifications from CloudWatch alarms and forwards to auto-code-fixer.

### Custom Script
```bash
curl -X POST http://localhost:8000/api/v1/autofix/trigger \
  -H "Content-Type: application/json" \
  -d '{"error_log": "your error log here"}'
```

## Configuration Reference

See [config/.env.example](config/.env.example) for all available settings with descriptions.

## Architecture

```
auto-code-fixer/
├── app/
│   ├── main.py              # FastAPI application
│   ├── api/v1/endpoints/    # API endpoints (autofix, health, tasks)
│   ├── core/                # Config, Celery, logging
│   ├── notifications/       # Plugin system (Slack, Discord, Teams, webhook)
│   ├── tasks/               # Celery tasks (autofix, dedup, workspace)
│   ├── services/            # Error parser
│   └── models/              # Pydantic schemas
├── docker/                  # Docker & Compose files
├── config/                  # Environment config example
└── tests/                   # pytest test suite
```

## License

[MIT](LICENSE)
