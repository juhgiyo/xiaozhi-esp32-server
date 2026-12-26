"""Attach the recognized speaker to MCP access point tools/call requests.

Tool arguments stay exactly as the model gave them. The identity goes into MCP's
params._meta, where the access point's services can read it. Services that do not read
it ignore it, as the protocol defines.
"""

from typing import Any, Dict, Optional

from core.utils.voiceprint_provider import UNKNOWN_SPEAKER_NAME


def should_forward_speaker(config: Optional[dict]) -> bool:
    """mcp_forward_speaker is on by default. An explicit false attaches no identity."""
    if not isinstance(config, dict):
        return True
    value = config.get("mcp_forward_speaker", True)
    if value is None:
        return True
    return str(value).strip().lower() in ("true", "1", "yes")


def speaker_call_meta(speaker_id: Any, speaker_name: Any) -> Optional[Dict[str, str]]:
    """Returns _meta if there is a real identity, otherwise None, and the caller does
    not write the field."""
    meta: Dict[str, str] = {}
    if isinstance(speaker_id, str):
        speaker_id = speaker_id.strip()
        if speaker_id:
            meta["speakerId"] = speaker_id
    if isinstance(speaker_name, str):
        speaker_name = speaker_name.strip()
        if speaker_name and speaker_name != UNKNOWN_SPEAKER_NAME:
            meta["speakerName"] = speaker_name
    return meta or None


def build_mcp_endpoint_tool_payload(
    tool_call_id: int,
    name: str,
    arguments: Dict[str, Any],
    meta: Optional[Dict[str, str]] = None,
) -> dict:
    """Build tools/call. If meta is empty, _meta is left out. The argument dictionary
    goes into arguments unchanged."""
    params: Dict[str, Any] = {"name": name, "arguments": arguments}
    if meta:
        params["_meta"] = meta
    return {
        "jsonrpc": "2.0",
        "id": tool_call_id,
        "method": "tools/call",
        "params": params,
    }
