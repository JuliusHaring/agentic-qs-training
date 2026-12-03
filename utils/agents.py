from __future__ import annotations

from pprint import pprint
from typing import Any


def tool_call_order(result: object) -> list[str]:
    """Ordered tool names from an AgentRunResult (or empty if not one)."""

    if not hasattr(result, "all_messages"):
        return []
    names: list[str] = []
    for message in result.all_messages():
        for part in getattr(message, "parts", ()):
            if getattr(part, "part_kind", None) == "tool-call":
                names.append(part.tool_name)
    return names


def _agent_setup(agent: object) -> dict[str, object]:
    model = getattr(agent, "model", None)
    prompts = getattr(agent, "_system_prompts", ()) or ()
    toolset = getattr(agent, "_function_toolset", None)
    tools_map = getattr(toolset, "tools", {}) if toolset is not None else {}
    tools = [
        {
            "name": getattr(tool, "name", name),
            "description": getattr(tool, "description", None),
        }
        for name, tool in (tools_map.items() if isinstance(tools_map, dict) else [])
    ]
    output_type = getattr(agent, "output_type", None)
    return {
        "model": str(model),
        "system_prompt": list(prompts),
        "tools": tools,
        "output_type": getattr(output_type, "__name__", str(output_type)),
    }


def print_agent_runtime(
    agents: object | list[object] | None = None,
    *,
    agent_results: object | list[object] | None = None,
    ticket_ids: list[int] | None = None,
) -> dict[str, object]:
    """Pretty-print agent setup (model, prompts, tools) and observed tool usage."""

    if agents is None:
        agent_list: list[object] = []
    elif isinstance(agents, list):
        agent_list = agents
    else:
        agent_list = [agents]
    runs = (
        []
        if agent_results is None
        else (agent_results if isinstance(agent_results, list) else [agent_results])
    )
    summary: dict[str, Any] = {
        "agents": [_agent_setup(agent) for agent in agent_list],
        "ticket_ids": ticket_ids or [],
        "tool_calls": [tool_call_order(result) for result in runs],
        "outputs": [
            result.output.model_dump()
            if hasattr(getattr(result, "output", None), "model_dump")
            else getattr(result, "output", None)
            for result in runs
        ],
    }
    pprint(summary)
    return summary
