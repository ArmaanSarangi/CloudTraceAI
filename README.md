# CloudTrace AI
Niveus Solutions / PS 02 / Track 01. Local prototype for CODERED'26.

## Run on Windows
Install Python 3 if needed. Extract ZIP, open folder, double-click START.bat (or run `python app.py` in Command Prompt). Open http://localhost:8760. No pip dependencies.

## Gemini
Get an API key from https://aistudio.google.com/apikey and enter it in the password field. The local server sends telemetry and questions to Gemini using the API. Do not use confidential data. Key is not saved. Default model gemini-2.5-flash; override GEMINI_MODEL environment variable if needed. Without a working key, the UI labels deterministic fallback explicitly. Actual Gemini calls require internet and valid quota.

## Demo
Choose database unavailable, inject, investigate, inspect evidence, approve reset test, verify. Repeat with payment latency and order configuration. Ask the assistant about the incident. Reject blocks verification. The verification temporarily resets the controlled local fault and restores it afterward; it does not execute AI-generated fixes or deploy anything. Three HTTP servers run on loopback ports 8761–8763, dashboard on 8760. Single-user local demo only.

## Limitations
Evidence is live HTTP probe telemetry, not full OpenTelemetry distributed tracing. The reset is a known controlled intervention, not arbitrary sandbox remediation. No measured manual baseline, formal accuracy study or production security. Gemini integration must be tested with your key. Do not claim these are completed. For submission, document the actual test results and limitations.
