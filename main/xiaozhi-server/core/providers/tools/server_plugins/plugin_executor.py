"""Server plugin tool executor"""

import asyncio
import functools
from concurrent.futures import ThreadPoolExecutor
from typing import Dict, Any, TYPE_CHECKING

if TYPE_CHECKING:
    from core.connection import ConnectionHandler
from ..base import ToolType, ToolDefinition, ToolExecutor
from core.utils.util import is_gemini_api, uses_openai_search
from plugins_func.register import all_function_registry, module_func_map, Action, ActionResponse

# Thread pool dedicated to plugins instead of asyncio's default pool (used by DNS
# lookups, ASR, initialize_modules, and more), so slow plugins cannot fill the default
# pool and hold up DNS lookups and connections of all coroutines.
_PLUGIN_POOL = ThreadPoolExecutor(max_workers=8, thread_name_prefix="plugin")


# Plugins that look things up online, mostly at services in China. OpenAI's built-in web
# search replaces them. Gemini agents have no replacement
SEARCH_PLUGINS = {
    "get_weather",
    "get_news_from_newsnow",
    "get_news_from_chinanews",
    "web_search",
}


class ServerPluginExecutor(ToolExecutor):
    """Server plugin tool executor"""

    def __init__(self, conn: "ConnectionHandler"):
        self.conn = conn
        self.config = conn.config

    async def execute(
        self, conn: "ConnectionHandler", tool_name: str, arguments: Dict[str, Any], speaker=None
    ) -> ActionResponse:
        """Run a server plugin tool"""
        func_item = all_function_registry.get(tool_name)
        if not func_item:
            return ActionResponse(
                action=Action.NOTFOUND, response=f"Plugin function {tool_name} does not exist"
            )

        try:
            # Decide how to call it by tool type
            func_type = getattr(func_item, "type", None)
            if func_type is not None and func_type.code in [3, 4, 5]:
                # CHANGE_SYS_PROMPT, SYSTEM_CTL, IOT_CTL (need the conn parameter)
                call = functools.partial(func_item.func, conn, **arguments)
            else:  # WAIT and others do not take conn (including plugins without a type)
                call = functools.partial(func_item.func, **arguments)

            if asyncio.iscoroutinefunction(func_item.func):
                result = await call()
            else:
                # Running a synchronous function on the loop thread would block the
                # whole event loop, so use the dedicated thread pool.
                result = await asyncio.get_running_loop().run_in_executor(_PLUGIN_POOL, call)
                # Support synchronous functions that return a coroutine
                if asyncio.iscoroutine(result):
                    result = await result

            return result

        except Exception as e:
            return ActionResponse(
                action=Action.ERROR,
                response=str(e),
            )

    def _expand_plugin_names(self, config_functions):
        """Expand module-level plugin names into function names.

        One function file may register several @register_function functions. If the
        configuration uses the module name (file name), it must be expanded into the
        list of function names.
        """
        if not isinstance(config_functions, list):
            try:
                config_functions = list(config_functions)
            except TypeError:
                return []

        expanded = []
        for name in config_functions:
            if name in module_func_map:
                # A module name: expand it to all functions registered in the module
                expanded.extend(module_func_map[name])
            elif name in all_function_registry:
                # An exact function name: keep it
                expanded.append(name)
            else:
                # An unknown name: keep it as is (may be MCP or another tool)
                expanded.append(name)
        return expanded

    def _get_plugin_description(self, func_name):
        """Get the description of a plugin function. Matches the exact function name
        first, then the module name."""
        plugins = self.config.get("plugins", {})
        # Exact match on the function name
        if func_name in plugins:
            return plugins[func_name].get("description", "")
        # Look up the module name through module_func_map
        for module_name, func_names in module_func_map.items():
            if func_name in func_names and module_name in plugins:
                return plugins[module_name].get("description", "")
        return ""

    def get_tools(self) -> Dict[str, ToolDefinition]:
        """Get all registered server plugin tools"""
        tools = {}

        # Get the required functions
        necessary_functions = ["handle_exit_intent", "get_lunar", "update_reminder"]

        # Get the functions in the configuration
        config_functions = self.config["Intent"][
            self.config["selected_module"]["Intent"]
        ].get("functions", [])

        # Expand module-level plugin names into function names (fallback)
        config_functions = self._expand_plugin_names(config_functions)

        # Merge all the functions needed
        all_required_functions = list(set(necessary_functions + config_functions))
        if uses_openai_search(self.config) or is_gemini_api(self.config):
            all_required_functions = [
                name for name in all_required_functions if name not in SEARCH_PLUGINS
            ]

        for func_name in all_required_functions:
            func_item = all_function_registry.get(func_name)
            if func_item:
                # Get descriptions from the function registry (looks up both module and
                # function names)
                fun_description = self._get_plugin_description(func_name)
                if fun_description is not None and len(fun_description) > 0:
                    if "function" in func_item.description and isinstance(
                        func_item.description["function"], dict
                    ):
                        func_item.description["function"][
                            "description"
                        ] = fun_description

                # News plugin: update the news source parameter description from the
                # configuration
                if func_name == "get_news_from_newsnow":
                    self._init_news_source_description(func_item, func_name)

                tools[func_name] = ToolDefinition(
                    name=func_name,
                    description=func_item.description,
                    tool_type=ToolType.SERVER_PLUGIN,
                )

        return tools

    def has_tool(self, tool_name: str) -> bool:
        """Check whether a server plugin tool exists"""
        return tool_name in all_function_registry

    def _init_news_source_description(self, func_item, func_name):
        """Initialize the parameter descriptions of the news tool from the connection
        configuration"""
        news_sources = (
            self.config.get("plugins", {})
            .get(func_name, {})
            .get("news_sources", "")
        )
        if not news_sources:
            news_sources = "澎湃新闻;百度热搜;财联社"
        sources_str = news_sources.replace(";", ", ")
        try:
            func_item.description["function"]["parameters"]["properties"]["source"][
                "description"
            ] = f"Exact name of the news source, copied as written (names are in Chinese), such as {sources_str}. Optional. The default source is used if omitted"
        except (KeyError, TypeError):
            pass
