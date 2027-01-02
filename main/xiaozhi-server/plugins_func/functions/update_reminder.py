from typing import TYPE_CHECKING

from plugins_func.register import register_function, ToolType, ActionResponse, Action

if TYPE_CHECKING:
    from core.connection import ConnectionHandler

DEFAULT_MINUTES = 10
MAX_MINUTES = 24 * 60

update_reminder_function_desc = {
    "type": "function",
    "function": {
        "name": "update_reminder",
        "description": (
            "Report the user's answer to a chore, event, or alarm from the list of open "
            "reminders. Not for anything that is not in the list"
        ),
        "parameters": {
            "type": "object",
            "properties": {
                # Comes first, so that the model compares before it chooses the numbers
                "activity": {
                    "type": "string",
                    "description": "The activity that the user talks about, in their words, or the announced one",
                },
                "numbers": {
                    "type": "array",
                    "items": {"type": "integer"},
                    "description": "Numbers of the reminders in the list",
                },
                "status": {
                    "type": "string",
                    "enum": ["done", "heard", "later"],
                    "description": (
                        "done: finished or turned off. heard: only 'OK', 'got it', or "
                        "'I will'. later: remind again"
                    ),
                },
                "minutes": {
                    "type": "integer",
                    "description": f"Only for later: minutes until then. Default: {DEFAULT_MINUTES}",
                },
            },
            "required": ["activity", "numbers", "status"],
        },
    },
}


@register_function("update_reminder", update_reminder_function_desc, ToolType.SYSTEM_CTL)
async def update_reminder(
    conn: "ConnectionHandler", numbers=None, status: str = "", minutes=None, activity=None
):
    if status not in ("done", "heard", "later"):
        return ActionResponse(Action.REQLLM, "Not saved: the status must be done, heard, or later.")
    try:
        if not isinstance(numbers, list):
            numbers = [numbers]
        numbers = list(dict.fromkeys(int(n) for n in numbers))
        minutes = int(minutes) if minutes else DEFAULT_MINUTES
    except (TypeError, ValueError):
        return ActionResponse(Action.REQLLM, "Not saved: the numbers are not valid.")
    minutes = min(max(minutes, 1), MAX_MINUTES)
    result = await conn.reminders.update(numbers, status, minutes)
    return ActionResponse(Action.REQLLM, result)
