"""Chapter 1 — Tracing and Observability. See TASK.md."""

from __future__ import annotations

import asyncio

from pydantic import BaseModel, Field
from pydantic_ai import Agent
from tqdm import tqdm

from infrastructure import helpdesk_sdk
from infrastructure.tools import REPLY_TOOLS, TRIAGE_TOOLS
from utils.agents import print_agent_runtime
from utils.mlflow import setup_mlflow
from utils.models import get_chat_model

model = get_chat_model()
TICKET_IDS = [1, 2, 3]


class TriageResult(BaseModel):
    ticket_id: int
    category: str
    priority: str
    reason: str = Field(description="One-sentence justification")


# TODO: session id from PARTICIPANT_NAME (env, default "local") + unique suffix
def create_session_id() -> str:
    return "local-session"


SESSION_ID = create_session_id()


async def agent_triage(ticket: dict[str, object]):
    prompt = f"""Triage this ticket and call classify_ticket (needs_human=false):

{ticket}"""
    agent = Agent(
        model=model,
        system_prompt="Classify one support ticket using tools.",
        tools=TRIAGE_TOOLS,
        output_type=TriageResult,
    )
    # TODO: SpanType.AGENT span around this call; set useful inputs/outputs
    return await agent.run(prompt)


async def agent_reply(ticket: dict[str, object], triage: TriageResult):
    prompt = f"""Search the knowledge base and write_reply for ticket {triage.ticket_id}.

Ticket: {ticket}
Do not resolve."""
    agent = Agent(
        model=model,
        system_prompt="Write one short support reply using the knowledge base.",
        tools=REPLY_TOOLS,
    )
    # TODO: SpanType.AGENT span around this call; set useful inputs/outputs
    return await agent.run(prompt)


# TODO: SpanType.TOOL span around resolve; set inputs/outputs
def resolve_with_trace(ticket_id: int) -> dict[str, object]:
    return helpdesk_sdk.resolve_ticket(ticket_id)


async def process_ticket(ticket: dict[str, object]) -> dict[str, object]:
    # TODO: parent SpanType.CHAIN span for the whole ticket flow
    # TODO: attach SESSION_ID via update_current_trace + tags={"ticket_id": ...}
    # TODO: on exception set span status ERROR, then re-raise
    triage_result = await agent_triage(ticket)
    triage = triage_result.output
    reply_result = await agent_reply(ticket, triage)
    resolved = resolve_with_trace(triage.ticket_id)
    return {
        "ticket_id": triage.ticket_id,
        "triage": triage.model_dump(),
        "reply": reply_result.output,
        "result": resolved,
        "agent_results": [triage_result, reply_result],
    }


async def main() -> dict[str, object]:
    # TODO: ensure setup_mlflow(autolog=False) so traces are manual (no pydantic-ai autolog)
    setup_mlflow(autolog=False)
    tickets = [helpdesk_sdk.get_ticket(ticket_id) for ticket_id in TICKET_IDS]
    outputs = []
    agent_results = []
    for ticket in tqdm(tickets, desc="Tracing tickets"):
        output = await process_ticket(ticket)
        agent_results.extend(output.pop("agent_results"))
        outputs.append(output)

    summary = print_agent_runtime(
        agent_results=agent_results,
        ticket_ids=TICKET_IDS,
    )
    return {"outputs": outputs, "summary": summary, "session_id": SESSION_ID}


if __name__ == "__main__":
    print(asyncio.run(main()))
