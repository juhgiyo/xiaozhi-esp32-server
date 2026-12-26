"""Tests for the weather plugin's credentials, robustness, and report format.

All API calls use a fake client, without any network access.
"""
import datetime
from datetime import timedelta as _timedelta
from datetime import timezone as _timezone

import httpx
import pytest
from bs4 import BeautifulSoup

from plugins_func.functions import get_weather as weather_module
from plugins_func.register import Action


class FakeResponse:
    def __init__(self, status_code=200, payload=None, text=""):
        self.status_code = status_code
        self.payload = payload
        self.text = text

    def json(self):
        return self.payload


class FakeAsyncClient:
    """Replaces httpx.AsyncClient and records the arguments used to create the client"""

    requests = []
    responder = None
    init_kwargs = {}

    def __init__(self, *args, **kwargs):
        FakeAsyncClient.init_kwargs = kwargs

    async def __aenter__(self):
        return self

    async def __aexit__(self, *exc_info):
        return False

    async def get(self, url, params=None, headers=None):
        FakeAsyncClient.requests.append({"url": url, "params": params})
        return FakeAsyncClient.responder(url, params)


@pytest.fixture
def fake_http(monkeypatch):
    FakeAsyncClient.requests = []
    FakeAsyncClient.responder = lambda url, params: FakeResponse(payload={"code": "200"})
    FakeAsyncClient.init_kwargs = {}
    monkeypatch.setattr(httpx, "AsyncClient", FakeAsyncClient)
    return FakeAsyncClient


@pytest.fixture(autouse=True)
def clear_weather_cache():
    """The weather cache is global, so clear it to keep the result of one test out of
    the next"""
    from core.utils.cache.manager import cache_manager, CacheType

    cache_manager.clear(CacheType.WEATHER)
    yield
    cache_manager.clear(CacheType.WEATHER)


class FakeConn:
    def __init__(self, plugins=None):
        self.config = {"plugins": plugins or {}}
        self.client_ip = None


def _today():
    # Report dates use Beijing time. The expected values are computed the same way, so
    # the assertions do not depend on the server's time zone
    return weather_module.beijing_today()


def _web_page(date_text, temp_high="13°", temp_low="9°", current_time=None):
    """Build a page like the QWeather one, with the structure and wording the parser
    needs"""
    time_block = (
        f'<div class="current-weather__bg"><span class="current-time">{current_time}</span></div>'
        if current_time
        else ""
    )
    return f"""
    <html>
      <h1 class="c-submenu__location">Hangzhou</h1>
      <div class="c-city-weather-current">
        <div class="current-abstract">Cloudy</div>
        <div class="current-basic">
          <div class="current-basic___item">11KM/H NW</div>
          <div class="current-basic___item">97% Humidity</div>
          <div class="current-basic___item">Very High UV</div>
          <div class="current-basic___item">13° Feels Like</div>
          <div class="current-basic___item">9km Visibility</div>
          <div class="current-basic___item">0.0mm Precipitation</div>
          <div class="current-basic___item">1009hPa Pressure</div>
        </div>
      </div>
      {time_block}
      <div class="city-forecast-tabs">
        <div class="city-forecast-tabs__row">
          <div class="date-bg">
            <span class="date">{date_text}</span>
            <img class="icon" src="https://static.qweather.com/img/common/icon/202106d/306.png">
          </div>
          <div class="tmp-cont">
            <span class="temp">{temp_high}</span>
            <span class="temp">{temp_low}</span>
          </div>
        </div>
      </div>
    </html>
    """


# ---------------------------------------------------------------------------
# Credentials
# ---------------------------------------------------------------------------


class RecordingLogger:
    """Collects the logs, to assert that the warning contains the documentation path"""

    def __init__(self):
        self.messages = []

    def bind(self, **kwargs):
        return self

    def _record(self, message, *args, **kwargs):
        self.messages.append(str(message))

    warning = _record
    error = _record
    info = _record
    debug = _record


async def test_missing_api_key_points_at_the_application_doc():
    response = await weather_module.get_weather(
        FakeConn({"get_weather": {"api_host": "h"}}), location="No key city"
    )

    assert response.action == Action.RESPONSE
    assert response.response == (
        "The QWeather api_key is not configured. See docs/weather-integration.md for how to apply for one and enter it"
    )


async def test_missing_api_host_points_at_the_application_doc():
    response = await weather_module.get_weather(
        FakeConn({"get_weather": {"api_key": "k"}}), location="No host city"
    )

    assert response.action == Action.RESPONSE
    assert response.response == (
        "The QWeather api_host is not configured. See docs/weather-integration.md for how to find it and enter it"
    )


async def test_blank_api_key_counts_as_missing():
    response = await weather_module.get_weather(
        FakeConn({"get_weather": {"api_key": "   ", "api_host": "h"}}), location="Blank key city"
    )

    assert "The QWeather api_key is not configured" in response.response


async def test_missing_credentials_are_logged_with_the_doc_path(monkeypatch):
    """The log must say what is missing and where to apply for it, so developers can
    find the problem from the log"""
    recorder = RecordingLogger()
    monkeypatch.setattr(weather_module, "logger", recorder)

    await weather_module.get_weather(
        FakeConn({"get_weather": {"api_host": "h"}}), location="No key city"
    )

    assert recorder.messages, "Nothing was logged when the credentials were missing"
    assert any(
        "api_key" in message and "docs/weather-integration.md" in message
        for message in recorder.messages
    ), f"The warning does not say what is missing or where the documentation is: {recorder.messages}"


async def test_missing_credentials_are_not_cached():
    """The message about missing credentials must not be cached. Once they are
    configured, the whole chain must run again"""
    from core.utils.cache.manager import cache_manager, CacheType

    await weather_module.get_weather(
        FakeConn({"get_weather": {"api_host": "h"}}), location="No key city"
    )

    assert cache_manager.get(CacheType.WEATHER, "failed_weather_No key city_en_US") is None


async def test_no_credential_leaves_the_request_out(monkeypatch):
    """Without credentials the API must not be called, so the number of calls must be
    zero"""
    called = []

    async def fake_city_info(*args, **kwargs):
        called.append(1)
        return None

    monkeypatch.setattr(weather_module, "fetch_city_info", fake_city_info)

    await weather_module.get_weather(FakeConn(), location="No credentials city")

    assert called == []


# ---------------------------------------------------------------------------
# Web page parsing
# ---------------------------------------------------------------------------


def test_parse_weather_info_returns_none_when_city_name_missing():
    """Must return None when the page structure changes. If it raised, Python's message
    would be read out to the user"""
    soup = BeautifulSoup("<html><div>no city name</div></html>", "html.parser")

    assert weather_module.parse_weather_info(soup) is None


def test_parse_weather_info_returns_none_when_forecast_icon_missing():
    html = """
    <h1 class="c-submenu__location">Hangzhou</h1>
    <div class="city-forecast-tabs__row">
      <div class="date-bg"><span class="date">Today 24 Oct</span></div>
    </div>
    """
    soup = BeautifulSoup(html, "html.parser")

    assert weather_module.parse_weather_info(soup) is None


def test_parse_weather_info_returns_none_when_soup_is_missing():
    assert weather_module.parse_weather_info(None) is None


async def test_broken_web_page_gives_a_neutral_message(monkeypatch):
    async def fake_city_info(*args, **kwargs):
        return {"id": "1", "name": "Hangzhou", "fxLink": "https://example.com/x.html"}

    async def fake_weather_data(*args, **kwargs):
        return None

    async def fake_page(url):
        return BeautifulSoup("<html></html>", "html.parser")

    monkeypatch.setattr(weather_module, "fetch_city_info", fake_city_info)
    monkeypatch.setattr(weather_module, "fetch_weather_data", fake_weather_data)
    monkeypatch.setattr(weather_module, "fetch_weather_page", fake_page)

    response = await weather_module.get_weather(
        FakeConn({"get_weather": {"api_key": "k", "api_host": "h"}}), location="Changed page city"
    )

    assert response.result == "No weather data is available right now. Please try again later"
    assert "AttributeError" not in str(response.result)
    assert "NoneType" not in str(response.result)


# ---------------------------------------------------------------------------
# Report content
# ---------------------------------------------------------------------------


def test_report_carries_the_observation_time():
    report = weather_module.build_weather_report(
        {"name": "Hangzhou"},
        {"now": {"text": "Cloudy", "obsTime": "2026-10-24T09:52+08:00"}},
        {"daily": []},
    )

    assert "Observed at: 2026-10-24 09:52+08:00" in report


def test_report_falls_back_to_the_top_level_update_time():
    """Without an observation time, the top-level one is when the data was updated, so
    the label must not say observation time"""
    report = weather_module.build_weather_report(
        {"name": "Hangzhou"},
        {"updateTime": "2026-10-24T10:00+08:00", "now": {"text": "Cloudy"}},
        {"daily": []},
    )

    assert "Data updated at: 2026-10-24 10:00+08:00" in report
    assert "Observed at" not in report


def test_report_prefers_the_observation_time_over_the_update_time():
    report = weather_module.build_weather_report(
        {"name": "Hangzhou"},
        {
            "updateTime": "2026-10-24T10:00+08:00",
            "now": {"text": "Cloudy", "obsTime": "2026-10-24T09:52+08:00"},
        },
        {"daily": []},
    )

    assert "Observed at: 2026-10-24 09:52+08:00" in report
    assert "Data updated at" not in report


def test_report_without_any_time_has_no_empty_line():
    report = weather_module.build_weather_report(
        {"name": "Hangzhou"}, {"now": {"text": "Cloudy"}}, {"daily": []}
    )

    assert "Observed at" not in report
    assert "Data updated at" not in report


# ---------------------------------------------------------------------------
# Dates use Beijing time
# ---------------------------------------------------------------------------

# Time is frozen at 16:30 UTC on October 23, which is already the 24th in Beijing
FROZEN_UTC = datetime.datetime(2026, 10, 23, 16, 30, tzinfo=datetime.timezone.utc)


class FrozenDatetime(datetime.datetime):
    @classmethod
    def now(cls, tz=None):
        return FROZEN_UTC.astimezone(tz) if tz else FROZEN_UTC


class FrozenDate(datetime.date):
    """The server's local time zone is UTC, where it is still the 23rd at this moment"""

    @classmethod
    def today(cls):
        return cls(2026, 10, 23)


class FrozenDatetimeModule:
    datetime = FrozenDatetime
    date = FrozenDate
    timezone = _timezone
    timedelta = _timedelta


def test_today_follows_beijing_time_not_the_server_clock(monkeypatch):
    """When the server runs in UTC, "today" must use Beijing time, or it is off by a
    whole day before 8 a.m."""
    # The stub is fixed at the 23rd in UTC, so "today" can only come from Beijing time.
    # Using the local date by mistake would show
    monkeypatch.setattr(weather_module, "datetime", FrozenDatetimeModule)

    assert weather_module.beijing_today() == datetime.date(2026, 10, 24)
    assert (
        weather_module.format_forecast_date("2026-10-24") == "Today (Oct 24)"
    ), "It is already the next day in Beijing, but the report still says the 23rd"
    assert weather_module.format_forecast_date("2026-10-25") == "Tomorrow (Oct 25)"



# ---------------------------------------------------------------------------
# Wording on both paths
# ---------------------------------------------------------------------------


def test_forecast_date_writing_is_the_same_on_both_paths():
    today = datetime.date(2026, 10, 24)
    fmt = weather_module.format_forecast_date

    assert fmt("2026-10-24", today) == fmt("Today 24 Oct", today) == "Today (Oct 24)"
    assert fmt("2026-10-25", today) == fmt("Sun 25 Oct", today) == "Tomorrow (Oct 25)"
    assert fmt("2026-10-26", today) == "Day after tomorrow (Oct 26)"
    assert fmt("2026-10-27", today) == fmt("Tue 27 Oct", today) == "Tue (Oct 27)"

    # Around New Year: dates on the web page have no year. If this year gives a date
    # before today, it belongs to next year
    new_year_eve = datetime.date(2026, 12, 31)
    assert fmt("Fri 1 Jan", new_year_eve) == "Tomorrow (Jan 1)"
    assert fmt("2 Jan", new_year_eve) == "Day after tomorrow (Jan 2)"
    assert fmt("2027-01-01", new_year_eve) == "Tomorrow (Jan 1)"

    assert fmt("not a date", today) == "not a date"


def test_both_paths_write_the_same_date_and_units():
    today = _today()
    iso_date = today.isoformat()
    web_date = f"Today {today.day} {weather_module.MONTH_NAMES[today.month - 1]}"
    report_date = weather_module.format_forecast_date(iso_date)

    json_report = weather_module.build_weather_report(
        {"name": "Hangzhou"},
        {
            "now": {
                "text": "Cloudy",
                "temp": "13",
                "feelsLike": "13",
                "humidity": "97",
                "windDir": "NW",
                "windScale": "4",
                "vis": "9",
                "pressure": "1009",
                "precip": "0.0",
            }
        },
        {
            "daily": [
                {
                    "fxDate": iso_date,
                    "textDay": "Moderate rain",
                    "iconDay": "306",
                    "tempMax": "13",
                    "tempMin": "9",
                }
            ]
        },
    )

    parsed = weather_module.parse_weather_info(
        BeautifulSoup(_web_page(web_date), "html.parser")
    )
    web_report = weather_module.format_weather_report(*parsed)

    # The API gives the wind force, and the web page gives the wind speed
    assert "Wind force: level 4" in json_report
    assert "Wind speed: 11 km/h" in web_report
    for report in (json_report, web_report):
        assert report_date in report
        assert ", 9~13℃" in report
        assert "Visibility: 9 km" in report
        assert "Pressure: 1009 hPa" in report
        assert "Precipitation: 0.0 mm" in report
        assert "Humidity: 97%" in report
        assert "Feels like: 13℃" in report


def test_web_page_items_use_the_names_and_units_of_the_report():
    parsed = weather_module.parse_weather_info(
        BeautifulSoup(_web_page("Today 24 Oct"), "html.parser")
    )

    _, _, current_basic, _, _ = parsed
    assert current_basic["Visibility"] == "9 km"
    assert current_basic["Pressure"] == "1009 hPa"
    assert current_basic["Precipitation"] == "0.0 mm"
    assert current_basic["Humidity"] == "97%"
    assert current_basic["Feels like"] == "13℃"
    assert current_basic["Wind direction"] == "NW"
    assert current_basic["Wind speed"] == "11 km/h"
    assert current_basic["UV"] == "Very High"


def test_web_page_temperature_uses_the_same_unit_as_the_api_path():
    parsed = weather_module.parse_weather_info(
        BeautifulSoup(_web_page("Today 24 Oct"), "html.parser")
    )

    _, _, _, temps_list, _ = parsed
    assert temps_list[0][2] == "13"
    assert temps_list[0][3] == "9"


def test_web_page_carries_the_observation_time():
    """The web page path must have an observation time too, so both reports match"""
    parsed = weather_module.parse_weather_info(
        BeautifulSoup(
            _web_page("Today 24 Oct", current_time="2026-10-24 09:52"), "html.parser"
        )
    )

    assert parsed[4] == "2026-10-24 09:52"
    assert "Observed at: 2026-10-24 09:52" in weather_module.format_weather_report(*parsed)


def test_web_page_without_a_time_element_is_not_an_error():
    """If the page structure changes and the time cannot be found, treat it as missing
    without raising"""
    parsed = weather_module.parse_weather_info(
        BeautifulSoup(_web_page("Today 24 Oct"), "html.parser")
    )

    assert parsed[4] is None
    assert "Observed at" not in weather_module.format_weather_report(*parsed)


def test_parse_weather_info_returns_none_without_forecast_rows():
    """If no forecast rows are found, return None as with a missing city name, instead
    of a report with an empty forecast"""
    soup = BeautifulSoup('<h1 class="c-submenu__location">Hangzhou</h1>', "html.parser")
    assert weather_module.parse_weather_info(soup) is None


async def test_network_errors_return_none_instead_of_raising(fake_http):
    """DNS failures and refused connections must become None, use the failure cache, and
    give a neutral message, instead of reading the raw error out to the user"""

    def boom(url, params):
        raise httpx.ConnectError("DNS lookup failed")

    fake_http.responder = boom

    assert await weather_module.fetch_city_info("Hangzhou", "k", "h.example.com") is None
    assert await weather_module.fetch_weather_page("https://example.com/weather") is None


# ---------------------------------------------------------------------------
# Waiting time
# ---------------------------------------------------------------------------


async def test_web_fallback_does_not_wait_long(fake_http):
    """The web page is only a fallback and not worth a long wait"""
    fake_http.responder = lambda url, params: FakeResponse(text="<html></html>")

    await weather_module.fetch_weather_page("https://example.com/x.html")

    assert fake_http.init_kwargs["timeout"].read == 5.0


async def test_failure_is_remembered_so_the_next_ask_does_not_wait(monkeypatch):
    """While the upstream service is down, do not go through the whole chain every time"""
    calls = []

    async def fake_city_info(*args, **kwargs):
        calls.append(1)
        return None

    monkeypatch.setattr(weather_module, "fetch_city_info", fake_city_info)
    conn = FakeConn({"get_weather": {"api_key": "k", "api_host": "h"}})

    first = await weather_module.get_weather(conn, location="Failure city")
    second = await weather_module.get_weather(conn, location="Failure city")

    assert calls == [1]
    assert first.result == second.result


def test_web_fallback_uses_the_english_page():
    assert (
        weather_module.english_page_url(
            "https://www.qweather.com/weather/hangzhou-101210101.html"
        )
        == "https://www.qweather.com/en/weather/hangzhou-101210101.html"
    )
    english = "https://www.qweather.com/en/weather/paris-1B6D3.html"
    assert weather_module.english_page_url(english) == english
