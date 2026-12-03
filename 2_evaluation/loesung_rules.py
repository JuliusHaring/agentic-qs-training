from __future__ import annotations

from importlib import import_module

from infrastructure import helpdesk_sdk

run_agent = import_module("1_tracability_observability.loesung").main


def evaluate_ticket(ticket: dict[str, object]):
    pass


async def main():
    await run_agent(limit=2)
    tickets = helpdesk_sdk.get_tickets()
    for ticket in tickets:
        evaluate_ticket(ticket)


if __name__ == "__main__":
    import asyncio

    print(asyncio.run(main()))
