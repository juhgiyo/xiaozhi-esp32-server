import httpx
from config.logger import setup_logging
from plugins_func.register import (
    register_function,
    ToolType,
    ActionResponse,
    Action,
)
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from core.connection import ConnectionHandler

TAG = __name__
logger = setup_logging()

_DEFAULT_DESCRIPTION = (
    "联网搜索工具。当用户明确需要联网搜索问题时使用此工具。"
)

WEB_SEARCH_FUNCTION_DESC = {
    "type": "function",
    "function": {
        "name": "web_search",
        "description": _DEFAULT_DESCRIPTION,
        "parameters": {
            "type": "object",
            "properties": {
                "query": {
                    "type": "string",
                    "description": "搜索关键词或问题",
                }
            },
            "required": ["query"],
        },
    },
}


async def _search_metaso(api_key: str, query: str, max_results: int) -> str:
    """Call the Metaso search API"""
    url = "https://metaso.cn/api/v1/search"
    headers = {
        "Authorization": f"Bearer {api_key}",
        "Content-Type": "application/json",
    }
    payload = {
        "q": query,
        "size": max_results,
        "stream": False,
        "scope": "webpage",
        "includeSummary": True,
        "includeRawContent": False,
        "conciseSnippet": False,
    }
    logger.bind(tag=TAG).debug(f"Metaso search request | URL: {url} | payload: {payload}")
    async with httpx.AsyncClient(timeout=httpx.Timeout(15.0, connect=3.0)) as client:
        response = await client.post(url, json=payload, headers=headers)
    data = response.json()
    logger.bind(tag=TAG).debug(f"Metaso search response | status: {response.status_code}")

    webpages = data.get("webpages", [])
    if not webpages:
        return "未找到相关搜索结果。"

    lines = ["【联网搜索结果】"]
    for i, item in enumerate(webpages, 1):
        title = item.get("title", "无标题")
        snippet = item.get("summary", "")
        date = item.get("date", "")
        lines.append(f"{i}. 标题：{title}")
        if date:
            lines.append(f"   日期：{date}")
        if snippet:
            lines.append(f"   摘要：{snippet}")

    return "\n".join(lines)


async def _search_tavily(api_key: str, query: str, max_results: int) -> str:
    """Call the Tavily search API"""
    url = "https://api.tavily.com/search"
    headers = {
        "Authorization": f"Bearer {api_key}",
        "Content-Type": "application/json",
    }
    payload = {
        "query": query,
        "max_results": max_results,
        "search_depth": "advanced",
        "include_answer": "advanced",
    }
    logger.bind(tag=TAG).debug(f"Tavily search request | URL: {url} | payload: {payload}")
    async with httpx.AsyncClient(timeout=httpx.Timeout(15.0, connect=3.0)) as client:
        response = await client.post(url, json=payload, headers=headers)
    data = response.json()
    logger.bind(tag=TAG).debug(f"Tavily search response | status: {response.status_code} | data: {data}")

    results = data.get("results", [])
    if not results:
        return "未找到相关搜索结果。"

    answer = data.get("answer", "")
    lines = [f"【联网搜索结果】\n总结：{answer}"]
    # for i, item in enumerate(results, 1):
    #     title = item.get("title", "No title")
    #     summary = item.get("content", "")
    #     lines.append(f"{i}. Title: {title}")
    #     if summary:
    #         lines.append(f"   Summary: {summary}")

    return "\n".join(lines)


async def _search_serply(api_key: str, query: str, max_results: int) -> str:
    """Call the Serply search API"""
    url = "https://api.serply.io/v1/search"
    headers = {
        "X-Api-Key": api_key,
        "User-Agent": "xiaozhi-esp32-server",
    }
    # Serply returns at most 10 results per page, and may return slightly more than num,
    # so cut the list again here
    params = {"q": query, "num": min(max_results, 10)}
    logger.bind(tag=TAG).debug(f"Serply search request | URL: {url} | params: {params}")
    async with httpx.AsyncClient(timeout=httpx.Timeout(15.0, connect=3.0)) as client:
        response = await client.get(url, params=params, headers=headers)
    data = response.json()
    logger.bind(tag=TAG).debug(f"Serply search response | status: {response.status_code}")

    if response.status_code != 200:
        detail = data.get("detail", "") if isinstance(data, dict) else ""
        logger.bind(tag=TAG).error(
            f"Serply search failed | status: {response.status_code} | detail: {detail}"
        )
        return "联网搜索请求失败，请检查API Key是否正确。"

    results = data.get("results", [])
    if not results:
        return "未找到相关搜索结果。"

    lines = ["【联网搜索结果】"]
    for i, item in enumerate(results[:max_results], 1):
        title = item.get("title", "无标题")
        snippet = item.get("description", "")
        lines.append(f"{i}. 标题：{title}")
        if snippet:
            lines.append(f"   摘要：{snippet}")

    return "\n".join(lines)


async def _search_outcrawl(api_key: str, query: str, max_results: int) -> str:
    """Call the Outcrawl search API"""
    url = "https://api.outcrawl.ai/v1/search"
    headers = {
        "Authorization": f"Bearer {api_key}",
        "Content-Type": "application/json",
        "User-Agent": "xiaozhi-esp32-server",
    }
    # Outcrawl returns at most 20 results per request
    payload = {"query": query, "limit": max(1, min(max_results, 20))}
    logger.bind(tag=TAG).debug(f"Outcrawl search request | URL: {url} | payload: {payload}")
    async with httpx.AsyncClient(timeout=httpx.Timeout(15.0, connect=3.0)) as client:
        response = await client.post(url, json=payload, headers=headers)
    data = response.json()
    logger.bind(tag=TAG).debug(f"Outcrawl search response | status: {response.status_code}")

    if response.status_code != 200:
        # Errors have the form {"code": "...", "message": "...", "details": {}}, and
        # code is an officially guaranteed closed enum
        code = data.get("code", "") if isinstance(data, dict) else ""
        detail = data.get("message", "") if isinstance(data, dict) else ""
        logger.bind(tag=TAG).error(
            f"Outcrawl search failed | status: {response.status_code} | code: {code} | detail: {detail}"
        )
        if code == "quota_exceeded":
            # This code covers two cases: the per-minute rate limit, or used-up monthly
            # credits
            return "联网搜索被限流或额度已用完，请稍后重试或检查Outcrawl账户余额。"
        if code == "unauthorized":
            return "联网搜索请求失败，请检查API Key是否正确。"
        # Other codes (bad_request, no_capacity, search_refused, internal, and so on)
        # are mostly input problems or temporary server failures, so always suggest a
        # retry
        return "联网搜索请求失败，请稍后重试。"

    hits = data.get("hits", [])
    if not hits:
        return "未找到相关搜索结果。"

    lines = ["【联网搜索结果】"]
    for i, item in enumerate(hits[:max_results], 1):
        title = item.get("title") or "无标题"
        snippet = item.get("snippet", "")
        lines.append(f"{i}. 标题：{title}")
        if snippet:
            lines.append(f"   摘要：{snippet}")

    return "\n".join(lines)


async def _search_specstream(api_key: str, query: str, max_results: int) -> str:
    """Call the SpecStream search API"""
    url = "https://api.specstream.ai/v1/web-search"
    headers = {
        "Authorization": f"Bearer {api_key}",
        "User-Agent": "xiaozhi-esp32-server",
    }
    # Up to 10 results are billed at the base price, so num is limited to 1 to 10
    params = {"q": query, "num": max(1, min(max_results, 10))}
    logger.bind(tag=TAG).debug(f"SpecStream search request | URL: {url} | params: {params}")
    async with httpx.AsyncClient(timeout=httpx.Timeout(15.0, connect=3.0)) as client:
        response = await client.get(url, params=params, headers=headers)
    data = response.json()
    logger.bind(tag=TAG).debug(f"SpecStream search response | status: {response.status_code}")

    if response.status_code != 200:
        # Errors have the form {"error": {"code": "...", "message": "...", "details":
        # {}}}
        error = data.get("error", {}) if isinstance(data, dict) else {}
        code = error.get("code", "") if isinstance(error, dict) else ""
        detail = error.get("message", "") if isinstance(error, dict) else ""
        logger.bind(tag=TAG).error(
            f"SpecStream search failed | status: {response.status_code} | code: {code} | detail: {detail}"
        )
        if code in ("missing_api_key", "invalid_token"):
            return "联网搜索请求失败，请检查API Key是否正确。"
        if code in ("insufficient_balance", "payment_required"):
            return "联网搜索额度已用完，请检查SpecStream账户余额。"
        # For other codes (rate_limited, capacity, bad_request, and so on), always
        # suggest a retry
        return "联网搜索请求失败，请稍后重试。"

    page = data.get("data") or {}
    sources = page.get("sources", [])
    if not sources:
        return "未找到相关搜索结果。"

    lines = ["【联网搜索结果】"]
    answer = (page.get("answer") or {}).get("value", "")
    if answer:
        lines.append(f"总结：{answer}")
    for i, item in enumerate(sources[:max_results], 1):
        title = item.get("title") or "无标题"
        snippet = item.get("snippet", "")
        date = item.get("published") or ""
        lines.append(f"{i}. 标题：{title}")
        if date:
            lines.append(f"   日期：{date}")
        if snippet:
            lines.append(f"   摘要：{snippet}")

    return "\n".join(lines)


@register_function("web_search", WEB_SEARCH_FUNCTION_DESC, ToolType.SYSTEM_CTL)
async def web_search(conn: "ConnectionHandler", query: str = None):
    logger.bind(tag=TAG).info(f"web_search called | query={query}")
    if not query:
        return ActionResponse(Action.REQLLM, "请提供搜索关键词。", None)

    web_search_config = conn.config.get("plugins", {}).get("web_search", {})
    provider = web_search_config.get("provider", "").lower()
    max_results = int(web_search_config.get("max_results", 3))
    logger.bind(tag=TAG).info(f"web_search configuration | provider={provider} | max_results={max_results} | config_keys={list(web_search_config.keys())}")

    api_key = web_search_config.get("api_key", "")
    if not api_key:
        return ActionResponse(
            Action.REQLLM,
            "联网搜索功能未配置API Key，请在配置文件中填写。",
            None,
        )

    try:
        if provider == "metaso":
            result_text = await _search_metaso(api_key, query, max_results)
        elif provider == "tavily":
            result_text = await _search_tavily(api_key, query, max_results)
        elif provider == "serply":
            result_text = await _search_serply(api_key, query, max_results)
        elif provider == "outcrawl":
            result_text = await _search_outcrawl(api_key, query, max_results)
        elif provider == "specstream":
            result_text = await _search_specstream(api_key, query, max_results)
        else:
            return ActionResponse(
                Action.REQLLM,
                f"联网搜索功能未配置或配置的搜索源无效（当前：{provider}），请检查配置。",
                None,
            )
        logger.bind(tag=TAG).info(f"Search results assembled:\n{result_text}")
    except httpx.TimeoutException:
        logger.bind(tag=TAG).error("Web search request timed out")
        result_text = "联网搜索请求超时，请稍后重试。"
    except httpx.HTTPStatusError as e:
        logger.bind(tag=TAG).error(f"Web search request failed: {e}")
        result_text = "联网搜索请求失败，请稍后重试。"
    except Exception as e:
        logger.bind(tag=TAG).error(f"Web search error: {e}")
        result_text = "联网搜索出现异常，请稍后重试。"

    return ActionResponse(Action.REQLLM, result_text, None)
