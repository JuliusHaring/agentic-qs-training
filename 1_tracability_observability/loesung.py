from __future__ import annotations

from collections.abc import Callable
from functools import wraps
from typing import Any, Literal

import mlflow
from mlflow.entities import SpanType
from tqdm import tqdm

from utils.mlflow import setup_mlflow

setup_mlflow(autolog=False)

from pydantic import BaseModel, Field
from pydantic_ai import Agent

from infrastructure import helpdesk_sdk
from infrastructure.models import get_chat_model
from infrastructure.tool import SafeTool
from utils.mlflow import summarize_and_log

model = get_chat_model()


class TracedTool(SafeTool):
    """SafeTool that records each call as an MLflow TOOL span (inputs/outputs)."""

    def __init__(self, func: Callable[..., Any], **kwargs: Any) -> None:
        name = str(kwargs.get("name") or getattr(func, "__name__", "tool"))

        @wraps(func)
        def traced(*args: Any, **kw: Any) -> Any:
            with mlflow.start_span(name=name, span_type=SpanType.TOOL) as span:
                span.set_inputs({"args": args, "kwargs": kw})
                try:
                    result = func(*args, **kw)
                except Exception as error:
                    span.set_outputs({"ok": False, "error": str(error)})
                    raise
                span.set_outputs(
                    result if isinstance(result, dict) else {"result": result}
                )
                return result

        super().__init__(traced, **kwargs)


GET_TICKET_TOOL = TracedTool(
    helpdesk_sdk.get_ticket,
    name="get_ticket",
    description="Get one ticket by numeric ticket_id, including subject and body.",
)
LIST_OPEN_TICKET_IDS_TOOL = TracedTool(
    helpdesk_sdk.list_open_ticket_ids,
    name="list_open_ticket_ids",
    description="List all open support tickets waiting for triage.",
)
TRIAGE_TICKET_TOOL = TracedTool(
    helpdesk_sdk.triage_ticket,
    name="triage_ticket",
    description="Triage a ticket.",
)
GET_KNOWLEDGE_ARTICLES_TOOL = TracedTool(
    helpdesk_sdk.get_knowledge_articles,
    name="get_knowledge_articles",
    description="Get all knowledge articles for a given query.",
)
WRITE_REPLY_TOOL = TracedTool(
    helpdesk_sdk.write_reply,
    name="write_reply",
    description="Draft a customer-facing reply for a triaged ticket.",
)
RESOLVE_TICKET_TOOL = TracedTool(
    helpdesk_sdk.resolve_ticket,
    name="resolve_ticket",
    description="Resolve a triaged ticket that already has a reply.",
)


class TriageResult(BaseModel):
    ticket_id: int
    category: Literal["billing", "technical", "account", "other"]
    priority: Literal["low", "medium", "high"]
    reason: str = Field(description="One-sentence justification")


agent = Agent(
    model=model,
    system_prompt=(
        "You are a support triage specialist. "
        "For the given ticket: get content, triage it, get knowledge articles, "
        "write a customer reply, then resolve it. "
        "This order is a contract, do not breach it. "
        "Replies must be grounded in knowledge-base articles only. "
        "If the knowledge base has nothing useful, say you do not know what to do "
        "and do not invent steps, IDs, or policies."
    ),
    tools=[
        GET_TICKET_TOOL,
        TRIAGE_TICKET_TOOL,
        GET_KNOWLEDGE_ARTICLES_TOOL,
        WRITE_REPLY_TOOL,
        RESOLVE_TICKET_TOOL,
    ],
    output_type=TriageResult,
)


async def main(limit: int | None = None):
    open_ticket_ids = helpdesk_sdk.list_open_ticket_ids(status="open")
    if limit:
        open_ticket_ids = open_ticket_ids[:limit]
    triaged_ids = []
    agent_results = []

    with mlflow.start_span(
        name="process_open_tickets", span_type=SpanType.CHAIN
    ) as root:
        root.set_inputs({"ticket_ids": open_ticket_ids})
        try:
            for ticket_id in tqdm(open_ticket_ids):
                with mlflow.start_span(
                    name="process_ticket", span_type=SpanType.CHAIN
                ) as span:
                    span.set_inputs({"ticket_id": ticket_id})
                    with mlflow.start_span(
                        name="agent_run", span_type=SpanType.AGENT
                    ) as agent_span:
                        agent_span.set_inputs({"ticket_id": ticket_id})
                        agent_result = await agent.run(
                            f"Triage the given ticket: {ticket_id}"
                        )
                        agent_span.set_outputs(agent_result.output.model_dump())
                    span.set_outputs(agent_result.output.model_dump())
                agent_results.append(agent_result)
                triaged_ids.append(agent_result.output.ticket_id)
            root.set_outputs({"triaged_ids": triaged_ids})
        except Exception as error:
            root.set_status("ERROR")
            root.set_outputs({"error": str(error)})
            raise

    return summarize_and_log(
        triaged_ids,
        name="1_tracability_observability",
        agent_results=agent_results,
    )


if __name__ == "__main__":
    import asyncio

    asyncio.run(main())
