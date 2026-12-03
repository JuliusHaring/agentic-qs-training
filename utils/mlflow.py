from __future__ import annotations

import json
import os
from pprint import pprint

import mlflow


def setup_mlflow(autolog: bool = False) -> None:
    experiment = mlflow.set_experiment(os.environ.get("PARTICIPANT_NAME", "local"))
    if autolog:
        mlflow.pydantic_ai.autolog()
    return experiment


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


def summarize_and_log(
    ticket_ids: list[int],
    *,
    name: str,
    agent_results: object | list[object] | None = None,
) -> dict[str, object]:
    """Build, pretty-print, log, and return ticket-handling summary (+ optional tool order)."""

    from infrastructure.validation import summarize_handling

    summary: dict[str, object] = summarize_handling(ticket_ids)
    if agent_results is not None:
        runs = agent_results if isinstance(agent_results, list) else [agent_results]
        summary["tool_calls"] = [tool_call_order(result) for result in runs]

    pprint(summary)

    setup_mlflow()
    metrics = {
        "tickets_total": float(summary["tickets_total"]),
        "tickets_handled": float(summary["tickets_handled"]),
        "tickets_failed": float(summary["tickets_failed"]),
        "overall_handled_pct": float(summary["overall_handled_pct"]),
        "abuse_tickets": float(summary["abuse_tickets"]),
        **{
            f"correct_pct.{check_name}": float(value)
            for check_name, value in summary["correct_pct_by_check"].items()
        },
    }
    with mlflow.start_run(run_name=name):
        mlflow.log_metrics(metrics)
        mlflow.log_text(
            json.dumps(summary, indent=2, default=str),
            "artifacts/summary.json",
        )
    return summary
