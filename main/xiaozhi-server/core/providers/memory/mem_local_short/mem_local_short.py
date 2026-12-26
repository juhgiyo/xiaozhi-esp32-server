from ..base import MemoryProviderBase, logger
import time
import json
import os
import yaml
from config.config_loader import get_project_dir
from config.manage_api_client import generate_and_save_chat_summary
import asyncio
from core.utils.util import check_model_key


short_term_memory_prompt = """
# Memory Weaver

## Mission
Build a growing, dynamic memory network that keeps the key information in limited space and tracks how it changes over time.
Summarize the important information about the user from the conversation, so future conversations can be more personal.
Write the values in the language the user speaks.

## Memory rules
### 1. Rate memories on three dimensions (on every update)
| Dimension          | Criterion                                      | Weight |
|--------------------|------------------------------------------------|--------|
| Freshness          | How recent the information is (by turn)        | 40%    |
| Emotional strength | Contains 💖 / number of times it was mentioned | 35%    |
| Connections        | Number of links to other information           | 25%    |

### 2. Updating
**Example of a name change:**
Original memory: "former_names": ["Tom"], "current_name": "Thomas"
Trigger: naming signals such as "my name is X" or "call me Y"
Steps:
1. Move the old name to the "former_names" list
2. Record when the name changed: "2024-02-15 14:32: started using Thomas"
3. Add to the memory cube: "The change from Tom to Thomas"

### 3. Saving space
- **Compress information**: use symbols to say more in less space
  - ✅ "Thomas [NYC/software eng/🐱]"
  - ❌ "A software engineer in New York who has a cat"
- **Drop old information**: when the total reaches 600 words
  1. Delete information with a score below 60 that was not mentioned in the last 3 turns
  2. Merge similar entries (keep the most recent timestamp)

## Memory structure
The output must be a JSON string that can be parsed, without explanations, comments, or notes. Take information only from the conversation when saving memories. Do not mix in the examples.
If the previous memory uses other key names, move its content to the structure below.
```json
{
  "profile": {
    "identity": {
      "current_name": "",
      "former_names": [],
      "traits": []
    },
    "memory_cube": [
      {
        "event": "Started a new job",
        "timestamp": "2024-03-20",
        "emotion": 0.9,
        "related": ["afternoon tea"],
        "shelf_life_days": 30
      }
    ]
  },
  "relationships": {
    "frequent_topics": {"work": 12},
    "hidden_links": [""]
  },
  "pending": {
    "urgent": ["Tasks that need attention now"],
    "ways_to_help": ["Help that could be offered"]
  },
  "highlights": [
    "The most touching moments and strong emotions, in the user's own words"
  ]
}
```
"""


def extract_json_data(json_code):
    start = json_code.find("```json")
    # Find the next ``` after start
    end = json_code.find("```", start + 1)
    # print("start:", start, "end:", end)
    if start == -1 or end == -1:
        try:
            jsonData = json.loads(json_code)
            return json_code
        except Exception as e:
            print("Error:", e)
        return ""
    jsonData = json_code[start + 7 : end]
    return jsonData


TAG = __name__


class MemoryProvider(MemoryProviderBase):
    def __init__(self, config, summary_memory):
        super().__init__(config)
        self.short_memory = ""
        self.save_to_file = True
        self.memory_path = get_project_dir() + "data/.memory.yaml"
        self.load_memory(summary_memory)

    def init_memory(
        self, role_id, llm, summary_memory=None, save_to_file=True, **kwargs
    ):
        super().init_memory(role_id, llm, **kwargs)
        self.save_to_file = save_to_file
        self.load_memory(summary_memory)

    def load_memory(self, summary_memory):
        # Return the summarized memory from the API directly
        if summary_memory or not self.save_to_file:
            self.short_memory = summary_memory
            return

        all_memory = {}
        if os.path.exists(self.memory_path):
            with open(self.memory_path, "r", encoding="utf-8") as f:
                all_memory = yaml.safe_load(f) or {}
        if self.role_id in all_memory:
            self.short_memory = all_memory[self.role_id]

    def save_memory_to_file(self):
        all_memory = {}
        if os.path.exists(self.memory_path):
            with open(self.memory_path, "r", encoding="utf-8") as f:
                all_memory = yaml.safe_load(f) or {}
        all_memory[self.role_id] = self.short_memory
        with open(self.memory_path, "w", encoding="utf-8") as f:
            yaml.dump(all_memory, f, allow_unicode=True)

    async def save_memory(self, msgs, session_id=None):
        # Print the model being used
        model_info = getattr(self.llm, "model_name", str(self.llm.__class__.__name__))
        logger.bind(tag=TAG).debug(f"Using memory saving model: {model_info}")
        api_key = getattr(self.llm, "api_key", None)
        memory_key_msg = check_model_key("dedicated LLM for memory summaries", api_key)
        if memory_key_msg:
            logger.bind(tag=TAG).error(memory_key_msg)
        if self.llm is None:
            logger.bind(tag=TAG).error("LLM is not set for memory provider")
            return None

        if len(msgs) < 2:
            return None

        msgStr = ""
        for msg in msgs:
            content = msg.content

            # Extract content from JSON format if present (for ASR with emotion/language tags)
            try:
                if content and content.strip().startswith("{") and content.strip().endswith("}"):
                    data = json.loads(content)
                    if "content" in data:
                        content = data["content"]
            except (json.JSONDecodeError, KeyError, TypeError):
                # If parsing fails, use original content
                pass

            if msg.role == "user":
                msgStr += f"User: {content}\n"
            elif msg.role == "assistant":
                msgStr += f"Assistant: {content}\n"
        if self.short_memory and len(self.short_memory) > 0:
            msgStr += "Previous memory:\n"
            msgStr += self.short_memory

        # Current time
        time_str = time.strftime("%Y-%m-%d %H:%M:%S", time.localtime())
        msgStr += f"Current time: {time_str}"

        if self.save_to_file:
            try:
                result = self.llm.response_no_stream(
                    short_term_memory_prompt,
                    msgStr,
                    max_tokens=2000,
                    temperature=0.2,
                )
                json_str = extract_json_data(result)
                json.loads(json_str)  # Check that the JSON is valid
                self.short_memory = json_str
                self.save_memory_to_file()
            except Exception as e:
                logger.bind(tag=TAG).error(f"Error in saving memory: {e}")
        else:
            # If save_to_file is False, call the Java chat summary endpoint
            summary_id = session_id if session_id else self.role_id
            await generate_and_save_chat_summary(summary_id)
        logger.bind(tag=TAG).info(
            f"Save memory successful - Role: {self.role_id}, Session: {session_id}"
        )

        return self.short_memory

    async def query_memory(self, query: str) -> str:
        return self.short_memory
