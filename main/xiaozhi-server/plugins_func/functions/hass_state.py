import httpx
from config.logger import setup_logging
from plugins_func.functions.hass_init import initialize_hass_handler
from plugins_func.register import register_function, ToolType, ActionResponse, Action
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from core.connection import ConnectionHandler

TAG = __name__
logger = setup_logging()

hass_get_state_function_desc = {
    "type": "function",
    "function": {
        "name": "hass_get_state",
        "description": "Gets the state of a device in Home Assistant, including the brightness, color, and color temperature of a light, the volume of a media player, and whether a device is paused",
        "parameters": {
            "type": "object",
            "properties": {
                "entity_id": {
                    "type": "string",
                    "description": "ID of the device: its entity_id in Home Assistant",
                }
            },
            "required": ["entity_id"],
        },
    },
}

hass_set_state_function_desc = {
    "type": "function",
    "function": {
        "name": "hass_set_state",
        "description": "Sets the state of a device in Home Assistant: turn it on or off, change the brightness, color, or color temperature of a light, change the volume of a player, or pause, resume, or mute a device",
        "parameters": {
            "type": "object",
            "properties": {
                "state": {
                    "type": "object",
                    "properties": {
                        "type": {
                            "type": "string",
                            "description": "Action to run. Turn on: turn_on, turn off: turn_off, brighter: brightness_up, dimmer: brightness_down, set the brightness: brightness_value, louder: volume_up, quieter: volume_down, set the volume: volume_set, set the color temperature: set_kelvin, set the color: set_color, pause: pause, resume: continue, mute or unmute: volume_mute",
                        },
                        "input": {
                            "type": "integer",
                            "description": "Needed only when setting the volume or brightness. Valid values are 1 to 100, for 1% to 100%",
                        },
                        "is_muted": {
                            "type": "string",
                            "description": "Needed only for muting: true to mute, false to unmute",
                        },
                        "rgb_color": {
                            "type": "array",
                            "items": {"type": "integer"},
                            "description": "Needed only when setting the color: the RGB value of the target color",
                        },
                    },
                    "required": ["type"],
                },
                "entity_id": {
                    "type": "string",
                    "description": "ID of the device: its entity_id in Home Assistant",
                },
            },
            "required": ["state", "entity_id"],
        },
    },
}


@register_function("hass_get_state", hass_get_state_function_desc, ToolType.SYSTEM_CTL)
async def hass_get_state(conn: "ConnectionHandler", entity_id=""):
    try:
        ha_response = await handle_hass_get_state(conn, entity_id)
        return ActionResponse(Action.REQLLM, ha_response, None)
    except httpx.TimeoutException:
        logger.bind(tag=TAG).error("Timed out getting the Home Assistant state")
        return ActionResponse(Action.ERROR, "The request timed out", None)
    except Exception as e:
        error_msg = f"The Home Assistant operation failed"
        logger.bind(tag=TAG).error(error_msg)
        return ActionResponse(Action.ERROR, error_msg, None)


@register_function("hass_set_state", hass_set_state_function_desc, ToolType.SYSTEM_CTL)
async def hass_set_state(conn: "ConnectionHandler", entity_id="", state=None):
    if state is None:
        state = {}
    try:
        ha_response = await handle_hass_set_state(conn, entity_id, state)
        return ActionResponse(Action.REQLLM, ha_response, None)
    except httpx.TimeoutException:
        logger.bind(tag=TAG).error("Timed out setting the Home Assistant state")
        return ActionResponse(Action.ERROR, "The request timed out", None)
    except Exception as e:
        error_msg = f"The Home Assistant operation failed"
        logger.bind(tag=TAG).error(error_msg)
        return ActionResponse(Action.ERROR, error_msg, None)


async def handle_hass_get_state(conn: "ConnectionHandler", entity_id):
    ha_config = initialize_hass_handler(conn)
    api_key = ha_config.get("api_key")
    base_url = ha_config.get("base_url")
    url = f"{base_url}/api/states/{entity_id}"
    headers = {"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"}

    async with httpx.AsyncClient(timeout=httpx.Timeout(5.0, connect=3.0)) as client:
        response = await client.get(url, headers=headers)

    if response.status_code == 200:
        responsetext = "Device state: " + response.json()["state"] + " "
        logger.bind(tag=TAG).info(f"API response: {response.json()}")

        if "media_title" in response.json()["attributes"]:
            responsetext = (
                responsetext
                + "Now playing: "
                + str(response.json()["attributes"]["media_title"])
                + " "
            )
        volume_level = response.json()["attributes"].get("volume_level")
        if isinstance(volume_level, (int, float)):
            # volume_level ranges from 0 to 1. Convert it to a percentage (1 to 100,
            # same as volume_set)
            responsetext = responsetext + "Volume: " + f"{round(volume_level * 100)}%" + " "
        if "color_temp_kelvin" in response.json()["attributes"]:
            responsetext = (
                responsetext
                + "Color temperature: "
                + str(response.json()["attributes"]["color_temp_kelvin"])
                + " "
            )
        if "rgb_color" in response.json()["attributes"]:
            responsetext = (
                responsetext
                + "RGB color: "
                + str(response.json()["attributes"]["rgb_color"])
                + " "
            )
        brightness = response.json()["attributes"].get("brightness")
        if isinstance(brightness, (int, float)):
            # brightness ranges from 0 to 255. Convert it to a percentage (1 to 100,
            # same as brightness_pct). A light that is on reports at least 1%
            percent = max(1, round(brightness * 100 / 255)) if brightness > 0 else 0
            responsetext = responsetext + "Brightness: " + f"{percent}%" + " "
        logger.bind(tag=TAG).info(f"Query response: {responsetext}")
        return responsetext
    else:
        return f"Failed to get the state, error code: {response.status_code}"


async def handle_hass_set_state(conn: "ConnectionHandler", entity_id, state):
    ha_config = initialize_hass_handler(conn)
    api_key = ha_config.get("api_key")
    base_url = ha_config.get("base_url")
    """
    state = { "type":"brightness_up","input":"80","is_muted":"true"}
    """
    domains = entity_id.split(".")
    if len(domains) > 1:
        domain = domains[0]
    else:
        return "Failed: the device ID is wrong"
    action = ""
    arg = ""
    value = ""
    if state["type"] == "turn_on":
        description = "The device is on"
        if domain == "cover":
            action = "open_cover"
        elif domain == "vacuum":
            action = "start"
        else:
            action = "turn_on"
    elif state["type"] == "turn_off":
        description = "The device is off"
        if domain == "cover":
            action = "close_cover"
        elif domain == "vacuum":
            action = "stop"
        else:
            action = "turn_off"
    elif state["type"] == "brightness_up":
        description = "The light is brighter now"
        action = "turn_on"
        arg = "brightness_step_pct"
        value = 10
    elif state["type"] == "brightness_down":
        description = "The light is dimmer now"
        action = "turn_on"
        arg = "brightness_step_pct"
        value = -10
    elif state["type"] == "brightness_value":
        description = f"The brightness is set to {state['input']}"
        action = "turn_on"
        arg = "brightness_pct"
        value = state["input"]
    elif state["type"] == "set_color":
        description = f"The color is set to {state['rgb_color']}"
        action = "turn_on"
        arg = "rgb_color"
        value = state["rgb_color"]
    elif state["type"] == "set_kelvin":
        description = f"The color temperature is set to {state['input']}K"
        action = "turn_on"
        arg = "kelvin"
        value = state["input"]
    elif state["type"] == "volume_up":
        description = "The volume is up"
        action = state["type"]
    elif state["type"] == "volume_down":
        description = "The volume is down"
        action = state["type"]
    elif state["type"] == "volume_set":
        description = f"The volume is set to {state['input']}"
        action = state["type"]
        arg = "volume_level"
        value = state["input"]
        if state["input"] >= 1:
            value = state["input"] / 100
    elif state["type"] == "volume_mute":
        description = f"The device is muted"
        action = state["type"]
        arg = "is_volume_muted"
        value = state["is_muted"]
    elif state["type"] == "pause":
        description = f"The device is paused"
        action = state["type"]
        if domain == "media_player":
            action = "media_pause"
        if domain == "cover":
            action = "stop_cover"
        if domain == "vacuum":
            action = "pause"
    elif state["type"] == "continue":
        description = f"The device has resumed"
        if domain == "media_player":
            action = "media_play"
        if domain == "vacuum":
            action = "start"
    else:
        return f"{state['type']} is not supported for {domain} yet"

    if arg == "":
        data = {
            "entity_id": entity_id,
        }
    else:
        data = {"entity_id": entity_id, arg: value}
    url = f"{base_url}/api/services/{domain}/{action}"
    headers = {"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"}

    async with httpx.AsyncClient(timeout=httpx.Timeout(5.0, connect=3.0)) as client:
        response = await client.post(url, headers=headers, json=data)

    logger.bind(tag=TAG).info(
        f"Set state:{description},url:{url},return_code:{response.status_code}"
    )
    if response.status_code == 200:
        return description
    else:
        return f"Failed to change the state, error code: {response.status_code}"
