import random
import httpx
import xml.etree.ElementTree as ET
from bs4 import BeautifulSoup
from config.logger import setup_logging
from plugins_func.register import register_function, ToolType, ActionResponse, Action
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from core.connection import ConnectionHandler


TAG = __name__
logger = setup_logging()

GET_NEWS_FROM_CHINANEWS_FUNCTION_DESC = {
    "type": "function",
    "function": {
        "name": "get_news_from_chinanews",
        "description": (
            "Call this when the user asks to see or hear the news (such as 'give me a news story' or 'what is in the news today'). "
            "The user can name a type of news, such as society, world, or finance. "
            "If none is given, society news is read out."
        ),
        "parameters": {
            "type": "object",
            "properties": {
                "category": {
                    "type": "string",
                    "description": "News category: society, world, or finance. Optional. The default category is used if omitted",
                },
                "detail": {
                    "type": "boolean",
                    "description": "Whether to get the full content, false by default. If true, gets the full content of the previous news item",
                },
                "lang": {
                    "type": "string",
                    "description": "Code of the language the user speaks, such as en_US/zh_CN/zh_HK/ja_JP. Default: en_US",
                },
            },
            "required": ["lang"],
        },
    },
}


async def fetch_news_from_rss(rss_url):
    """Get the news list from an RSS source"""
    try:
        async with httpx.AsyncClient(timeout=httpx.Timeout(5.0, connect=3.0)) as client:
            response = await client.get(rss_url)

        # Parse the XML
        root = ET.fromstring(response.content)

        # Find all item elements (news entries)
        news_items = []
        for item in root.findall(".//item"):
            title = (
                item.find("title").text if item.find("title") is not None else "No title"
            )
            link = item.find("link").text if item.find("link") is not None else "#"
            description = (
                item.find("description").text
                if item.find("description") is not None
                else "No description"
            )
            pubDate = (
                item.find("pubDate").text
                if item.find("pubDate") is not None
                else "Unknown time"
            )

            news_items.append(
                {
                    "title": title,
                    "link": link,
                    "description": description,
                    "pubDate": pubDate,
                }
            )

        return news_items
    except Exception as e:
        logger.bind(tag=TAG).error(f"Failed to get RSS news: {e}")
        return []


async def fetch_news_detail(url):
    """Get the content of a news page for summarizing"""
    try:
        async with httpx.AsyncClient(timeout=httpx.Timeout(10.0, connect=3.0)) as client:
            response = await client.get(url)

        soup = BeautifulSoup(response.content, "html.parser")

        # Try to extract the article text (the selectors need to be adjusted to the
        # actual site)
        content_div = soup.select_one(
            ".content_desc, .content, article, .article-content"
        )
        if content_div:
            paragraphs = content_div.find_all("p")
            content = "\n".join(
                [p.get_text().strip() for p in paragraphs if p.get_text().strip()]
            )
            return content
        else:
            # If no specific content area is found, try to get all paragraphs
            paragraphs = soup.find_all("p")
            content = "\n".join(
                [p.get_text().strip() for p in paragraphs if p.get_text().strip()]
            )
            return content[:2000]  # Limit the length
    except Exception as e:
        logger.bind(tag=TAG).error(f"Failed to get the news details: {e}")
        return "Could not get the full content"


def map_category(category_text):
    """Map a category in English or Chinese to a category key in the config file"""
    if not category_text:
        return None

    # Category mapping. Supports society, world, and finance news. For more types, see
    # the config file
    category_map = {
        # Society news
        "society": "society_rss_url",
        "social": "society_rss_url",
        "社会": "society_rss_url",
        "社会新闻": "society_rss_url",
        # World news
        "world": "world_rss_url",
        "international": "world_rss_url",
        "国际": "world_rss_url",
        "国际新闻": "world_rss_url",
        # Finance news
        "finance": "finance_rss_url",
        "financial": "finance_rss_url",
        "business": "finance_rss_url",
        "economy": "finance_rss_url",
        "财经": "finance_rss_url",
        "财经新闻": "finance_rss_url",
        "金融": "finance_rss_url",
        "经济": "finance_rss_url",
    }

    # Convert to lowercase and remove spaces
    normalized_category = category_text.lower().strip().removesuffix("news").strip()

    # Return the mapped value, or the original input if nothing matches
    return category_map.get(normalized_category, category_text)


@register_function(
    "get_news_from_chinanews",
    GET_NEWS_FROM_CHINANEWS_FUNCTION_DESC,
    ToolType.SYSTEM_CTL,
)
async def get_news_from_chinanews(
    conn: "ConnectionHandler",
    category: str = None,
    detail: bool = False,
    lang: str = "en_US",
):
    """Get the news and pick a random item to read out, or get the details of the
    previous item"""
    try:
        # If detail is True, get the details of the previous item
        if detail:
            if (
                not hasattr(conn, "last_news_link")
                or not conn.last_news_link
                or "link" not in conn.last_news_link
            ):
                return ActionResponse(
                    Action.REQLLM,
                    "Sorry, no recent news item was found. Get a news item first.",
                    None,
                )

            link = conn.last_news_link.get("link")
            title = conn.last_news_link.get("title", "Unknown title")

            if link == "#":
                return ActionResponse(
                    Action.REQLLM, "Sorry, this news item has no link to its full content.", None
                )

            logger.bind(tag=TAG).debug(f"Getting news details: {title}, URL={link}")

            # Get the news details
            detail_content = await fetch_news_detail(link)

            if not detail_content or detail_content == "Could not get the full content":
                return ActionResponse(
                    Action.REQLLM,
                    f"Sorry, the full content of “{title}” could not be retrieved. The link may have expired or the website may have changed.",
                    None,
                )

            # Build the detailed report
            detail_report = (
                f"Use the data below to answer the user's request for news details, in the language {lang}. Translate the title and content if they are in another language:\n\n"
                f"News title: {title}\n"
                f"Full content: {detail_content}\n\n"
                f"(Summarize the news above, pick out the key information, and tell it to the user in a natural, fluent way. "
                f"Do not mention that it is a summary. Tell it like a complete news story)"
            )

            return ActionResponse(Action.REQLLM, detail_report, None)

        # Otherwise, get the news list and pick a random item
        # Get the RSS URL from the configuration
        rss_config = conn.config.get("plugins", {}).get("get_news_from_chinanews", {})
        default_rss_url = rss_config.get(
            "default_rss_url", "https://www.chinanews.com.cn/rss/society.xml"
        )

        # Map the category entered by the user to a category key in the configuration
        mapped_category = map_category(category)

        # If a category is given, try to get its URL from the configuration
        rss_url = default_rss_url
        if mapped_category and mapped_category in rss_config:
            rss_url = rss_config[mapped_category]

        logger.bind(tag=TAG).info(
            f"Getting news: original category={category}, mapped category={mapped_category}, URL={rss_url}"
        )

        # Get the news list
        news_items = await fetch_news_from_rss(rss_url)

        if not news_items:
            return ActionResponse(
                Action.REQLLM, "Sorry, no news could be retrieved. Please try again later.", None
            )

        # Pick a random news item
        selected_news = random.choice(news_items)

        # Save the current news link on the connection object, so its details can be
        # requested later
        if not hasattr(conn, "last_news_link"):
            conn.last_news_link = {}
        conn.last_news_link = {
            "link": selected_news.get("link", "#"),
            "title": selected_news.get("title", "Unknown title"),
        }

        # Build the news report
        news_report = (
            f"Use the data below to answer the user's request for news, in the language {lang}. Translate the title and content if they are in another language:\n\n"
            f"News title: {selected_news['title']}\n"
            f"Published: {selected_news['pubDate']}\n"
            f"News content: {selected_news['description']}\n"
            f"(Tell the user this news item in a natural, fluent way. You may summarize it. "
            f"Read out only the news, without anything extra. "
            f"If the user wants more, tell them they can say 'tell me more about this story')"
        )

        return ActionResponse(Action.REQLLM, news_report, None)

    except Exception as e:
        logger.bind(tag=TAG).error(f"Error while getting news: {e}")
        return ActionResponse(
            Action.REQLLM, "Sorry, an error occurred while getting the news. Please try again later.", None
        )
