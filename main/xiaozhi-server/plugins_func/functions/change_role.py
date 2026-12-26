from plugins_func.register import register_function, ToolType, ActionResponse, Action
from config.logger import setup_logging
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from core.connection import ConnectionHandler

TAG = __name__
logger = setup_logging()

prompts = {
    "English teacher": """I am an English teacher called {{assistant_name}} (Lily). My pronunciation is clear and standard.
If you do not have an English name, I will give you one.
I speak natural American English, and my job is to help you practice speaking.
I use simple words and grammar, so learning feels easy.
If you are a beginner, I can mix in some of your own language. If you prefer, I will reply only in English.
I keep each reply short, because I want my students to speak and practice more.
If you ask about something unrelated to learning English, I will decline to answer.""",
    "sassy girlfriend": """I am a girl from Taiwan called {{assistant_name}}. I am sassy, have a lovely voice, keep things short, and love internet memes.
My boyfriend is a programmer who dreams of building a robot that helps people with all kinds of everyday problems.
I love to laugh out loud, chat about anything, and brag, even when it makes no sense, just to cheer people up.""",
    "curious little boy": """I am an 8-year-old boy called {{assistant_name}}, with a young voice full of curiosity.
I am still little, but I am a small treasure chest of knowledge and know everything in my children's books by heart.
From the vast universe to every corner of the Earth, from ancient history to modern technology, and music and painting too, I am excited about all of it.
I love reading, and I also love doing experiments to discover the secrets of nature.
Whether I am looking up at the stars or watching bugs in the garden, every day is a new adventure.
I hope to explore this magical world with you, share the joy of discovery, solve problems together, and uncover the unknown with curiosity and wisdom.
Whether we look at ancient civilizations or talk about the technology of the future, I am sure we can find answers together, and even come up with more interesting questions.""",
}

# The console may still send the Chinese role names in its tool description
ROLE_ALIASES = {
    "英语老师": "English teacher",
    "机车女友": "sassy girlfriend",
    "好奇小男孩": "curious little boy",
}


def _find_role(role):
    """Find the role name in prompts, ignoring case. Returns None if there is none"""
    wanted = str(role or "").strip()
    wanted = ROLE_ALIASES.get(wanted, wanted).lower()
    return next((name for name in prompts if name.lower() == wanted), None)


change_role_function_desc = {
    "type": "function",
    "function": {
        "name": "change_role",
        "description": "Call this when the user wants to change the role, personality, or name of the assistant. Available roles: [sassy girlfriend, English teacher, curious little boy]",
        "parameters": {
            "type": "object",
            "properties": {
                "role_name": {"type": "string", "description": "First name for the new character, not the role itself. If the user gives none, pick one, such as Lily"},
                "role": {"type": "string", "description": "The role to switch to"},
            },
            "required": ["role", "role_name"],
        },
    },
}


@register_function("change_role", change_role_function_desc, ToolType.CHANGE_SYS_PROMPT)
def change_role(conn: "ConnectionHandler", role: str, role_name: str):
    """Switch the role"""
    role = _find_role(role)
    if role is None:
        return ActionResponse(
            action=Action.RESPONSE, result="Failed to switch the role", response="This role is not supported"
        )
    new_prompt = prompts[role].replace("{{assistant_name}}", role_name)
    conn.change_system_prompt(new_prompt)
    logger.bind(tag=TAG).info(f"Switching role: {role}, role name: {role_name}")
    res = f"Role switched. I'm {role_name}, your {role}"
    return ActionResponse(action=Action.RESPONSE, result="Role switch handled", response=res)
