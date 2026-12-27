"""
Time utilities
Provides one way to get the time
"""

import cnlunar
from datetime import datetime
from zoneinfo import ZoneInfo

from config.logger import setup_logging

TAG = __name__
logger = setup_logging()

WEEKDAY_NAMES = (
    "Monday",
    "Tuesday",
    "Wednesday",
    "Thursday",
    "Friday",
    "Saturday",
    "Sunday",
)

ZODIAC_NAMES = {
    "鼠": "Rat",
    "牛": "Ox",
    "虎": "Tiger",
    "兔": "Rabbit",
    "龙": "Dragon",
    "蛇": "Snake",
    "马": "Horse",
    "羊": "Goat",
    "猴": "Monkey",
    "鸡": "Rooster",
    "狗": "Dog",
    "猪": "Pig",
}


def get_now(timezone: str = "") -> datetime:
    """
    Get the current time in a time zone such as "Asia/Seoul", or in the time zone of the
    server if none is given. The result has no tzinfo
    """
    if timezone:
        try:
            return datetime.now(ZoneInfo(timezone)).replace(tzinfo=None)
        except (KeyError, ValueError, OSError):
            logger.bind(tag=TAG).warning(
                f"Unknown time zone {timezone!r}, using the time zone of the server"
            )
    return datetime.now()


def get_valid_timezone(timezone: str) -> str:
    """Return the time zone name, or "" if there is no such time zone"""
    try:
        return ZoneInfo(timezone).key if timezone else ""
    except (KeyError, ValueError, OSError):
        return ""


def get_current_time(timezone: str = "") -> str:
    """
    Get the current time as a string (format: HH:MM)
    """
    return get_now(timezone).strftime("%H:%M")


def get_current_date(timezone: str = "") -> str:
    """
    Get today's date as a string (format: YYYY-MM-DD)
    """
    return get_now(timezone).strftime("%Y-%m-%d")


def get_current_weekday(timezone: str = "") -> str:
    """
    Get today's day of the week
    """
    return WEEKDAY_NAMES[get_now(timezone).weekday()]


def format_lunar_date(lunar) -> str:
    """
    Format a cnlunar date in English, such as
    "Year of the Snake (2025), leap month 6, day 8"
    """
    zodiac = ZODIAC_NAMES.get(lunar.chineseYearZodiac, lunar.chineseYearZodiac)
    leap = "leap " if lunar.isLunarLeapMonth else ""
    return (
        f"Year of the {zodiac} ({lunar.lunarYear}), "
        f"{leap}month {lunar.lunarMonth}, day {lunar.lunarDay}"
    )


def get_current_lunar_date(timezone: str = "") -> str:
    """
    Get the lunar date as a string
    """
    try:
        now = get_now(timezone)
        today_lunar = cnlunar.Lunar(now, godType="8char")
        return format_lunar_date(today_lunar)
    except Exception:
        return "Could not get the lunar date"


def get_current_time_info(timezone: str = "") -> tuple:
    """
    Get the current time information
    Returns: (current time, today's date, day of the week, lunar date)
    """
    current_time = get_current_time(timezone)
    today_date = get_current_date(timezone)
    today_weekday = get_current_weekday(timezone)
    lunar_date = get_current_lunar_date(timezone)
    
    return current_time, today_date, today_weekday, lunar_date
