# Timesheet Guard

Timesheet Guard checks one person's timesheet before submission. If two projects both claim the same half-hour, a manager looking only at project totals can overestimate effort, misallocate costs, or send inaccurate figures to billing. The audit shows the original claims, the time they cover, and the exact entries a reviewer should reconcile.

This portfolio demonstrates a **local Windows integration** of FastAPI and WSO2 API Manager 4.7.0 on Java 21. When organization creation blocked the project's planned Choreo trial, the integration moved to a local gateway. All demonstrated service addresses are on localhost.

```mermaid
flowchart LR
    P[Publisher] -->|Deploy API revision| G[WSO2 regular gateway]
    P -->|Publish API| D[Developer Portal]
    D -->|Subscribed application invokes API with OAuth2 token| G
    G -->|Forward authorized request| F[FastAPI on loopback]
    F -->|Validate entries and calculate totals| R[Audit report]
    R --> G
```

## What an audit tells you

The supplied example records Backend from 09:00 to 10:30 and Testing from 10:00 to 11:00. These claims sum to **150 submitted minutes**. Their union is **120 unique minutes**. The report identifies entries 1 and 2 and sets `ready_for_review` to `false`. Each project retains its claim to the disputed half-hour. [Sample request](sample.json) · [Counting rules and trade-offs](docs/engineering-decisions.md)

Send 1–100 entries with a date, project and two local minute-resolution times. An end must follow its start on the same date. Adjacent intervals may touch. A day above 480 unique minutes receives an advisory overtime warning. Exactly 480 minutes is within the default threshold. A caller can set `daily_threshold_minutes` from 1 to 1,440. This lets legitimate overtime proceed to review.

| Backend route | Result |
| --- | --- |
| `GET /` | Service information |
| `GET /health` | HTTP 200 and `{"status":"ok"}` |
| `POST /audit` | HTTP 200 with totals, overlap pairs and warnings, or HTTP 422 for invalid input |
| `GET /docs`, `GET /openapi.json` | Interactive backend documentation and generated contract |

## Run on Windows

In PowerShell, start in the directory containing `app.py`. For a fresh checkout with Python 3.12 installed, create an environment using the first three commands. In the original workspace, use `$python = '..\.venv\Scripts\python.exe'` to select the existing environment instead.

```powershell
py -3.12 -m venv .venv
$python = '.\.venv\Scripts\python.exe'
& $python -m pip install -r requirements-dev.txt
& $python -m pytest -q -p no:cacheprovider
& $python -m uvicorn app:app --host 127.0.0.1 --port 8080
```

In a second terminal in the same directory, run the sample directly.

```powershell
curl.exe -q -fsS http://127.0.0.1:8080/health
curl.exe -q -fsS -H "Content-Type: application/json" --data-binary "@sample.json" http://127.0.0.1:8080/audit
```

## Run through WSO2

Import the bundled OpenAPI file in Publisher, set the backend endpoint, enable OAuth2 and subscription validation, deploy a revision to the Default regular gateway, and publish the API. In Developer Portal, subscribe DefaultApplication under Unlimited and use its OAuth2 authorization in the API Console. The gateway checks access before forwarding the request to FastAPI. [Windows integration walkthrough](docs/wso2-integration.md) · [OpenAPI definition](openapi/timesheet-guard.json)

| Check | Result | Evidence |
| --- | --- | --- |
| Authenticated gateway `POST /timesheet-guard/1.0.0/audit` | HTTP 200, 150 submitted, 120 unique, one overlap, review flag false | Earlier manual Developer Portal demonstration. [Response screenshot](evidence/03-successful-audit.png) |
| Credential-free gateway `GET /timesheet-guard/1.0.0/health` | HTTP 401, WSO2 code `900902`, `Missing Credentials` | Independently repeated during release review |
| Direct backend health and sample audit | Both HTTP 200. Sample totals and overlap matched expectations | Independently repeated against the running service |
| Automated backend suite | 25 passed, one Starlette/AnyIO test-client deprecation warning | Repeated in the existing Python 3.15.2 environment. `pip check` passed |
| Generated batches | 500 matched a separate per-minute reference | Earlier implementation check, separate from pytest |

## Security and scope

FastAPI trusts callers that can reach it. Keep the backend inaccessible to untrusted clients in a production architecture or clients could bypass the gateway. Local default credentials, self-signed certificates and curl's `-k` TLS bypass are development conveniences only. Use synthetic data, restrict backend ingress, replace default credentials and verify TLS certificates before considering a shared environment. [Component boundaries](docs/architecture.md)

The prototype covers one person's same-day entries in a single request. It does not persist data or calculate payroll. Future work includes a trusted organization-wide overtime policy and defining midnight and daylight-saving semantics before supporting overnight work. The Dockerfile is provided for local experimentation. Container execution and cloud deployment remain unverified.

## Demonstrate and credit

Use the timed walkthrough to show a published API, a subscription, an authenticated audit and a missing-credentials rejection in about four minutes. [Video demonstration guide](docs/demo-guide.md)

The starter was AI-assisted. OpenAI Codex contributed implementation changes, tests, documentation and release checks. The Windows WSO2 setup, subscription and authenticated Developer Portal demonstration were performed manually by the project author.
