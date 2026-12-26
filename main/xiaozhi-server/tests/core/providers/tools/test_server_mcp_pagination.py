"""Server MCP initialization must read all pages of tools/list."""
from __future__ import annotations

import asyncio
from contextlib import asynccontextmanager
from unittest.mock import Mock

import anyio
import pytest
from mcp import ClientSession
from mcp.types import ListToolsResult, Tool

from core.providers.tools.server_mcp import mcp_client


def _page(names, next_cursor=None):
    return ListToolsResult(
        tools=[Tool(name=name, description=name,
                    input_schema={"type": "object", "properties": {}})
               for name in names],
        next_cursor=next_cursor,
    )


def _session_fixture(monkeypatch, pages, exit_gate=None):
    """pages can be {cursor: result}, or a function that takes a cursor and returns a
    result.

    If exit_gate is given, leaving the session waits on it, to simulate a worker that
    raised an error and is still closing the transport.
    """
    requests = []
    resolve = pages if callable(pages) else pages.__getitem__

    class Session(ClientSession):
        async def __aenter__(self):
            return self

        async def __aexit__(self, *_args):
            if exit_gate is not None:
                await exit_gate.wait()

        async def initialize(self):
            pass

        async def send_request(self, request, response_type, **_kwargs):
            cursor = request.params.cursor if request.params else None
            requests.append(cursor)
            result = resolve(cursor)
            if isinstance(result, Exception):
                raise result
            return result

    @asynccontextmanager
    async def transport(_params):
        send, receive = anyio.create_memory_object_stream(10)
        async with send, receive:
            yield receive, send

    monkeypatch.setattr(mcp_client, "ClientSession", Session)
    monkeypatch.setattr(mcp_client, "stdio_client", transport)
    monkeypatch.setattr(mcp_client, "setup_logging", Mock())
    return requests


@pytest.mark.parametrize("pages,expected_cursors,expected_names", [
    ({None: _page(["first", "last.tool"])},
     [None], ["first", "last_tool"]),
    ({None: _page(["first"], "page2"),
      "page2": _page(["last.tool"])},
     [None, "page2"], ["first", "last_tool"]),
    ({None: _page(["first"], "page2"),
      "page2": _page([], "page3"),
      "page3": _page(["last.tool"])},
     [None, "page2", "page3"], ["first", "last_tool"]),
    # An empty string is not a valid cursor and, like None, means there is no next page:
    # no extra request is sent
    ({None: _page(["first"], "")},
     [None], ["first"]),
    ({None: _page([])}, [None], []),
])
def test_initialization_registers_all_pages(
    monkeypatch, pages, expected_cursors, expected_names
):
    requests = _session_fixture(monkeypatch, pages)

    async def run():
        client = mcp_client.ServerMCPClient({"command": "fixture"})
        try:
            await asyncio.wait_for(client.initialize(), timeout=2)
            assert client.is_connected()
            assert requests == expected_cursors
            assert list(client.tools_dict) == expected_names
            assert [tool["function"]["name"]
                    for tool in client.get_available_tools()] == expected_names
            if "last_tool" in expected_names:
                assert client.name_mapping["last_tool"] == "last.tool"
        finally:
            await client.cleanup()

    asyncio.run(run())


def test_page_error_fails_initialization(monkeypatch):
    """An error while paging still fails as a whole, without registering half of the
    tools."""
    _session_fixture(monkeypatch, {None: _page(["first"], "page2"),
                                   "page2": RuntimeError("page unavailable")})

    async def run():
        client = mcp_client.ServerMCPClient({"command": "fixture"})
        try:
            with pytest.raises(RuntimeError):
                await asyncio.wait_for(client.initialize(), timeout=2)
            assert not client.is_connected()
            assert client.get_available_tools() == []
        finally:
            await client.cleanup()

    asyncio.run(run())


def test_failure_reported_while_worker_still_unwinding(monkeypatch):
    """The worker raised an error and is still closing the transport. During that time
    initialize() must already have raised the failure."""
    gate = asyncio.Event()
    _session_fixture(monkeypatch, {None: _page(["first"], "page2"),
                                   "page2": RuntimeError("page unavailable")},
                     exit_gate=gate)

    async def run():
        client = mcp_client.ServerMCPClient({"command": "fixture"})
        try:
            with pytest.raises(RuntimeError):
                await asyncio.wait_for(client.initialize(), timeout=2)
            # The worker is still stuck closing the stream here, so the exception was
            # not detected through done()
            assert not client._worker_task.done()
        finally:
            gate.set()
            await client.cleanup()

    asyncio.run(run())


def test_repeated_cursor_keeps_collected_pages(monkeypatch):
    """If the cursor loops, stop and register. Tools already retrieved must not be lost
    because the server's paging is broken."""
    requests = _session_fixture(monkeypatch, {None: _page(["first"], "page2"),
                                              "page2": _page([], "page2")})

    async def run():
        client = mcp_client.ServerMCPClient({"command": "fixture"})
        try:
            await asyncio.wait_for(client.initialize(), timeout=2)
            assert not client.discovery_complete
            assert requests == [None, "page2"]
            assert list(client.tools_dict) == ["first"]
        finally:
            await client.cleanup()

    asyncio.run(run())


def test_pagination_respects_time_budget(monkeypatch):
    """If paging exceeds the time budget, register the pages retrieved so far, instead
    of letting the outer timeout fail the whole server."""
    monkeypatch.setattr(mcp_client, "TOOL_LIST_TIME_BUDGET", 0)
    requests = _session_fixture(monkeypatch, {None: _page(["first"], "page2"),
                                              "page2": _page(["last.tool"])})

    async def run():
        client = mcp_client.ServerMCPClient({"command": "fixture"})
        try:
            await asyncio.wait_for(client.initialize(), timeout=2)
            assert requests == [None]
            assert list(client.tools_dict) == ["first"]
        finally:
            await client.cleanup()

    asyncio.run(run())


def test_pagination_stops_at_page_cap(monkeypatch):
    """If the server returns a new cursor every time, stop at the page limit instead of
    paging forever."""
    counter = {"n": 0}

    def resolve(_cursor):
        counter["n"] += 1
        return _page([f"tool{counter['n']}"], str(counter["n"]))

    requests = _session_fixture(monkeypatch, resolve)

    async def run():
        client = mcp_client.ServerMCPClient({"command": "fixture"})
        try:
            await asyncio.wait_for(client.initialize(), timeout=10)
            assert len(requests) == mcp_client.MAX_TOOL_LIST_PAGES
            assert len(client.tools_dict) == mcp_client.MAX_TOOL_LIST_PAGES
        finally:
            await client.cleanup()

    asyncio.run(run())
