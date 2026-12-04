# Reproduce the local WSO2 integration

Use the all-in-one WSO2 API Manager **4.7.0** Windows distribution and a **JDK 21** installation. Extract the distribution outside the repository. Keep FastAPI running on the same Windows host at `http://127.0.0.1:8080` as described in the [README](../README.md). Allow the local process to finish starting before opening the portals. [WSO2 release and installation notes](https://github.com/wso2/product-apim/releases/tag/v4.7.0)

## 1. Start the gateway and portals

In a separate PowerShell window, enter the installed paths when prompted. The JDK directory contains `bin\java.exe` and the extracted WSO2 directory contains `bin\api-manager.bat`.

```powershell
$env:JAVA_HOME = Read-Host 'JDK 21 installation directory'
$env:Path = "$env:JAVA_HOME\bin;$env:Path"
& "$env:JAVA_HOME\bin\java.exe" -version
$apimDir = Read-Host 'Extracted WSO2 API Manager 4.7.0 directory'
Set-Location (Join-Path $apimDir 'bin')
.\api-manager.bat --run
```

Use the existing local administrative account to sign in to Publisher. Keep account details, keys and gateway configuration outside the repository.

## 2. Import the backend contract

Open `https://localhost:9443/publisher`. Choose to create a REST API from an OpenAPI definition and upload `openapi/timesheet-guard.json` from the project. It contains the same OpenAPI 3.1.0 document served by FastAPI. If regenerating after a model change, run this in the project directory with the backend active.

```powershell
curl.exe -q -fsS http://127.0.0.1:8080/openapi.json -o openapi/timesheet-guard.json
```

Apply these settings in the creation and configuration screens. The backend's OpenAPI info version is `0.2.0`. Select the published gateway version explicitly during creation.

| Setting | Value |
| --- | --- |
| Name | `TimesheetGuard` |
| Context | `/timesheet-guard` |
| API version | `1.0.0` |
| Production HTTP endpoint | `http://127.0.0.1:8080` |
| Security | OAuth2 enabled, subscription validation enabled, health and audit resources secured |
| Business plan available for subscription | Unlimited |

Use the backend base URL without the gateway context or an operation suffix. With both processes on the same host, the gateway appends the resource path when forwarding.

## 3. Deploy, publish and subscribe

1. In Publisher, save the API configuration. Under deployments, create a revision and deploy it to the **Regular gateway** in the **Default** environment. A deployed revision puts the saved routes and policies into service.
2. In the API lifecycle, **Publish** the API. Open `https://localhost:9443/devportal`, sign in and locate **TimesheetGuard 1.0.0**. Publication makes it discoverable to consumers.
3. Open Subscriptions and subscribe **DefaultApplication** to **Unlimited**. Confirm the subscription is active. The plan controls the subscription policy. OAuth2 is still required.
4. Select the subscribed application in the API Console. If necessary, generate its **Production OAuth2 application keys** in the application's key-management view, then obtain a fresh access token for that application using the portal's OAuth2 flow. Use the console's authorization control with that token. Keep the key and authorization views off camera. Use a production token with the configured production backend.

## 4. Exercise both outcomes

From the project directory, load the public sample into the clipboard.

```powershell
Get-Content -Raw .\sample.json | Set-Clipboard
```

In the authorized API Console choose `POST /audit`, enable **Try it out**, paste the sample as the JSON body and execute. The request URL should be `https://localhost:8243/timesheet-guard/1.0.0/audit`. Look at the response section. The manual demonstration returned HTTP 200. For the repository sample, the corresponding response excerpt is:

```json
{
  "submitted_minutes": 150,
  "unique_minutes": 120,
  "issues": [{"type": "overlap", "entries": [1, 2], "day": "2026-12-03"}],
  "ready_for_review": false
}
```

The original screenshot uses a different date and project label with the same durations and overlap. HTTP 200 means the audit completed. The review flag describes its finding. [Original gateway response](../evidence/03-successful-audit.png)

In PowerShell, make a separate request without an authorization header. Putting `-q` first disables curl's startup configuration. The local-only `-k` accepts the development listener's self-signed certificate.

```powershell
curl.exe -q --noproxy "*" -ksS -w "\nHTTP %{http_code}\n" https://localhost:8243/timesheet-guard/1.0.0/health
```

Expected status is HTTP 401. The relevant response fields are `{"code":"900902","message":"Missing Credentials"}`. If Windows curl reports a Schannel handshake error before receiving HTTP, the development environment's HTTPX client offers the same credential-free check. From the original inner project directory:

```powershell
..\.venv\Scripts\python.exe -c "import httpx; c=httpx.Client(verify=False,trust_env=False); r=c.get('https://localhost:8243/timesheet-guard/1.0.0/health'); print(r.status_code,r.json()['code'],r.json()['message']); c.close()"
```

For a connection failure, check whether the relevant process owns its listener. For a gateway routing failure, check the deployed revision's backend URL and reproduce the sample directly on port 8080. For denied authorized access, check the selected application's subscription, token validity and key environment inside the portal.
