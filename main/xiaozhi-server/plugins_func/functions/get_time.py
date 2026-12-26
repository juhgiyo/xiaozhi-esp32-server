from datetime import datetime
import cnlunar
from core.utils.current_time import ZODIAC_NAMES, format_lunar_date
from plugins_func.register import register_function, ToolType, ActionResponse, Action

get_lunar_function_desc = {
    "type": "function",
    "function": {
        "name": "get_lunar",
        "description": (
            "Gets lunar calendar and Chinese almanac information for a specific date. "
            "The user can say what to look up, such as the lunar date, heavenly stems and earthly branches, solar terms, Chinese zodiac, constellation, eight characters, or what is favorable or to be avoided. "
            "If nothing specific is asked, look up the stem-branch year and the lunar date. "
            "For basic questions such as 'what is the lunar date today', use the information in the context directly and do not call this tool."
        ),
        "parameters": {
            "type": "object",
            "properties": {
                "date": {
                    "type": "string",
                    "description": "Date to look up, in the format YYYY-MM-DD, such as 2024-01-01. The current date is used if omitted",
                },
                "query": {
                    "type": "string",
                    "description": "What to look up, such as the lunar date, heavenly stems and earthly branches, holidays, solar terms, Chinese zodiac, constellation, eight characters, or what is favorable or to be avoided",
                },
            },
            "required": [],
        },
    },
}


@register_function("get_lunar", get_lunar_function_desc, ToolType.WAIT)
def get_lunar(date=None, query=None):
    """
    Gets today's lunar date and almanac information: heavenly stems and earthly
    branches, solar terms, zodiac, constellation, eight characters, and what is
    favorable or to be avoided
    """
    from core.utils.cache.manager import cache_manager, CacheType

    # Use the given date if there is one, otherwise today
    if date:
        try:
            now = datetime.strptime(date, "%Y-%m-%d")
        except ValueError:
            return ActionResponse(
                Action.REQLLM,
                f"The date format is wrong. Use the format YYYY-MM-DD, such as 2024-01-01",
                None,
            )
    else:
        now = datetime.now()

    current_date = now.strftime("%Y-%m-%d")

    # If query is None, use the default text
    if query is None:
        query = "the stem-branch year and the lunar date"

    # Try to get the lunar information from the cache
    lunar_cache_key = f"lunar_info_{current_date}"
    cached_lunar_info = cache_manager.get(CacheType.LUNAR, lunar_cache_key)
    if cached_lunar_info:
        return ActionResponse(Action.REQLLM, cached_lunar_info, None)

    response_text = f"Answer the user's question with the information below, and give the information related to {query}. Some values are in Chinese. Translate them into the language of your reply:\n"

    lunar = cnlunar.Lunar(now, godType="8char")
    response_text += (
        "Lunar calendar:\n"
        + format_lunar_date(lunar)
        + "\n"
        + "Stems and branches: year %s, month %s, day %s\n" % (lunar.year8Char, lunar.month8Char, lunar.day8Char)
        + "Chinese zodiac: %s\n" % ZODIAC_NAMES.get(lunar.chineseYearZodiac, lunar.chineseYearZodiac)
        + "Eight characters: %s\n"
        % (
            " ".join(
                [lunar.year8Char, lunar.month8Char, lunar.day8Char, lunar.twohour8Char]
            )
        )
        + "Holidays today: %s\n"
        % (
            ",".join(
                filter(
                    None,
                    (
                        lunar.get_legalHolidays(),
                        lunar.get_otherHolidays(),
                        lunar.get_otherLunarHolidays(),
                    ),
                )
            )
        )
        + "Solar term today: %s\n" % (lunar.todaySolarTerms)
        + "Next solar term: %s %s-%s-%s\n"
        % (
            lunar.nextSolarTerm,
            lunar.nextSolarTermYear,
            lunar.nextSolarTermDate[0],
            lunar.nextSolarTermDate[1],
        )
        + "Solar terms this year: %s\n"
        % (
            ", ".join(
                [
                    f"{term}({date[0]}-{date[1]})"
                    for term, date in lunar.thisYearSolarTermsDic.items()
                ]
            )
        )
        + "Zodiac clash: %s\n" % (lunar.chineseZodiacClash)
        + "Constellation: %s\n" % (lunar.starZodiac)
        + "Nayin element: %s\n" % lunar.get_nayin()
        + "Pengzu taboos: %s\n" % (lunar.get_pengTaboo(delimit=", "))
        + "Day officer: %s\n" % lunar.get_today12DayOfficer()[0]
        + "Day god: %s (%s)\n"
        % (lunar.get_today12DayOfficer()[1], lunar.get_today12DayOfficer()[2])
        + "Lunar mansion: %s\n" % lunar.get_the28Stars()
        + "Directions of the lucky gods: %s\n" % " ".join(lunar.get_luckyGodsDirection())
        + "Fetal god today: %s\n" % lunar.get_fetalGod()
        + "Favorable: %s\n" % ", ".join(lunar.goodThing[:10])
        + "To be avoided: %s\n" % ", ".join(lunar.badThing[:10])
        + "(By default, give the stem-branch year and the lunar date. Mention what is favorable or to be avoided only if the user asks for it)"
    )

    # Cache the lunar information
    cache_manager.set(CacheType.LUNAR, lunar_cache_key, response_text)

    return ActionResponse(Action.REQLLM, response_text, None)
