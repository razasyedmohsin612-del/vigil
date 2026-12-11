# VIGIL macOS Endpoint Agent

Lightweight Python 3.11+ macOS endpoint monitoring agent (zero external dependencies).

## 1. Register the Device (Administrator)

Sign in as an `administrator` and register the endpoint device:

```bash
POST /api/agents/register
{
  "device_key": "MAC-ENG-001",
  "hostname": "macbook-pro",
  "os_name": "macOS",
  "os_version": "15.2"
}
```

Save the returned `api_key` (shown once at registration).

## 2. Configure Protected Folders (Administrator)

Add a targeted folder (never `/` or system directories):

```bash
POST /api/protected-folders
{
  "path": "/Users/alice/Documents/Confidential"
}
```

## 3. Run the Agent

```bash
cd agent
export VIGIL_SERVER_URL="http://127.0.0.1:8000"
export VIGIL_DEVICE_KEY="MAC-ENG-001"
export VIGIL_AGENT_KEY="<api_key_from_registration>"
export VIGIL_SUBJECT_ID="U100"
python3 -m vigil_agent.runner
```

## 4. Safe Manual Testing

1. Create a temporary test folder (e.g., `/tmp/vigil_test_folder`) and register it via `POST /api/protected-folders`.
2. Start the agent.
3. Create, modify, rename, or delete a few benign files in `/tmp/vigil_test_folder` — verify events appear with `origin = "endpoint_agent"` and do **not** trigger false-positive RansomGuard alerts.
4. Stop the backend temporarily, modify a file, and verify `agent_queue.db` retains the event; restart the backend and verify the event flushes without duplicates.
5. Create a canary file (e.g., `vigil_canary_test.txt`) or 10+ rapid renames in `/tmp/vigil_test_folder` to observe a RansomGuard alert and analyst-approved containment workflow.
