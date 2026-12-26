"""append_devices_to_prompt: devices can be a list or one string, and both can be added
to the prompt.

The config.yaml example and the mobile console give a list, which used to raise can only
concatenate str (not "list") to str. The device list never reached the prompt, so the
model had to guess the entity_id.
"""
import pytest

import plugins_func.functions.hass_state  # noqa: F401  registers the hass_state module and fills module_func_map
from plugins_func.functions.hass_init import append_devices_to_prompt, initialize_hass_handler

HEADER = "\nThese are the smart devices in my home (location, device name, entity_id), which can be controlled through Home Assistant\n"
BASE_PROMPT = "You are Xiaozhi."


class FakeDialogue:
    def __init__(self):
        self.system_messages = []

    def update_system_message(self, prompt):
        self.system_messages.append(prompt)


class FakeConn:
    def __init__(self, plugin, source="home_assistant", functions=("hass_get_state", "hass_set_state")):
        self.intent_type = "function_call"
        self.config = {
            "selected_module": {"Intent": "function_call"},
            "Intent": {"function_call": {"functions": list(functions)}},
            "plugins": {source: plugin},
        }
        self.prompt = BASE_PROMPT
        self.dialogue = FakeDialogue()


def _plugin(**extra):
    return {"base_url": "http://homeassistant.local:8123", "api_key": "test-token", **extra}


def test_list_devices_one_per_line():
    conn = FakeConn(_plugin(devices=[
        "Living room,Toy lamp,switch.toy_lamp",
        " Bedroom,Desk lamp,switch.desk_lamp ",
        "",
    ]))
    append_devices_to_prompt(conn)
    expected = BASE_PROMPT + HEADER + "Living room,Toy lamp,switch.toy_lamp\nBedroom,Desk lamp,switch.desk_lamp\n"
    assert conn.prompt == expected
    assert conn.dialogue.system_messages == [expected]


def test_string_devices_kept_as_is():
    # The web console and the HA integration docs give one string
    devices = "Living room,Toy lamp,switch.toy_lamp;\nBedroom,Desk lamp,switch.desk_lamp;"
    conn = FakeConn(_plugin(devices=devices))
    append_devices_to_prompt(conn)
    assert conn.prompt == BASE_PROMPT + HEADER + devices + "\n"


def test_mobile_console_hass_state_list():
    # The plugin configuration key sent by the console is hass_state. The mobile app
    # splits the array field into a list by line
    conn = FakeConn(_plugin(devices=["Living room,Toy lamp,switch.toy_lamp"]), source="hass_state")
    append_devices_to_prompt(conn)
    assert conn.prompt.endswith(HEADER + "Living room,Toy lamp,switch.toy_lamp\n")


def test_module_name_in_functions():
    # functions contains the module name hass_state (as in the comments in config.yaml),
    # which should match once expanded
    conn = FakeConn(_plugin(devices=["Living room,Toy lamp,switch.toy_lamp"]), functions=("hass_state",))
    append_devices_to_prompt(conn)
    assert conn.prompt.endswith(HEADER + "Living room,Toy lamp,switch.toy_lamp\n")


@pytest.mark.parametrize("plugin", [_plugin(), _plugin(devices=None), _plugin(devices=[])])
def test_missing_or_empty_devices_does_not_raise(plugin):
    conn = FakeConn(plugin)
    append_devices_to_prompt(conn)
    assert conn.prompt == BASE_PROMPT + HEADER + "\n"


def test_without_hass_functions_prompt_unchanged():
    conn = FakeConn(_plugin(devices=["Living room,Toy lamp,switch.toy_lamp"]), functions=("get_weather",))
    append_devices_to_prompt(conn)
    assert conn.prompt == BASE_PROMPT
    assert conn.dialogue.system_messages == []


def test_initialize_hass_handler_without_api_key_does_not_crash():
    """Initialization must not crash with a TypeError when the plugin configuration has
    no api_key.

    check_model_key used to be ``"你" in modelKey``, which raises a TypeError when
    modelKey is None and stopped the whole HA plugin initialization (both hass_state and
    hass_play_music call it).
    """
    conn = FakeConn(_plugin())
    conn.config["plugins"]["home_assistant"].pop("api_key")
    conn.load_function_plugin = True

    ha_config = initialize_hass_handler(conn)

    assert ha_config["base_url"] == "http://homeassistant.local:8123"
    assert ha_config["api_key"] is None
