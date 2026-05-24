# issueSync

issueSync receives GitLab issue webhooks from a source GitLab instance and mirrors them by creating corresponding issues on a target GitLab instance. The webhook receiver runs as an AWS Lambda function. Infrastructure is managed with Terraform.

## Architecture Overview

```
Source GitLab (VPC A)  -->  webhook  -->  AWS Lambda (FastAPI)  -->  Target GitLab API (VPC B)
```

- Two self-hosted GitLab servers, each in its own VPC, both in `eu-north-1`
- The source GitLab is configured with a webhook pointing to the Lambda function URL
- Lambda runs the FastAPI app and forwards the parsed issue to the target GitLab via its API

## Application — FastAPI

### Lambda Compatibility
The FastAPI app must be Lambda-compatible at all times:
- Use `Mangum` as the ASGI adapter so the Lambda handler wraps the FastAPI app
- The Lambda entry point is `handler = Mangum(app)`
- No long-lived connections or background threads — Lambda is stateless and ephemeral
- All configuration via environment variables (set in Lambda, not `.env`)
- Keep cold start time low: avoid heavy imports at module level

### Endpoints

#### `GET /healthyz`
Liveness probe. Returns 200 if the process is alive. No dependency checks.

#### `GET /readyz`
Readiness probe. Returns 200 only if required config is present and the target GitLab API is reachable. Returns 503 otherwise.

#### `POST /sync-issue`
Webhook receiver for GitLab issue events. Validates the payload, then creates a matching issue on the target GitLab instance via the GitLab API.

### Key Concepts

- **Source GitLab**: emits the webhook when an issue is created/updated
- **Target GitLab**: receives the mirrored issue via API
- The app is stateless — no database, no local storage
- All secrets come from environment variables

### Configuration (environment variables)

- `GITLAB_TARGET_URL` — base URL of the target GitLab instance
- `GITLAB_TARGET_TOKEN` — private token with API access on the target instance
- `GITLAB_TARGET_PROJECT_ID` — project ID on the target where issues are created
- `GITLAB_WEBHOOK_SECRET` — secret token to validate incoming webhooks from GitLab

---

## Infrastructure — Terraform

### Terraform Backend

- **S3 bucket**: `shayr-tfstate-bucket`
- **Region**: `eu-north-1`
- Use S3 backend with state locking

### AWS Region

All resources are deployed in `eu-north-1`.

### GitLab Servers

Two self-hosted GitLab EC2 instances, each in its own VPC:

- **VPC A** — hosts the source GitLab (webhook emitter)
- **VPC B** — hosts the target GitLab (issue receiver)
- VPCs are isolated — no peering between them
- Each instance has a security group that allows inbound traffic only on:
  - Port `80` (HTTP) — GitLab web and API traffic
  - Port `22` (SSH) — management access via SSH key only, no password auth
- No other inbound ports are open

### Lambda

- One Lambda function running the FastAPI app via Mangum
- Triggered by a Function URL (or API Gateway) — the URL is registered as the webhook endpoint in the source GitLab
- IAM role with least-privilege permissions
- Environment variables set directly on the Lambda function (not SSM, keep it simple)

### Subagents

This project uses two specialized subagents coordinated by the main Claude instance:
- **fastapi-developer** — owns all Python/FastAPI application code
- **terraform-developer** — owns all Terraform infrastructure code

The main Claude orchestrates sequencing and ensures both subagents' outputs are consistent with each other (e.g. Lambda env var names match what the app expects).
