# Component boundaries

| Component | Responsibility in this prototype |
| --- | --- |
| Publisher, HTTPS 9443 | Imports the backend contract, configures security and the upstream, deploys a revision, and manages publication |
| Developer Portal, HTTPS 9443 | Lists the published API, associates subscriptions with applications, and provides the API Console |
| Regular gateway, HTTPS 8243 | Receives versioned requests, enforces OAuth2 and subscription policy, and forwards accepted requests |
| FastAPI with Uvicorn, HTTP 8080 | Validates a batch, identifies overlaps and returns minute totals and warnings in one response |

## Follow one request

A Developer Portal user invokes `POST /timesheet-guard/1.0.0/audit` using DefaultApplication. The gateway evaluates the bearer token and subscription, resolves the configured endpoint and forwards `POST /audit` to the loopback backend. FastAPI validates dates and intervals, then audits all entries in memory. The gateway returns the backend result to the client. The OpenAPI snapshot describes the backend operations. Gateway security, subscriptions and the external version belong to the WSO2 configuration.

## Interpret the responses

- **401 from the gateway** with code `900902` means the request lacked credentials. It gives no information about backend health. Probe port 8080 directly from the trusted host to check the process.
- **422 from FastAPI** identifies an invalid request. For example, a shift ending at its start has zero duration.
- **200 with overlap issues** means the request was valid and the service found conflicting entries. A person can use the 1-based indices to correct the submitted batch.

Binding the backend to loopback limits access to the host. A production topology would need private routing and ingress controls that allow the gateway to reach FastAPI while preventing untrusted direct callers. Use trusted TLS, managed credentials, appropriate rate and body-size limits, and avoid logging request bodies or authorization headers. The demonstrated deployment used a single Windows host. A container's loopback address identifies that container.
