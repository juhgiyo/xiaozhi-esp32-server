"""
Time utilities
Provides one way to get the time
"""

import cnlunar
from datetime import datetime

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


def get_current_time() -> str:
    """
    Get the current time as a string (format: HH:MM)
    """
    return datetime.now().strftime("%H:%M")


def get_current_date() -> str:
    """
    Get today's date as a string (format: YYYY-MM-DD)
    """
    return datetime.now().strftime("%Y-%m-%d")


def get_current_weekday() -> str:
    """
    Get today's day of the week
    """
    return WEEKDAY_NAMES[datetime.now().weekday()]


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


def get_current_lunar_date() -> str:
    """
    Get the lunar date as a string
    """
    try:
        now = datetime.now()
        today_lunar = cnlunar.Lunar(now, godType="8char")
        return format_lunar_date(today_lunar)
    except Exception:
        return "Could not get the lunar date"


def get_current_time_info() -> tuple:
    """
    Get the current time information
    Returns: (current time, today's date, day of the week, lunar date)
    """
    current_time = get_current_time()
    today_date = get_current_date()
    today_weekday = get_current_weekday()
    lunar_date = get_current_lunar_date()
    
    return current_time, today_date, today_weekday, lunar_date
