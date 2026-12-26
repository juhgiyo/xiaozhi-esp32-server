"""Loads the policy of disabled MCP access point tools.

Reads the connection configuration and returns the set of original names of disabled
tools. Writes no process-level global state.
An older console that does not send mcp_endpoint_disabled_tools counts as an empty set;
if the field exists but is malformed, an error is raised and the caller blocks the whole
access point (fail-closed), instead of treating it as an empty set.
"""


class MCPEndpointPolicyError(Exception):
    """The disabled set field exists but is malformed, so the policy cannot be
    confirmed."""


def load_disabled_tools(config) -> frozenset:
    """Load the original names of disabled tools from the connection configuration.

    :param config: connection configuration dictionary (conn.config) :return: set of
    original names of disabled tools, empty if there are none :raises
    MCPEndpointPolicyError: the configuration is missing or the field is malformed, so
    the policy cannot be confirmed
    """
    if not isinstance(config, dict):
        raise MCPEndpointPolicyError("The connection configuration is missing, cannot confirm the disable policy")
    raw = config.get("mcp_endpoint_disabled_tools")
    if raw is None:
        # An older console does not send this field, so treat it as an empty set
        return frozenset()
    if not isinstance(raw, list) or not all(isinstance(name, str) for name in raw):
        raise MCPEndpointPolicyError("mcp_endpoint_disabled_tools must be an array of strings")
    return frozenset(raw)
