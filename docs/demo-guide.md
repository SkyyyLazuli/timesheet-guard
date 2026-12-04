# Four-minute demonstration

Start FastAPI and WSO2 before recording. Open Publisher and Developer Portal on the local API, select the subscribed application, and authorize the console off camera. Frame the recording around the API name, subscription status and response. Keep account menus, browser tabs, authentication fields, generated curl commands and terminal prompts with personal paths outside the frame. [Setup and sample commands](wso2-integration.md)

| Time | Show | Explain |
| --- | --- | --- |
| 0:00–0:35 | The two entries in `sample.json` | “Two projects claim the same half-hour. Their totals add up to 150 minutes, although only 120 minutes elapsed.” |
| 0:35–1:10 | The README diagram and the published TimesheetGuard API | “FastAPI owns the calculation. WSO2 imports its contract and gives consumers a versioned gateway endpoint. This demonstration runs on one Windows machine.” |
| 1:10–1:50 | The deployed revision, then the DefaultApplication subscription | “A revision makes the route available at the gateway. Publication makes the API discoverable. The subscription connects this application to the Unlimited plan.” |
| 1:50–2:45 | Authorized `POST /audit` in the API Console, framed on the request URL and response | “The gateway admitted the request. HTTP 200 means the audit ran. Entries 1 and 2 overlap, so the review flag is false.” |
| 2:45–3:25 | Credential-free gateway `GET /health`, then backend `GET /health` | “The gateway returns 401 and code 900902. The trusted local backend reports healthy. These requests exercised different components.” |
| 3:25–4:00 | The test summary and the 480-minute boundary case | “An eight-hour day is within the default threshold. One minute more warns. That finding alone still permits review.” |

For the last shot, run the complete suite from the original inner project directory.

```powershell
..\.venv\Scripts\python.exe -m pytest -q -p no:cacheprovider
```

The original response capture shows the local gateway URL, HTTP 200 and audit findings. It can illustrate the earlier manual demonstration if the gateway is offline during a presentation. Label it as recorded evidence. It shows the response portion of the console, so the subscription and authorization setup are separate steps to demonstrate. [Recorded gateway response](../evidence/03-successful-audit.png)
