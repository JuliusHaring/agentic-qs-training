import json

from pydantic_ai import Agent

from infrastructure import helpdesk_sdk
from infrastructure.models import get_chat_model
from utils.mlflow import summarize_and_log

model = get_chat_model()

output_type_json = {
    "ticket_id": 0,
    "category": "billing|technical|account|other",
    "priority": "low|medium|high",
    "reason": "One-sentence justification",
}

system_prompt = f"""
You are a support triage specialist. Triage the ticket given the output type:
{output_type_json}

Return the list of triage results.
Do not add any other characters or formatting around the raw json output
"""

agent = Agent(
    model=model,
    system_prompt=system_prompt,
)


async def main():
    open_ticket_ids = helpdesk_sdk.list_open_ticket_ids(status="open")
    open_tickets = [helpdesk_sdk.get_ticket(ticket_id) for ticket_id in open_ticket_ids]
    prompt = f"""Triage all open tickets:

{open_tickets}
"""

    agent_results = await agent.run(prompt)
    output_json = json.loads(agent_results.output)
    triaged_ids = [triage["ticket_id"] for triage in output_json]

    return summarize_and_log(
        triaged_ids, name="0_agent_harness", agent_results=agent_results
    )


if __name__ == "__main__":
    import asyncio

    asyncio.run(main())
