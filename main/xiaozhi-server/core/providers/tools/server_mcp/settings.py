"""Shared MCP service configuration on this machine. A missing file means not
configured. A corrupted file is not an empty catalog."""
import json
from pathlib import Path

from config.config_loader import get_project_dir


def settings_path():
    return Path(get_project_dir()) / 'data' / '.mcp_server_settings.json'


def read_servers(path):
    try:
        with path.open(encoding='utf-8') as stream:
            servers = json.load(stream)['mcpServers']
    except FileNotFoundError:
        return {}
    if not isinstance(servers, dict) or not all(key.strip() and isinstance(cfg, dict) for key, cfg in servers.items()):
        raise ValueError('Invalid mcpServers')
    return servers
