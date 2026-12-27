import asyncio
import datetime
import re
import httpx
from bs4 import BeautifulSoup
from config.logger import setup_logging
from plugins_func.register import register_function, ToolType, ActionResponse, Action
from core.utils.util import get_ip_info, get_location_setting, is_openai_api
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from core.connection import ConnectionHandler

TAG = __name__
logger = setup_logging()

GET_WEATHER_FUNCTION_DESC = {
    "type": "function",
    "function": {
        "name": "get_weather",
        "description": (
            "Gets the weather for a place. The user should name a place. For example, if the user asks for the weather in Paris, the argument is Paris. "
            "If the user names a province or state, use its capital city. If the user names a place that is neither a province nor a city, use the nearest major city. "
            "Important: the 7-day forecast for the local area is already in the context. Never call this tool unless the user names another city."
        ),
        "parameters": {
            "type": "object",
            "properties": {
                "location": {
                    "type": "string",
                    "description": "Name of the place, such as Paris. Optional. Leave it out if the user gives none",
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

HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
        "(KHTML, like Gecko) Chrome/92.0.4515.107 Safari/537.36"
    )
}

# The repository no longer includes QWeather credentials. Anyone who deploys it must
# apply for their own
WEATHER_CREDENTIAL_HINT = (
    "The QWeather api_key is not configured. See docs/weather-integration.md for how to apply for one and enter it"
)
WEATHER_HOST_HINT = (
    "The QWeather api_host is not configured. See docs/weather-integration.md for how to find it and enter it"
)

# While the upstream service is down, every question would go through the whole chain
# again, and the user would wait over twenty seconds.
# A failure does not change within a short time, so remember it and answer directly
WEATHER_FAILURE_TTL = 300

WEEKDAY_NAMES = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]

# "Today" in the report is Beijing time. By default the server runs in UTC, so from
# midnight to 8 a.m. Beijing time the server is still on yesterday, and "today" would be
# off by a day.
# The time zone is created here instead of using zoneinfo: containers and Windows may
# not have tzdata
BEIJING_TZ = datetime.timezone(datetime.timedelta(hours=8))

MONTH_NAMES = (
    "Jan",
    "Feb",
    "Mar",
    "Apr",
    "May",
    "Jun",
    "Jul",
    "Aug",
    "Sep",
    "Oct",
    "Nov",
    "Dec",
)

# Parameter names on the web page differ from those in the report
ITEM_NAMES = {
    "Feels Like": "Feels like",
}

# Weather codes: https://dev.qweather.com/docs/resource/icons/#weather-icons
WEATHER_CODE_MAP = {
    "100": "Sunny",
    "101": "Cloudy",
    "102": "Few clouds",
    "103": "Partly cloudy",
    "104": "Overcast",
    "150": "Sunny",
    "151": "Cloudy",
    "152": "Few clouds",
    "153": "Partly cloudy",
    "300": "Showers",
    "301": "Heavy showers",
    "302": "Thunderstorms",
    "303": "Heavy thunderstorms",
    "304": "Thunderstorms with hail",
    "305": "Light rain",
    "306": "Moderate rain",
    "307": "Heavy rain",
    "308": "Extreme rain",
    "309": "Drizzle",
    "310": "Rainstorm",
    "311": "Heavy rainstorm",
    "312": "Severe rainstorm",
    "313": "Freezing rain",
    "314": "Light to moderate rain",
    "315": "Moderate to heavy rain",
    "316": "Heavy rain to rainstorm",
    "317": "Rainstorm to heavy rainstorm",
    "318": "Heavy to severe rainstorm",
    "350": "Showers",
    "351": "Heavy showers",
    "399": "Rain",
    "400": "Light snow",
    "401": "Moderate snow",
    "402": "Heavy snow",
    "403": "Snowstorm",
    "404": "Sleet",
    "405": "Rain and snow",
    "406": "Showers with sleet",
    "407": "Snow showers",
    "408": "Light to moderate snow",
    "409": "Moderate to heavy snow",
    "410": "Heavy snow to snowstorm",
    "456": "Showers with sleet",
    "457": "Snow showers",
    "499": "Snow",
    "500": "Mist",
    "501": "Fog",
    "502": "Haze",
    "503": "Blowing sand",
    "504": "Dust",
    "507": "Sandstorm",
    "508": "Severe sandstorm",
    "509": "Dense fog",
    "510": "Very dense fog",
    "511": "Moderate haze",
    "512": "Heavy haze",
    "513": "Severe haze",
    "514": "Heavy fog",
    "515": "Extremely dense fog",
    "900": "Hot",
    "901": "Cold",
    "999": "Unknown",
}


def format_observation_time(raw_time):
    """Observation times from the API contain a T. The report uses a space instead"""
    if not raw_time:
        return None
    return str(raw_time).replace("T", " ", 1)


def beijing_today(now=None):
    """
    Today's date in Beijing time

    The server's local time zone is not reliable: the default deployment uses UTC, so
    from midnight to 8 a.m. Beijing time the server is still on yesterday, and "today"
    would be off by a day.
    """
    if now is None:
        now = datetime.datetime.now(datetime.timezone.utc)
    if now.tzinfo is None:
        now = now.replace(tzinfo=datetime.timezone.utc)
    return now.astimezone(BEIJING_TZ).date()


def format_forecast_date(raw_date, today=None):
    """
    Normalize forecast dates to today/tomorrow/the day after tomorrow, or the day of the
    week plus the date

    The API returns dates like 2026-10-24, and the web page writes "Today 24 Oct". If
    each path used its own format, users could not tell that it is the same data, so one
    format is used: "Today (Oct 24)".
    """
    if not raw_date:
        return raw_date
    text = str(raw_date).strip()
    today = today or beijing_today()

    iso = re.fullmatch(r"(\d{4})-(\d{1,2})-(\d{1,2})", text)
    if iso:
        year = int(iso.group(1))
        month = int(iso.group(2))
        day = int(iso.group(3))
    else:
        found = re.search(r"(\d{1,2})\s+([A-Z][a-z]{2})", text)
        if not found or found.group(2) not in MONTH_NAMES:
            return text
        year = today.year
        month = MONTH_NAMES.index(found.group(2)) + 1
        day = int(found.group(1))

    try:
        date_value = datetime.date(year, month, day)
    except ValueError:
        return text

    # Dates on the web page have no year. Around New Year, a date built with this year
    # may be before today. If so, it belongs to next year
    if not iso and date_value < today:
        try:
            date_value = datetime.date(year + 1, month, day)
        except ValueError:
            return text

    delta = (date_value - today).days
    if delta == 0:
        prefix = "Today"
    elif delta == 1:
        prefix = "Tomorrow"
    elif delta == 2:
        prefix = "Day after tomorrow"
    else:
        prefix = WEEKDAY_NAMES[date_value.weekday()]
    return f"{prefix} ({MONTH_NAMES[month - 1]} {day})"


def normalize_unit(value):
    """Separate the number and unit as in the API report: 9km becomes 9 km, and 13°
    becomes 13℃. Other text is returned unchanged"""
    if value is None:
        return None
    text = str(value).strip()
    matched = re.fullmatch(r"(-?\d+(?:\.\d+)?)\s*(km|mm|hPa|°)", text)
    if not matched:
        return text
    number, unit = matched.groups()
    return f"{number}℃" if unit == "°" else f"{number} {unit}"


def normalize_temperature(value):
    """Keep only the temperature value. The report writes the unit once"""
    if value is None:
        return None
    matched = re.match(r"-?\d+(?:\.\d+)?", str(value).strip())
    return matched.group(0) if matched else None


def normalize_wind_scale(value):
    """Normalize wind force to a form with a unit, such as level 3"""
    if value is None:
        return None
    text = str(value).strip()
    return f"level {text}" if text else text


def english_page_url(url):
    """Address of the English version of a QWeather web page"""
    return re.sub(r"(qweather\.com)/weather/", r"\1/en/weather/", url, count=1)


async def fetch_city_info(location, api_key, api_host):
    url = f"https://{api_host}/geo/v2/city/lookup"
    try:
        async with httpx.AsyncClient(timeout=httpx.Timeout(5.0, connect=3.0)) as client:
            response = await client.get(
                url,
                params={
                    "key": api_key,
                    "location": location,
                    "lang": "en",
                    "number": 1,
                },
                headers=HEADERS,
            )
    except Exception as e:
        logger.bind(tag=TAG).warning(f"Failed to look up the weather city: {e}")
        return None
    try:
        data = response.json()
    except ValueError:
        logger.bind(tag=TAG).error(
            f"Failed to look up the weather city: HTTP {response.status_code} returned content that is not JSON"
        )
        return None
    if not isinstance(data, dict):
        logger.bind(tag=TAG).error("Failed to look up the weather city: the response is not a JSON object")
        return None
    if response.status_code != 200 or data.get("code") != "200":
        logger.bind(tag=TAG).error(
            f"Failed to look up the weather city: HTTP {response.status_code}, code {data.get('code')}"
        )
        return None
    return data.get("location", [])[0] if data.get("location") else None


async def fetch_weather_data(city_info, api_key, api_host):
    location_id = city_info.get("id")
    if not location_id:
        return None

    base_url = f"https://{api_host}/v7/weather"
    params = {"key": api_key, "location": location_id, "lang": "en"}

    async def request(client, endpoint):
        response = await client.get(f"{base_url}/{endpoint}", params=params, headers=HEADERS)
        try:
            data = response.json()
        except ValueError:
            return None
        if response.status_code != 200 or data.get("code") != "200":
            logger.bind(tag=TAG).error(
                f"Failed to get weather data: endpoint={endpoint} HTTP {response.status_code}, code {data.get('code')}"
            )
            return None
        return data

    try:
        async with httpx.AsyncClient(timeout=httpx.Timeout(8.0, connect=3.0)) as client:
            now, daily = await asyncio.gather(
                request(client, "now"), request(client, "7d")
            )
    except Exception as e:
        logger.bind(tag=TAG).warning(f"The weather JSON API failed, trying the web page: {e}")
        return None
    if now is None or daily is None:
        return None
    return now, daily


def format_weather_report(
    city_name,
    current_text,
    current_basic,
    temps_list,
    observed_at=None,
    data_updated_at=None,
):
    """Both paths use the same report template, so dates and units match"""
    weather_report = f"Location: {city_name}\n\nCurrent weather: {current_text}\n"
    if observed_at:
        weather_report += f"Observed at: {observed_at}\n"
    elif data_updated_at:
        # The top-level one is when the API data was updated, not the observation time,
        # so the label must say so
        weather_report += f"Data updated at: {data_updated_at}\n"

    if current_basic:
        weather_report += "Details:\n"
        weather_report += "".join(
            f"  · {key}: {value}\n" for key, value in current_basic.items()
        )

    weather_report += "\nForecast for the next 7 days:\n"
    weather_report += "".join(
        f"{date}: {weather}, {low}~{high}℃\n"
        for date, weather, high, low in temps_list
    )
    weather_report += "\n(For the weather on a specific day, tell me the date)"
    return weather_report


def build_weather_report(city_info, now_data, daily_data):
    city_name = city_info.get("name") or city_info.get("adm2") or "Unknown location"
    now = now_data.get("now", {})

    current_basic = {
        "Temperature": f"{now['temp']}℃" if now.get("temp") is not None else None,
        "Feels like": f"{now['feelsLike']}℃" if now.get("feelsLike") is not None else None,
        "Humidity": f"{now['humidity']}%" if now.get("humidity") is not None else None,
        "Wind direction": now.get("windDir"),
        "Wind force": normalize_wind_scale(now.get("windScale")),
        "Visibility": f"{now['vis']} km" if now.get("vis") is not None else None,
        "Pressure": f"{now['pressure']} hPa" if now.get("pressure") is not None else None,
        "Precipitation": f"{now['precip']} mm" if now.get("precip") is not None else None,
    }
    current_basic = {key: value for key, value in current_basic.items() if value}

    temps_list = []
    for item in daily_data.get("daily", [])[:7]:
        date = format_forecast_date(item.get("fxDate") or "Unknown date")
        weather = item.get("textDay") or WEATHER_CODE_MAP.get(item.get("iconDay"), "Unknown")
        high = normalize_temperature(item.get("tempMax")) or "Unknown"
        low = normalize_temperature(item.get("tempMin")) or "Unknown"
        temps_list.append((date, weather, high, low))

    # The observation time is in now.obsTime. The top-level update time is used only if
    # it is missing.
    # They mean different things, so they have separate labels
    observed_at = format_observation_time(now.get("obsTime"))
    data_updated_at = format_observation_time(now_data.get("updateTime"))
    return format_weather_report(
        city_name,
        now.get("text", "Unknown"),
        current_basic,
        temps_list,
        observed_at,
        data_updated_at,
    )


async def fetch_weather_page(url):
    try:
        async with httpx.AsyncClient(
            timeout=httpx.Timeout(5.0, connect=3.0), follow_redirects=True
        ) as client:
            response = await client.get(url, headers=HEADERS)
    except Exception as e:
        logger.bind(tag=TAG).warning(f"Failed to get the weather web page: {e}")
        return None
    return BeautifulSoup(response.text, "html.parser") if response.status_code == 200 else None


def parse_weather_info(soup):
    """
    Parse the weather on the QWeather web page

    If the page structure changes and elements cannot be found, returns None. If an
    exception were raised, Python's message would be read out to the user as the reply,
    which sounds like a system error.
    """
    if soup is None:
        return None

    city_element = soup.select_one("h1.c-submenu__location")
    if city_element is None:
        logger.bind(tag=TAG).warning("Failed to parse the weather web page: city name not found")
        return None
    city_name = city_element.get_text(strip=True)

    current_abstract = soup.select_one(".c-city-weather-current .current-abstract")
    current_abstract = (
        " ".join(current_abstract.get_text().split()) if current_abstract else "Unknown"
    )

    current_basic = {}
    for item in soup.select(
        ".c-city-weather-current .current-basic .current-basic___item"
    ):
        text = item.get_text(strip=True, separator=" ")
        if text.endswith(" UV"):
            current_basic["UV"] = text[: -len(" UV")]
            continue
        parts = text.split(" ", 1)
        if len(parts) == 2:
            value, key = parts
            # Wind speed and direction are in one item, such as "11KM/H N"
            wind_speed = re.fullmatch(r"(\d+(?:\.\d+)?)km/h", value, re.IGNORECASE)
            if wind_speed:
                current_basic["Wind direction"] = key
                current_basic["Wind speed"] = f"{wind_speed.group(1)} km/h"
                continue
            key = ITEM_NAMES.get(key, key)
            value = normalize_unit(value)
            if not value or value == "0":
                continue
            current_basic[key] = value

    # The current time shown on the web page. If not found, treat it as missing. A
    # changed page structure must not raise an exception
    observed_at = None
    time_element = soup.select_one(".current-weather__bg .current-time")
    if time_element is not None:
        observed_at = time_element.get_text(strip=True) or None

    temps_list = []
    for row in soup.select(".city-forecast-tabs__row")[:7]:  # Take the first 7 days
        date_element = row.select_one(".date-bg .date")
        icon_element = row.select_one(".date-bg .icon")
        if date_element is None or icon_element is None:
            logger.bind(tag=TAG).warning("Failed to parse the weather web page: a forecast row has no date or icon")
            return None
        icon_src = icon_element.get("src")
        if not icon_src:
            logger.bind(tag=TAG).warning("Failed to parse the weather web page: a forecast row icon has no address")
            return None
        weather_code = icon_src.split("/")[-1].split(".")[0]
        weather = WEATHER_CODE_MAP.get(weather_code, "Unknown")
        temps = [span.get_text(strip=True) for span in row.select(".tmp-cont .temp")]
        high_temp, low_temp = (temps[0], temps[-1]) if len(temps) >= 2 else (None, None)
        temps_list.append(
            (
                format_forecast_date(date_element.get_text(" ", strip=True)),
                weather,
                normalize_temperature(high_temp) or "Unknown",
                normalize_temperature(low_temp) or "Unknown",
            )
        )

    if not temps_list:
        logger.bind(tag=TAG).warning("Failed to parse the weather web page: no forecast rows found")
        return None

    return city_name, current_abstract, current_basic, temps_list, observed_at


@register_function("get_weather", GET_WEATHER_FUNCTION_DESC, ToolType.SYSTEM_CTL)
async def get_weather(conn: "ConnectionHandler", location: str = None, lang: str = "en_US"):
    from core.utils.cache.manager import cache_manager, CacheType

    weather_config = conn.config.get("plugins", {}).get("get_weather", {})
    api_key = str(weather_config.get("api_key") or "").strip()
    api_host = str(weather_config.get("api_host") or "").strip()
    default_location = weather_config.get("default_location", "Guangzhou")
    client_ip = conn.client_ip

    # Without credentials no data can be fetched, so tell the user to apply for them
    # instead of calling the API with an empty key.
    # Developers must hear this message word for word: if the LLM rephrased it, the
    # documentation path would be lost
    if not api_key:
        logger.bind(tag=TAG).warning(
            "QWeather api_key is not configured, the weather plugin cannot get data. "
            "For how to apply and configure it, see the API Key application guide in docs/weather-integration.md"
        )
        return ActionResponse(Action.RESPONSE, None, WEATHER_CREDENTIAL_HINT)
    if not api_host:
        logger.bind(tag=TAG).warning(
            "QWeather api_host is not configured, the weather plugin cannot get data. "
            "For how to apply and configure it, see the API Key application guide in docs/weather-integration.md"
        )
        return ActionResponse(Action.RESPONSE, None, WEATHER_HOST_HINT)

    # Prefer the location given by the user
    if not location:
        location = get_location_setting(conn.config, "city")
    if not location:
        # Look up the city from the client's IP, except for OpenAI agents: the lookup sends
        # the IP address to a third party
        if client_ip and not is_openai_api(conn.config):
            # Try the cached city of this IP first
            cached_ip_info = cache_manager.get(CacheType.IP_INFO, client_ip)
            if cached_ip_info:
                location = cached_ip_info.get("city")
            else:
                # Not cached, so call the API
                # get_ip_info makes a synchronous requests call, so run it in a thread
                # pool to avoid blocking the main event loop
                ip_info = await asyncio.to_thread(get_ip_info, client_ip, logger)
                if ip_info:
                    cache_manager.set(CacheType.IP_INFO, client_ip, ip_info)
                    location = ip_info.get("city")

            if not location:
                location = default_location
        else:
            # No IP, so use the default location
            location = default_location
    # Try to get the complete weather report from the cache
    weather_cache_key = f"full_weather_{location}_{lang}"
    failure_cache_key = f"failed_weather_{location}_{lang}"
    cached_weather_report = cache_manager.get(CacheType.WEATHER, weather_cache_key)
    if cached_weather_report:
        return ActionResponse(Action.REQLLM, cached_weather_report, None)
    # If it has just failed, do not go through the chain again. The user cannot wait
    # that long
    cached_failure = cache_manager.get(CacheType.WEATHER, failure_cache_key)
    if cached_failure:
        return ActionResponse(Action.REQLLM, cached_failure, None)

    # Not cached, so get live weather data
    city_info = await fetch_city_info(location, api_key, api_host)
    if not city_info:
        message = f"The weather for {location} is not available right now (the city was not found or the weather service is down). Please try again later"
        cache_manager.set(
            CacheType.WEATHER, failure_cache_key, message, ttl=WEATHER_FAILURE_TTL
        )
        return ActionResponse(Action.REQLLM, message)
    weather_data = await fetch_weather_data(city_info, api_key, api_host)
    if weather_data:
        weather_report = build_weather_report(city_info, *weather_data)
    else:
        fx_link = city_info.get("fxLink")
        soup = await fetch_weather_page(english_page_url(fx_link)) if fx_link else None
        parsed = parse_weather_info(soup)
        if not parsed:
            message = "No weather data is available right now. Please try again later"
            cache_manager.set(
                CacheType.WEATHER, failure_cache_key, message, ttl=WEATHER_FAILURE_TTL
            )
            return ActionResponse(Action.REQLLM, message)
        city_name, current_abstract, current_basic, temps_list, observed_at = parsed
        weather_report = format_weather_report(
            city_name, current_abstract, current_basic, temps_list, observed_at
        )

    # Cache the complete weather report
    cache_manager.set(CacheType.WEATHER, weather_cache_key, weather_report)

    return ActionResponse(Action.REQLLM, weather_report, None)
