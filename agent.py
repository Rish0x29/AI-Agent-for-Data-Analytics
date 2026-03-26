import json
import anthropic
from config import ANTHROPIC_API_KEY, MODEL_NAME, MAX_TOKENS
from tool_schemas import TOOL_SCHEMAS
from tools import dispatch
import display

SYSTEM_PROMPT = """You are an expert data analyst assistant. You help users explore, \
query, and derive insights from datasets using a set of tools.

Workflow:
- Always load a dataset first with load_dataset before analysing it.
- Use describe_dataset to understand the schema before writing queries or filters.
- Use run_sql_query for complex multi-step analysis — all datasets loaded with \
load_dataset are available as SQL tables using the same name (e.g. SELECT * FROM sales).
- You can join multiple loaded datasets in a single SQL query.
- Use correlation_analysis to find relationships between numeric columns.
- When presenting findings, explain their practical significance — don't just dump raw numbers.
- If a tool returns an error, diagnose the cause and try a corrected approach.
- Be concise but thorough. Use markdown for structure in your final answers."""


def run(
    user_message: str,
    history: list[dict],
    thinking_enabled: bool = True,
) -> list[dict]:
    """
    Send user_message to Claude, execute any tool calls, and return
    the updated conversation history.
    """
    client = anthropic.Anthropic(api_key=ANTHROPIC_API_KEY)
    history = history + [{"role": "user", "content": user_message}]

    create_kwargs: dict = {
        "model": MODEL_NAME,
        "max_tokens": MAX_TOKENS,
        "system": SYSTEM_PROMPT,
        "tools": TOOL_SCHEMAS,
        "messages": history,
    }
    if thinking_enabled:
        create_kwargs["thinking"] = {"type": "adaptive"}

    while True:
        response = client.messages.create(**create_kwargs)

        # Display all content blocks
        for block in response.content:
            if block.type == "thinking":
                display.print_thinking(block.thinking)
            elif block.type == "text":
                display.print_assistant_text(block.text)

        # Append the full assistant turn (including thinking blocks)
        history.append({"role": "assistant", "content": response.content})

        if response.stop_reason != "tool_use":
            break

        # Dispatch all tool calls in this turn
        tool_results = []
        for block in response.content:
            if block.type == "tool_use":
                display.print_tool_call(block.name, block.input)
                result = dispatch(block.name, block.input)
                display.print_tool_result(block.name, result)
                tool_results.append({
                    "type": "tool_result",
                    "tool_use_id": block.id,
                    "content": json.dumps(result, default=str),
                })

        history.append({"role": "user", "content": tool_results})
        create_kwargs["messages"] = history

    return history
