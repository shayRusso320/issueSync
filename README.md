# issueSync

A serverless GitLab webhook receiver that mirrors issues from a source GitLab project to a target GitLab project in real time.

Built entirely with [Claude Code](https://claude.ai/code) as a personal learning project — from architecture design to infrastructure provisioning to debugging production errors, all driven through AI-assisted development.

---

## How It Works

```
Source GitLab ──── webhook ────▶ API Gateway ──────▶ Lambda (FastAPI)
                  (HMAC signed)   (rate limiting)
                                                           │
                                                           ▼
                                                  Target GitLab API
                                                  (creates mirrored issue)
```

When an issue is created or updated on the source GitLab project, GitLab sends a signed webhook to the API Gateway endpoint. The Lambda function verifies the HMAC-SHA256 signature, parses the issue payload, and creates a corresponding issue on the target GitLab project via the GitLab REST API.

---

## Stack

| Layer | Technology |
|---|---|
| Runtime | Python 3.12 |
| Web framework | [FastAPI](https://fastapi.tiangolo.com/) |
| Lambda adapter | [Mangum](https://mangum.fazeelxt.com/) |
| Data validation | [Pydantic v2](https://docs.pydantic.dev/latest/) |
| HTTP client | [httpx](https://www.python-httpx.org/) |
| Compute | AWS Lambda |
| API layer | AWS API Gateway HTTP API |
| Dependencies | AWS Lambda Layer |
| Infrastructure | [Terraform](https://www.terraform.io/) |
| State backend | AWS S3 (with native locking) |
| Region | `eu-north-1` |

---

## Project Structure

```
issueSync/
├── lambda/
│   └── app/
│       ├── main.py              # FastAPI app + Mangum handler
│       ├── config.py            # Pydantic settings (env vars)
│       ├── dependencies.py      # FastAPI dependency injection
│       ├── routers/
│       │   ├── health.py        # GET /healthyz, GET /readyz
│       │   └── sync.py          # POST /sync-issue (webhook handler)
│       ├── schemas/
│       │   └── gitlab.py        # Pydantic models for GitLab payloads
│       └── services/
│           └── gitlab.py        # Target GitLab API client
├── infra/
│   ├── main.tf                  # Terraform backend + provider config
│   ├── lambda.tf                # Lambda function + layer + IAM
│   ├── api_gateway.tf           # HTTP API + routes + throttling
│   ├── variables.tf
│   └── outputs.tf               # Webhook URL output
└── tests/
    ├── conftest.py              # Fixtures + HMAC test helpers
    └── routers/
        ├── test_health.py
        └── test_sync.py
```

---

## Endpoints

| Method | Path | Description |
|---|---|---|
| `GET` | `/healthyz` | Liveness probe — returns 200 if process is alive |
| `GET` | `/readyz` | Readiness probe — checks target GitLab is reachable |
| `POST` | `/sync-issue` | Webhook receiver — mirrors GitLab issue to target project |

---

## Security

Webhook requests are authenticated using [GitLab signing tokens](https://docs.gitlab.com/ee/user/project/integrations/webhooks/#signing-tokens):

- GitLab signs each request with an HMAC-SHA256 digest using a shared secret
- The signature is carried in the `webhook-signature` header (`v1,<base64>`)
- The Lambda verifies the signature before processing any payload
- The secret never travels over the wire — only the signature does

API Gateway provides an additional layer of rate limiting (5 req/s sustained, 10 burst) to cap runaway invocations.

---

## Configuration

All configuration is passed via Lambda environment variables:

| Variable | Description |
|---|---|
| `GITLAB_TARGET_URL` | Base URL of the target GitLab instance (e.g. `https://gitlab.com`) |
| `GITLAB_TARGET_TOKEN` | Private token with API access on the target instance |
| `GITLAB_TARGET_PROJECT_ID` | Numeric project ID on the target where issues are created |
| `GITLAB_SIGNING_SECRET` | `whsec_`-prefixed base64 signing secret from GitLab webhook config |

See `infra/terraform.tfvars.example` for the full template.

---

## Deploy

### Prerequisites
- Terraform >= 1.10
- Python 3.12
- AWS credentials configured (`~/.aws/credentials` or env vars)
- An S3 bucket for Terraform state

### 1. Install Lambda layer dependencies (Linux-compatible wheels)

```bash
pip install fastapi pydantic-settings httpx mangum \
  --platform manylinux2014_x86_64 \
  --target lambda/layer/python \
  --python-version 3.12 \
  --only-binary=:all:
```

### 2. Configure variables

```bash
cp infra/terraform.tfvars.example infra/terraform.tfvars
# edit terraform.tfvars with your values
```

### 3. Apply infrastructure

```bash
cd infra
terraform init
terraform apply
```

Terraform outputs the webhook URL:

```
webhook_url = "https://<id>.execute-api.eu-north-1.amazonaws.com/sync-issue"
```

### 4. Register the webhook in GitLab

In your source GitLab project → **Settings → Webhooks**:
- URL: the `webhook_url` output from Terraform
- Trigger: **Issues events**
- Enable **Signing token** and copy the generated secret into `GITLAB_SIGNING_SECRET` in your `terraform.tfvars`, then re-apply

---

## Local Development

```bash
# Install dev dependencies
pip install -r requirements.txt

# Set environment variables
cp lambda/app/.env.example lambda/app/.env
# edit .env

# Run locally
uvicorn app.main:app --reload --app-dir lambda

# Run tests
pytest
```

---

## Built with Claude Code

This project was built end-to-end using [Claude Code](https://claude.ai/code), Anthropic's agentic coding tool. The development workflow made use of several advanced Claude Code features:

### Subagents

Two specialized subagents coordinated development across the stack simultaneously:

- **`fastapi-developer`** — owned all Python/FastAPI application code: router structure, Pydantic v2 schemas, HMAC signature verification, async httpx calls, and pytest test coverage
- **`terraform-engineer`** — owned all Terraform infrastructure: Lambda function and layer, API Gateway HTTP API with throttling, IAM roles, S3 state backend with native locking

The main Claude instance orchestrated sequencing and kept both agents consistent with each other (e.g. Lambda env var names matching what the app expects).

### Skills

Both subagent configurations were packaged as reusable `.skill` files (`fastapi-developer.skill`, `terraform-engineer.skill`) — installable via Claude Code's Customize → Skills panel and portable across any future project.

### What Claude Code handled

- Full architecture design and technology selection
- FastAPI app scaffolding with Pydantic v2, dependency injection, and async patterns
- GitLab webhook HMAC-SHA256 verification from the [official GitLab docs](https://docs.gitlab.com/ee/user/project/integrations/webhooks/#signing-tokens)
- Terraform infrastructure from scratch — Lambda, layers, API Gateway, IAM
- Debugging production Lambda errors via CloudWatch Logs (AWS CLI)
- Fixing cross-platform dependency issues (Windows → Linux wheel targeting)
- Fixing Lambda zip structure to preserve Python package paths
- Security architecture decisions (HMAC vs WAF vs API Gateway rate limiting)
- Git setup and this README
