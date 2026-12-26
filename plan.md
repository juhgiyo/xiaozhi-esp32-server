# Plan: Translate the Repository to English

This fork will diverge from upstream (`xinnan-tech/xiaozhi-esp32-server`). Upstream changes are pulled in only for critical bugs, so code comments are translated too.

One PR per task. Confirm that a task has landed before starting the next.

## Tasks

- [x] **1. Docs and READMEs** (#1)
  - Root README, `main/README.md`, `docs/`, module READMEs, issue templates
  - Fix links to Chinese heading anchors; rename Chinese image file names
- [ ] **2. Config files, setup scripts, and placeholder checks** (#2). Blocked by: 1
  - `config.yaml`, `config_from_api.yaml`, compose files, Dockerfiles, workflows, `docker-setup.sh`
  - Change placeholders to `your-...` **and** update every check that looks for `你` or `你的`, in one PR. Keep accepting the Chinese placeholders, because existing user configs contain them
  - Checks are in: `app.py`, `config/manage_api_client.py`, `core/http_server.py`, `core/api/ota_handler.py`, `core/api/shared_mcp_handler.py`, `core/utils/util.py`, `core/providers/tools/unified_tool_handler.py`, `core/providers/tools/mcp_endpoint/mcp_endpoint_handler.py`, `performance_tester/`, `tests/`, and `RAGFlowAdapter.java`
  - Add English wake words and exit commands alongside the Chinese ones
- [ ] **3. Python server (`main/xiaozhi-server`)** (#3). Blocked by: 2
  - 3a. Comments and logs
  - 3b. Prompts, tool descriptions, and spoken replies (changes behavior, so test conversations). Blocked by: 3a
  - Log and endpoint messages must match the samples in the docs (see below)
- [ ] **4. Java API (`main/manager-api`)** (#4). Blocked by: 2
  - Comments, logs, and messages
  - Update the failure messages compared in `AgentChatSummaryServiceImpl.java` together with where they are produced
  - New Liquibase migration for the Chinese model, provider, and plugin names in the database. **Never edit existing changelog files**: Liquibase checks their checksums
- [ ] **5. Web, mobile, and test page** (#5). Blocked by: 4
  - `manager-web`, `manager-mobile`, `test-voice`
  - Change the web fallback locale from `zh_CN` to `en`
  - Update the `请求错误[...]` checks in `manager-mobile` together with where the message is produced
  - Remove the Chinese names in parentheses from the docs once the UI shows English

## Stays in Chinese

- `zh_CN` / `zh_TW` locale files, and the `-zh` user agreement and privacy policy pages
- Font character sets and bundled generator files under `manager-web/public/generator`
- Existing Liquibase changelog files
- Language-specific logic (such as Chinese punctuation splitting for TTS) and its test inputs
- News source names in `CHANNEL_MAP`, which are configuration keys
- Transcripts that must match reference audio

## Text the docs already show in English

The docs from task 1 quote these messages in English, but the code still prints Chinese until the task shown.

| Message in the docs | Printed by | Task |
| --- | --- | --- |
| `OTA endpoint:`, `Vision analysis endpoint:`, `MCP access point:`, `WebSocket address:`, and the lines after them | `app.py` | 3 |
| `OTA endpoint is running normally. The WebSocket address sent to devices is: ...` | `core/api/ota_handler.py` | 3 |
| `MCP Vision endpoint is running normally. The vision explanation address is: ...` | `core/api/vision_handler.py` | 3 |
| `Received PING message, sending PONG response`, `WebSocket heartbeat is not enabled, ignoring PING message` | ping handler | 3 |
| `Device ... firmware is up to date: ...` | `core/api/ota_handler.py` | 3 |
| `Initialized component: ...` and the MCP access point connection logs | `modules_initialize.py`, `mcp_endpoint_handler.py` | 3 |
| `TTS task error: file does not exist` | TTS providers | 3 |
| `OTA endpoint is running normally. Number of WebSocket clusters: X` | `OTAController.java` | 4 |

`get_weather.py` also points to the `API Key 申请指南` heading in `docs/weather-integration.md`, which is now `API Key application guide` (task 3).
