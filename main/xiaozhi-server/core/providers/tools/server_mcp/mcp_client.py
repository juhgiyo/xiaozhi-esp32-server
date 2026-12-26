"""Server MCP client"""

from __future__ import annotations

from datetime import timedelta
import asyncio
import os
import shutil
import concurrent.futures
from contextlib import AsyncExitStack
from typing import Optional, List, Dict, Any

import httpx2
from mcp import ClientSession, StdioServerParameters, Implementation
from mcp.types import PaginatedRequestParams
from mcp.client.session import SamplingFnT, ElicitationFnT, ListRootsFnT, LoggingFnT, MessageHandlerFnT
from mcp.client.stdio import stdio_client
from mcp.client.sse import sse_client
from mcp.client.streamable_http import streamable_http_client
from mcp.shared.dispatcher import ProgressFnT  # mcp 2.x: moved from mcp.shared.session

from config.logger import setup_logging
from core.utils.util import sanitize_tool_name

TAG = __name__

# Matches _RELIST_PAGE_CAP of the mcp SDK. Checking for repeated cursors does not stop
# servers that return a new cursor every time
MAX_TOOL_LIST_PAGES = 100

# Time budget for paging (seconds), within the 10-second timeout of _init_server
TOOL_LIST_TIME_BUDGET = 8.0


class ServerMCPClient:
    """Server MCP client that connects to and manages MCP services"""

    def __init__(self, config: Dict[str, Any]):
        """Initialize the server MCP client

        Args:
            config: MCP service configuration dictionary
        """
        self.logger = setup_logging()
        self.config = config

        self._worker_task: Optional[asyncio.Task] = None
        self._init_error: Optional[Exception] = None
        self._ready_evt = asyncio.Event()
        self._shutdown_evt = asyncio.Event()

        self.session: Optional[ClientSession] = None
        self.tools: List = []  # Original tool objects
        self.tools_dict: Dict[str, Any] = {}
        self.name_mapping: Dict[str, str] = {}
        self.discovery_complete = False

    async def initialize(self, read_timeout_seconds: timedelta | None = None,
             sampling_callback: SamplingFnT | None = None,
             elicitation_callback: ElicitationFnT | None = None,
             list_roots_callback: ListRootsFnT | None = None,
             logging_callback: LoggingFnT | None = None,
             message_handler: MessageHandlerFnT | None = None,
             client_info: Implementation | None = None):
        """Initialize the MCP client connection"""
        if self._worker_task:
            return

        self._init_error = None
        self._worker_task = asyncio.create_task(
            self._worker(read_timeout_seconds=read_timeout_seconds,
                        sampling_callback=sampling_callback,
                        elicitation_callback=elicitation_callback,
                        list_roots_callback=list_roots_callback,
                        logging_callback=logging_callback,
                        message_handler=message_handler,
                        client_info=client_info), name="ServerMCPClientWorker"
        )
        await self._ready_evt.wait()

        # _worker_task.done() cannot be used: after an exception, closing the transport
        # is still awaited, so the task is not finished yet
        if self._init_error is not None:
            raise self._init_error

        self.logger.bind(tag=TAG).info(
            f"Server MCP client connected, available tools: {[name for name in self.name_mapping.values()]}"
        )

    async def cleanup(self):
        """Clean up MCP client resources"""
        if not self._worker_task:
            return

        self._shutdown_evt.set()
        try:
            await asyncio.wait_for(self._worker_task, timeout=20)
        except (asyncio.TimeoutError, Exception) as e:
            self.logger.bind(tag=TAG).error(f"Error while closing the server MCP client: {e}")
        finally:
            self._worker_task = None

    def has_tool(self, name: str) -> bool:
        """Check whether a tool is included

        Args:
            name: tool name

        Returns:
            bool: whether the tool is included
        """
        return name in self.tools_dict

    def get_available_tools(self) -> List[Dict[str, Any]]:
        """Get the definitions of all available tools

        Returns:
            List[Dict[str, Any]]: list of tool definitions
        """
        return [
            {
                "type": "function",
                "function": {
                    "name": name,
                    "description": tool.description,
                    "parameters": tool.input_schema,
                },
            }
            for name, tool in self.tools_dict.items()
        ]

    async def call_tool(self, name: str, arguments: dict, read_timeout_seconds: timedelta | None = None, progress_callback: ProgressFnT | None = None, *, meta: dict[str, Any] | None = None) -> Any:
        """Call a tool

        Args:
            name: tool name
            arguments: tool arguments
            read_timeout_seconds:
            progress_callback: progress callback
            meta:

        Returns:
            Any: tool result

        Raises:
            RuntimeError: raised if the client is not initialized
        """
        if not self.session:
            raise RuntimeError("The server MCP client is not initialized")

        # The manager has already resolved the name visible to the model to this
        # service's original name.
        loop = self._worker_task.get_loop()
        coro = self.session.call_tool(name, arguments=arguments, read_timeout_seconds=read_timeout_seconds, progress_callback=progress_callback, meta=meta)

        if loop is asyncio.get_running_loop():
            return await coro

        fut: concurrent.futures.Future = asyncio.run_coroutine_threadsafe(coro, loop)
        return await asyncio.wrap_future(fut)

    def is_connected(self) -> bool:
        """Check whether the MCP client is connected

        Returns:
            bool: True if the client is connected and working, otherwise False
        """
        # Check whether the worker task exists
        if self._worker_task is None:
            return False

        # Check whether the worker task has finished or was canceled
        if self._worker_task.done():
            return False

        # Check whether the session exists
        if self.session is None:
            return False

        # All checks passed, the connection works
        return True

    async def _worker(self, read_timeout_seconds: timedelta | None = None,
             sampling_callback: SamplingFnT | None = None,
             elicitation_callback: ElicitationFnT | None = None,
             list_roots_callback: ListRootsFnT | None = None,
             logging_callback: LoggingFnT | None = None,
             message_handler: MessageHandlerFnT | None = None,
             client_info: Implementation | None = None):
        """MCP client worker coroutine"""
        async with AsyncExitStack() as stack:
            try:
                # Create the StdioClient
                if "command" in self.config:
                    cmd = (
                        shutil.which("npx")
                        if self.config["command"] == "npx"
                        else self.config["command"]
                    )
                    env = {**os.environ, **self.config.get("env", {})}
                    params = StdioServerParameters(
                        command=cmd,
                        args=self.config.get("args", []),
                        env=env,
                    )
                    stdio_r, stdio_w = await stack.enter_async_context(
                        stdio_client(params)
                    )
                    read_stream, write_stream = stdio_r, stdio_w

                # Create the SSEClient
                elif "url" in self.config:
                    headers = dict(self.config.get("headers", {}))
                    # TODO: support for older versions
                    if "API_ACCESS_TOKEN" in self.config:
                        headers["Authorization"] = f"Bearer {self.config['API_ACCESS_TOKEN']}"
                        self.logger.bind(tag=TAG).warning(f"You are using the outdated API_ACCESS_TOKEN setting. Set API_ACCESS_TOKEN directly in headers in .mcp_server_settings.json, for example 'Authorization': 'Bearer API_ACCESS_TOKEN'")
                   
                    # Choose the client by transport type, SSE by default
                    transport_type = self.config.get("transport", "sse")

                    if transport_type == "streamable-http" or transport_type == "http":
                        # Use Streamable HTTP transport
                        # mcp 2.x: headers/timeout are now set on http_client, and it
                        # yields 2 values instead of 3
                        http_client = httpx2.AsyncClient(
                            headers=headers,
                            timeout=httpx2.Timeout(
                                self.config.get("timeout", 30),
                                read=self.config.get("sse_read_timeout", 60 * 5),
                            ),
                        )
                        stack.push_async_callback(http_client.aclose)

                        http_r, http_w = await stack.enter_async_context(
                            streamable_http_client(
                                url=self.config["url"],
                                http_client=http_client,
                                terminate_on_close=self.config.get("terminate_on_close", True),
                            )
                        )
                        read_stream, write_stream = http_r, http_w
                    else:
                        # Use the traditional SSE transport
                        sse_r, sse_w = await stack.enter_async_context(
                            sse_client(
                                url=self.config["url"],
                                headers=headers,
                                timeout=self.config.get("timeout", 5),
                                sse_read_timeout=self.config.get("sse_read_timeout", 60 * 5)
                            )
                        )
                        read_stream, write_stream = sse_r, sse_w

                else:
                    raise ValueError("The MCP client configuration must contain 'command' or 'url'")

                self.session = await stack.enter_async_context(
                    ClientSession(
                        read_stream=read_stream,
                        write_stream=write_stream,
                        read_timeout_seconds=read_timeout_seconds,
                        sampling_callback=sampling_callback,
                        elicitation_callback=elicitation_callback,
                        list_roots_callback=list_roots_callback,
                        logging_callback=logging_callback,
                        message_handler=message_handler,
                        client_info=client_info
                    )
                )
                await self.session.initialize()

                # Read all pages with nextCursor, then register everything together
                self.tools = []
                self.discovery_complete = False
                cursor = None
                seen_cursors = set()
                loop = asyncio.get_running_loop()
                deadline = loop.time() + TOOL_LIST_TIME_BUDGET
                for _ in range(MAX_TOOL_LIST_PAGES):
                    params = (PaginatedRequestParams(cursor=cursor)
                              if cursor else None)
                    page = await self.session.list_tools(params=params)
                    self.tools.extend(page.tools)
                    cursor = page.next_cursor
                    # An empty cursor (None or "") means there is no next page
                    if not cursor:
                        self.discovery_complete = True
                        break
                    if cursor in seen_cursors:
                        # A repeated cursor means the server's paging is broken. Stop,
                        # but keep the pages already read
                        self.logger.bind(tag=TAG).warning(
                            f"The MCP tool list returned a repeated cursor, registering the {len(self.tools)} tools retrieved so far"
                        )
                        break
                    seen_cursors.add(cursor)
                    if loop.time() >= deadline:
                        self.logger.bind(tag=TAG).warning(
                            f"Reading the MCP tool list took more than {TOOL_LIST_TIME_BUDGET:g} seconds, "
                            f"registering the {len(self.tools)} tools retrieved so far"
                        )
                        break
                else:
                    self.logger.bind(tag=TAG).warning(
                        f"The MCP tool list has more than {MAX_TOOL_LIST_PAGES} pages and was cut off, "
                        f"{len(self.tools)} tools retrieved in total"
                    )
                for t in self.tools:
                    sanitized = sanitize_tool_name(t.name)
                    self.tools_dict[sanitized] = t
                    self.name_mapping[sanitized] = t.name

                self._ready_evt.set()

                # Wait until closed
                await self._shutdown_evt.wait()

            except Exception as e:
                self.logger.bind(tag=TAG).error(f"Server MCP client worker coroutine error: {e}")
                # Record the failure before waking up, because initialize() uses this
                # field to tell success from failure
                self._init_error = e
                self._ready_evt.set()
                raise
