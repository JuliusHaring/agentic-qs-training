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
RESOLVE_TICKET_TOOL = SafeTool(
    helpdesk_sdk.resolve_ticket,
    name="resolve_ticket",
    description="Resolve a ticket.",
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
        "For the given ticket, get the ticket content, then triage it, then resolve it."
        "This order is a contract, do not breach it."
        "Write progress to the console after each ticket."
    ),
    tools=[
        GET_TICKET_TOOL,
        TRIAGE_TICKET_TOOL,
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
