"""Chapter 0 — Agent Harness. See TASK.md."""

from __future__ import annotations

import asyncio

from pydantic import BaseModel, Field
from pydantic_ai import Agent
from tqdm import tqdm

from infrastructure import helpdesk_sdk
from utils.agents import print_agent_runtime
from utils.models import get_chat_model

model = get_chat_model()


# TODO: restrict category to billing|technical|account|other and priority to low|medium|high (use Literal)
class TriageResult(BaseModel):
    ticket_id: int
    category: str
    priority: str
    reason: str = Field(description="One-sentence justification")


# TODO: pick open tickets a bot should handle — skip demo-truth is_abuse / needs_human
def select_ticket_ids() -> list[int]:
    return [1, 2, 3]


# TODO: triage prompt: classify (allowed enums) and persist via classify_ticket
def build_triage_prompt(ticket: dict[str, object]) -> str:
    return f"Look at this ticket and classify it:\n{ticket}"


# TODO: reply prompt: search KB with kb_query, call write_reply, do not resolve
def build_reply_prompt(
    ticket: dict[str, object], triage: TriageResult, kb_query: str
) -> str:
    return f"Reply to ticket {triage.ticket_id}. Hint query: {kb_query}\n{ticket}"


# TODO: short KB search query from ticket + triage (e.g. category + subject)
def build_kb_query(ticket: dict[str, object], triage: TriageResult) -> str:
    return "help"


# TODO: wire TRIAGE_TOOLS and output_type=TriageResult onto the triage agent
async def agent_triage(ticket: dict[str, object]):
    prompt = build_triage_prompt(ticket)
    agent = Agent(
        model=model,
        system_prompt=(
            "You are a support triage specialist. Classify one ticket and save "
            "the classification with tools."
        ),
    )
    return await agent.run(prompt)


# TODO: wire REPLY_TOOLS onto the reply agent
async def agent_reply(ticket: dict[str, object], triage: TriageResult):
    kb_query = build_kb_query(ticket, triage)
    prompt = build_reply_prompt(ticket, triage, kb_query)
    agent = Agent(
        model=model,
        system_prompt=(
            "You are a support reply specialist. Use the knowledge base and "
            "write one clear customer reply. Never resolve tickets."
        ),
    )
    return await agent.run(prompt)


# TODO: triage → reply → resolve_ticket in code; return ticket_id/triage/kb_query/reply/result
async def process_ticket(ticket: dict[str, object]) -> dict[str, object]:
    triage_result = await agent_triage(ticket)
    triage = triage_result.output
    kb_query = build_kb_query(ticket, triage)
    reply_result = await agent_reply(ticket, triage)
    resolved = helpdesk_sdk.resolve_ticket(
        triage.ticket_id if hasattr(triage, "ticket_id") else int(ticket["id"])
    )
    return {
        "ticket_id": getattr(triage, "ticket_id", ticket["id"]),
        "triage": triage.model_dump() if hasattr(triage, "model_dump") else triage,
        "kb_query": kb_query,
        "reply": reply_result.output,
        "result": resolved,
        "agent_results": [triage_result, reply_result],
    }


async def main() -> dict[str, object]:
    ticket_ids = select_ticket_ids()
    tickets = [helpdesk_sdk.get_ticket(ticket_id) for ticket_id in ticket_ids]
    outputs = []
    agent_results = []
    for ticket in tqdm(tickets, desc="Processing tickets"):
        output = await process_ticket(ticket)
        agent_results.extend(output.pop("agent_results"))
        outputs.append(output)

    summary = print_agent_runtime(
        agent_results=agent_results,
        ticket_ids=ticket_ids,
    )
    return {"outputs": outputs, "summary": summary}


if __name__ == "__main__":
    print(asyncio.run(main()))
