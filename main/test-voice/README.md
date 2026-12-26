# test-voice Voice Test Page

A web debugging tool for testing xiaozhi-server. It supports text conversation, voice conversation, audio waveform visualization, and MCP tool testing.

- Audio: raw PCM, 16-bit little-endian in both directions
- Connection: enter the OTA address, and the WebSocket address and authentication information are fetched automatically

## Starting it

The page uses ES modules and AudioWorklet, so it must be served over HTTP. It cannot be opened directly with `file://` by double-clicking.

```bash
cd main/test-voice
python -m http.server 8006
```

Open <http://localhost:8006/test_page.html> in your browser.

Enter the server's OTA endpoint in the OTA server address field (default `http://127.0.0.1:8002/xiaozhi/ota/`) and click Connect. The OTA endpoint returns the WebSocket address and token automatically, so you do not need to enter them.

## Notes

- Requires **xiaozhi-esp32-server >= 0.9.9**, the first version that supports PCM audio streams.
- Microphone permission: browsers require a secure context. `localhost` works, but remote deployments need HTTPS or a browser allowlist entry.
