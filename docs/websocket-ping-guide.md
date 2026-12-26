# WebSocket Heartbeat (ping / pong)

The client periodically sends `ping`, and the server replies with `pong` and refreshes the connection's activity timestamp. This keeps long connections open and shows whether the link is alive.

## Purpose

- By default, the server closes a connection if it receives no voice/activity data for 120 seconds (`close_connection_no_voice_time`), so clients can be cut off unexpectedly during silence. The heartbeat prevents this.
- The client uses continued `pong` replies to judge whether the link is alive, avoiding cases where the page shows "connected" but the connection is actually unusable.

## Message format and fields

Client → server:

```json
{ "type": "ping" }
```

Server → client:

```json
{ "type": "pong", "timestamp": "2026-11-24 10:20:30" }
```

| Field | Description |
| --- | --- |
| `type` | Always `ping` / `pong`. The server uses this field to route to `PingMessageHandler` |
| `timestamp` | The server's local time, used only for troubleshooting logs. The client does not use it to determine timeouts |

## Intervals

| Item | Value | Description |
| --- | --- | --- |
| `ping` interval | 10 seconds | Much shorter than the server's 120-second silence timeout |
| `pong` timeout | 30 seconds | About 3 heartbeat intervals. If none is received in this time, the link is considered dead |

- Heartbeats are WebSocket text frames (JSON) and do not use the binary audio channel.
- The client goes by whether it has ever received a `pong`. If it never has, it does not force a disconnect on timeout (for compatibility with servers where the heartbeat is off). Only a loss of contact after receiving one counts as a timeout.
- The heartbeat is enabled after the handshake completes (`hello` received), and is stopped and its timers cleared when the connection closes or the user hangs up.

## Handling disconnections

| Scenario | Trigger | Client behavior |
| --- | --- | --- |
| Heartbeat timeout | A `pong` was received, then none for more than 30 seconds | Closes the connection and guides the user to reconnect |
| Server / network disconnection | The connection closed and the user did not hang up | Releases the connection, stops recording, clears timers, and guides the user to reconnect |
| User hangs up | The user closes the connection | Closes silently without an error |

Each client defines its own message text and reconnection flow (for example, "Connection lost, please call again"). The server does not dictate the wording.

## How to enable it

The heartbeat is off by default, and the server ignores `ping` without replying with `pong`. Turn on the `enable_websocket_ping` switch and restart `xiaozhi-server` for it to take effect.

In the console, go to **More → Params Management**:

1. Enter the parameter code `enable_websocket_ping` in the search box to find the parameter (① in the image).
2. Confirm that the parameter value is `true` (② in the image) and the type is boolean.
3. Save, then restart the `xiaozhi-server` service for the configuration to take effect.

![Enabling the WebSocket heartbeat](images/websocket-ping-enable.png)

### Confirming it is on

The heartbeat is on if the service log (debug level) shows:

```text
Received PING message, sending PONG response
```

If you see `WebSocket heartbeat is not enabled, ignoring PING message`, the configuration has not taken effect.
