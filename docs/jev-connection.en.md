<a id="kết-nối-jev-cho-onecrew"></a>

# Connecting JEV to OneCrew

The scope of this operation: The user provides TypeSafe/JEV keys to configure the connections for the decision class that has been designed. Only the credentials are saved, and API is checked using the aggregated data. The decision policy is not enabled. source/CV/log is sent as true, or the worker is restarted.

## CLI

```powershell
.\onecrew.ps1 decision configure
.\onecrew.ps1 decision doctor
```

`configure` enters the key via a hidden prompt, encrypts it using Windows DPAPI for the current account, and stores it at `%LOCALAPPDATA%\OneCrew\credentials\jev.dpapi` outside the repo. Keys are never passed via CLI arguments. On other platforms, provide `TYPESAFE_API_KEY` via the environment secret mechanism; this variable takes precedence if present. Do not store plaintext `.env`, do not commit credentials, and do not inject stored keys into workers.

`doctor` calls a request to `https://api.typesafe.ai/v1/systemone`, model `jev-latest`, Noul question with dummy tasks changing button color. API reads call key; key is only in Authorization header. Blocks redirect, 15 second socket timeout, response max 64 KiB, no retry, no raw error/provider body. Only output valid model/probability/usage fields; usage is null. Do not send source or CV.

Endpoint/auth and the comparison schema [TypeSafe quickstart](https://docs.typesafe.ai/introduction/quickstart). DPAPI protects the data stored in Windows accounts. It doesn’t isolate the data from malicious processes that run under the same account. The credential files are not included in the prompt/worker snapshot.

<a id="bằng-chứng-ngày-2026-10-08"></a>

## Evidence on day 2026-10-08

Only one live session was recorded: `status=connected`. The observed model was `jev-1.13.0`. Latency was 467 ms. There were 304 tokens input, and 21 tokens output. Noul was 0.02. This is a test of connecting to fake data, not a benchmark of accuracy, total cost, or coordination capabilities. The alias of the model can be changed. The results above represent the model that was observed during this session.

Full suite: 57 pass tests, including 51 previous tests and 6 tests JEV. JEV real tests DPAPI with dummy data, invalid schema/probability, redirect, redaction and no retry. Real keys are not in the fixture.

Implementation commit: `2205539` — credential/CLI/probe. No commit of keys or credential files. The modifications to the documents are kept outside of this commit. Windows created an additional cache folder `%SystemDrive%/ProgramData/Microsoft/Windows/Caches` in the workspace when running the helper program, but this folder wasn’t staged. The cleanup process was automatically approved, but it was blocked by a “policy” violation message. Therefore, it remains unchanged.

| ID | Requirement | Implementation | Verification | Status |
|---|---|---|---|---|
| JC01 | It’s stored in the repository, encrypted for each user. It’s read when needed. | onecrew/jev.py: store_key/load_key/protect | DPAPI roundtrip test; live store + doctor | Complete |
| JC02 | Test once using synthetic data. The constraints are bounded to IO. No credentials are disclosed. | onecrew/jev.py: probe/NoRedirect/main | Schema/redirect/error/no-retry Tests and live responses | Complete |
| JC03 | CLI and guidance on distinguishing between connections and decision policies | onecrew/cli.py; This document | PowerShell decision doctor exit 0; full regression suite | Complete |

Connection slice: 3/3 Complete. DecisionEvaluator DF06/DF09/DF11. The shadow benchmark and auto-application processes are not yet implemented. No results from the probe are used to enable routing. The architecture requires testing the classifier before applying policies. The key is ready to perform this testing. JEV has not generated any code yet, and this connection has not yet resolved the blocker backend issue in SPEC-004.
