# Plan: Translate the Repository to English

This fork will diverge from upstream (`xinnan-tech/xiaozhi-esp32-server`). Upstream changes are pulled in only for critical bugs, so code comments are translated too.

One PR per task. Confirm that a task has landed before starting the next.

## Tasks

- [x] **1. Docs and READMEs** (#1)
  - Root README, `main/README.md`, `docs/`, module READMEs, issue templates
  - Fix links to Chinese heading anchors; rename Chinese image file names
- [x] **2. Config files, setup scripts, and placeholder checks** (#2). Blocked by: 1
  - `config.yaml`, `config_from_api.yaml`, compose files, Dockerfiles, workflows, `docker-setup.sh`
  - Change placeholders to `your-...` **and** update every check that looks for `你` or `你的`, in one PR. Keep accepting the Chinese placeholders, because existing user configs contain them
  - Python checks now share `config/placeholder.py`, and the Java check is in `RAGFlowAdapter.java`. Checks were in: `app.py`, `config/manage_api_client.py`, `core/http_server.py`, `core/api/ota_handler.py`, `core/api/shared_mcp_handler.py`, `core/utils/util.py`, `core/providers/tools/unified_tool_handler.py`, `core/providers/tools/mcp_endpoint/mcp_endpoint_handler.py`, `performance_tester/`, and `tests/`
  - Add English wake words and exit commands alongside the Chinese ones, and match them without regard to case, spaces, or punctuation
- [x] **3. Python server (`main/xiaozhi-server`)** (#3). Blocked by: 2
  - Two PRs: 3a, then 3b
  - [x] 3a. Comments, docstrings, logs, error messages, tests, and the performance tester
  - [x] 3b. Prompts, tool descriptions, and spoken replies (changes behavior, so test conversations). Blocked by: 3a
  - Replies are in English unless the TTS setting `language` says otherwise. The default Edge voice and the recorded prompts in `config/assets` are English too
  - Text to speech now also splits sentences at the English period
  - Chinese role names and news categories still work as input
  - Log and endpoint messages must match the samples in the docs (see below)
- [x] **4. Java API (`main/manager-api`)** (#4). Blocked by: 2
  - Two PRs: 4a, then 4b
  - [x] 4a. Database text, English defaults, and removal of political instructions and the Taiwan persona (changes behavior)
    - New Liquibase migration for the Chinese model, provider, plugin, voice, and dictionary names, setup instructions, agent templates, and parameters. It also adds the English wake words and exit commands. **Never edit existing changelog files**: Liquibase checks their checksums
    - The migration only changes values that still hold the original text, so changes made in the console are kept
    - Voice languages also set the reply language, so voices, cloned voices, agents, and snapshots are renamed together (`普通话` to `Mandarin`)
    - New agents use an English voice and reply in English. Existing agents keep their voice, language, and prompt, except that the shipped Taiwan phrases are removed
    - The `<safety_compliance>` section of `agent-base-prompt.txt` is gone, and the default personas no longer mention Taiwan
    - When a later migration changes cached data, raise the suffix of `Constant.CACHE_VERSION`, or Redis keeps the old values
  - [x] 4b. Comments, logs, and messages, including `application.yml` and `application-dev.yml`. Blocked by: 4a
    - Update the failure messages compared in `AgentChatSummaryServiceImpl.java` together with where they are produced. They are now shared constants in `LLMService.java`. Before, the texts did not match, so an error message could be saved as the agent's memory
    - The default message bundles (`messages.properties` and `validation.properties`), used when a client's language is not supported, are in English
    - The filters that leave device control, weather, and date questions out of the memory summary also match English
    - Devices without a name now show as `Device ending in ab`. Names that are already saved stay as they are
- [x] **5. Web, mobile, and test page** (#5). Blocked by: 4
  - `manager-web`, `manager-mobile`, `test-voice`, including their `.env` files
  - The fallback locale of the web console and the default language of the mobile app are `en` instead of `zh_CN`
  - The web console writes English defaults: the assistant name `Xiaozhi` in `TemplateQuickConfig.vue` and `AgentTemplateManagement.vue`, and `your-...` placeholders in `ModelEditDialog.vue`
  - The `Request error[...]` checks in `manager-mobile` match the message that `alova.ts` produces
  - The register and password pages of the web console recognize a wrong captcha by its error code (10067), because the message text depends on the language
  - The test page sets the connection status from a flag instead of searching the status text
  - The docs use the names that the English console shows

## Next: Features

- [x] **6. Reply in the language the user speaks** (#14). Blocked by: 5
  - `Auto` as an output language, next to fixed languages. It is a language of the multilingual voices, so the web console and the mobile app need no changes
  - Only voices that can speak many languages get `Auto`. Emma and Brian are new Edge voices
  - Default for new agents and for `EdgeTTS` in `config.yaml`. Existing agents keep their language
  - Text that the server sends in the role of the user, such as the closing prompt, must not change the language
  - The prompt cache takes the language into account

- [x] **7. Stop sending data to third parties by default** (#16). Blocked by: 6
  - When the LLM is the OpenAI API, skip the IP lookup and the weather lookup on connection. An optional city and time zone setting gives the location. Other LLMs work as before
  - Remove the default server addresses of the mobile app
  - The Java API sends no requests with placeholder keys. The small model follows the agent's main LLM, also if the selected one has no real key
- [x] **8. Use OpenAI's built-in web search** (#17). Blocked by: 7
  - The OpenAI LLM uses the Responses API with `web_search` and `store: false`. Other OpenAI-compatible services stay on Chat Completions
  - With OpenAI search on, the weather, news, and web search plugins are not offered to the model. Their code stays, and agents on other LLMs still use them
  - Only the main conversation can search, not memory summaries or intent recognition. `web_search: false` in the LLM settings turns it off
  - Tested with a real OpenAI key and `gpt-5.4-mini`, together with our own functions
- [x] **9. Make OpenAI the default provider** (#18). Blocked by: 8
  - LLM, small model, vision, and any memory or intent model. Speech recognition stays local. Existing agents keep their models
  - The voice stays Microsoft Edge TTS. OpenAI shuts down its text-to-speech models on January 6, 2027, and the replacement needs a new provider and costs about $0.025 per spoken minute
- [x] **10. Run this fork with Docker** (#23). Blocked by: 9
  - The Docker setup builds the images from this repository instead of downloading those of upstream, which do not contain this fork's changes
  - `docker-setup.sh` sets up and starts everything with one command, on macOS and Linux. No Chinese mirrors, and the time zone of the computer instead of Shanghai

- [x] **11. Fix the Gemini support** (#25). Blocked by: 10
  - Google's current library and `gemini-3.5-flash-lite`, because `gemini-2.0-flash` was shut down
  - Function calls work, including several at once. The console creates titles and summaries with Gemini. Gemini is available for image questions
  - With Gemini, no IP lookup and no weather, news, or web search plugins, as with OpenAI. Gemini has no replacement for them: the terms of Google Search require a screen that shows its suggestions
  - OpenAI stays the default. Google's terms do not allow the Gemini API in services for users under 18

- [ ] **12. Point to the firmware repository**. Blocked by: 11
  - The firmware for our own device, with its plan and issues, is in [juhgiyo/xiaozhi-esp32](https://github.com/juhgiyo/xiaozhi-esp32)
  - Rewrite `docs/firmware-build.md`, which describes an old ESP-IDF version and links to Chinese pages, as a short page that points there

- [x] **13. Understand children better, and say goodbye** (#33). Blocked by: 12
  - Speech recognition with OpenAI's `gpt-transcribe`, because OpenAI shuts down the older models on February 26, 2027. Expected languages, words, and a description are optional settings. Local speech recognition stays the default
  - An exit command gets a short goodbye in Korean or English before the connection closes. Turning off `end_prompt` turns it off too

- [x] **14. Continue the conversation after a lost connection** (#35). Blocked by: 13
  - A device that reconnects within 5 minutes gets the last 20 messages of its conversation, so an accidental button press, a restart, or a lost Wi-Fi connection does not make it forget the topic
  - After a goodbye, a new conversation starts. `continue_conversation_time` changes the time, and 0 turns this off
  - The messages are kept in the memory of the server only, so a restart of the server clears them

- [x] **15. Use the device tools reliably with OpenAI** (#37). Blocked by: 14
  - The examples of tool calls at the start of a conversation leave out `direct_answer` for models that do not get this tool. With it, the model sometimes claimed that it could not read the battery

- [x] **16. Understand short answers and short questions** (#39). Blocked by: 15
  - An answer of one to three words does not change the language, because the speech recognition sometimes writes "yes" as "예스"
  - The assistant calls the tool for the device status for questions as short as "Battery level."

- [x] **17. Store reminders and calculate their dates** (#41). Blocked by: 16
  - Chores, events, and alarms, once or repeated, with early reminders and repeated reminders until somebody confirms. The whole plan: [docs/reminders.md](docs/reminders.md)
  - Tables, endpoints for the console, the Python server, and the device

- [x] **18. Add a Reminders page to the console** (#42). Blocked by: 17

- [x] **19. Announce reminders and understand the answer** (#43). Blocked by: 17
  - After this, the firmware gets its part (juhgiyo/xiaozhi-esp32#30)

- [ ] **20. Test the reminders at home** (#44). Blocked by: 18 and juhgiyo/xiaozhi-esp32#30

## Stays in Chinese

- `zh_CN` / `zh_TW` locale files, and the `-zh` user agreement and privacy policy pages
- Font character sets and bundled generator files under `manager-web/public/generator`
- Existing Liquibase changelog files
- Language-specific logic (such as Chinese punctuation splitting for TTS) and its test inputs
- News source names in `CHANNEL_MAP`, which are configuration keys (also `news_sources` in `config.yaml`)
- Transcripts that must match reference audio
- Chinese role names and news categories accepted as input, and the zodiac names used to read lunar dates

## Text the docs already show in English

The docs from task 1 quote these messages in English. The code now prints all of them in English too. Keep both in step when a message changes.

| Message in the docs | Printed by | Task |
| --- | --- | --- |
| `OTA endpoint:`, `Vision analysis endpoint:`, `MCP access point:`, `WebSocket address:`, and the lines after them | `app.py` | 3 |
| `OTA endpoint is running normally. The WebSocket address sent to devices is: ...` | `core/api/ota_handler.py` | 3 |
| `MCP Vision endpoint is running normally. The vision explanation address is: ...` | `core/api/vision_handler.py` | 3 |
| `Received PING message, sending PONG response`, `WebSocket heartbeat is not enabled, ignoring PING message` | ping handler | 3 |
| `Device ... firmware is up to date: ...` | `core/api/ota_handler.py` | 3 |
| `Initialized component: ...` and the MCP access point connection logs | `modules_initialize.py`, `mcp_endpoint_handler.py` | 3 |
| `OTA endpoint is running normally. Number of WebSocket clusters: X` | `OTAController.java` | 4 |

The FAQ also quotes `TTS task error: file does not exist`. No code in this repository prints that message, in either language, so the FAQ entry is outdated.
