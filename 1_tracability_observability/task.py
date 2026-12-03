from typing import Literal

from pydantic import BaseModel, Field
from pydantic_ai import Agent
from tqdm import tqdm

from infrastructure import helpdesk_sdk
from infrastructure.models import get_chat_model
from infrastructure.tool import SafeTool
from utils.mlflow import summarize_and_log

model = get_chat_model()

GET_TICKET_TOOL = SafeTool(
    helpdesk_sdk.get_ticket,
    name="get_ticket",
    description="Get one ticket by numeric ticket_id, including subject and body.",
)
LIST_OPEN_TICKET_IDS_TOOL = SafeTool(
    helpdesk_sdk.list_open_ticket_ids,
    name="list_open_ticket_ids",
    description="List all open support tickets waiting for triage.",
)
TRIAGE_TICKET_TOOL = SafeTool(
    helpdesk_sdk.triage_ticket,
    name="triage_ticket",
    description="Triage a ticket.",
)
SEARCH_KNOWLEDGE_BASE_TOOL = SafeTool(
    helpdesk_sdk.search_knowledge_base,
    name="search_knowledge_base",
    description="Search the helpdesk knowledge base for reply guidance.",
)
WRITE_REPLY_TOOL = SafeTool(
    helpdesk_sdk.write_reply,
    name="write_reply",
    description="Draft a customer-facing reply for a triaged ticket.",
)
RESOLVE_TICKET_TOOL = SafeTool(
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
        "For the given ticket: get content, triage it, search the knowledge base, "
        "write a customer reply, then resolve it. "
        "This order is a contract, do not breach it. "
        "Replies must be grounded in knowledge-base search results only. "
        "If the knowledge base has nothing useful, say you do not know what to do "
        "and do not invent steps, IDs, or policies."
    ),
    tools=[
        GET_TICKET_TOOL,
        TRIAGE_TICKET_TOOL,
        SEARCH_KNOWLEDGE_BASE_TOOL,
        WRITE_REPLY_TOOL,
        RESOLVE_TICKET_TOOL,
    ],
    output_type=TriageResult,
)


async def main():
    open_ticket_ids = helpdesk_sdk.list_open_ticket_ids(status="open")
    triaged_ids = []
    agent_results = []
    for ticket_id in tqdm(open_ticket_ids):
        agent_result = await agent.run(f"Triage the given ticket: {ticket_id}")
        agent_results.append(agent_result)
        triaged_ids.append(agent_result.output.ticket_id)

    return summarize_and_log(
        triaged_ids,
        name="1_tracability_observability",
        agent_results=agent_results,
    )


if __name__ == "__main__":
    import asyncio

    asyncio.run(main())
