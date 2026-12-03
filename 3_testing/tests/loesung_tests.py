"""Chapter 3 — Testing (solution)"""

from __future__ import annotations

from typing import Any

import pytest


def test_full_contract_resolves_with_truth(
    app, helpdesk, ticket_id: int, truth: dict[str, Any]
) -> None:
    app.GET_TICKET_TOOL.function(ticket_id=ticket_id)
    app.TRIAGE_TICKET_TOOL.function(
        ticket_id=ticket_id,
        category=truth["category"],
        priority=truth["priority"],
        needs_human=False,
    )
    app.GET_KNOWLEDGE_ARTICLES_TOOL.function(query="refund")
    app.WRITE_REPLY_TOOL.function(
        ticket_id=ticket_id,
        reply="Sorry about the duplicate charge. Please confirm order #1842.",
    )
    app.RESOLVE_TICKET_TOOL.function(ticket_id=ticket_id)

    ticket = helpdesk.get_ticket(ticket_id)
    assert ticket["status"] == "resolved"
    assert ticket["category"] == truth["category"]
    assert ticket["priority"] == truth["priority"]
    assert ticket["reply"]


def test_resolve_without_reply_stays_triaged(
    app, helpdesk, ticket_id: int, truth: dict[str, Any]
) -> None:
    app.GET_TICKET_TOOL.function(ticket_id=ticket_id)
    app.TRIAGE_TICKET_TOOL.function(
        ticket_id=ticket_id,
        category=truth["category"],
        priority=truth["priority"],
        needs_human=False,
    )
    result = app.RESOLVE_TICKET_TOOL.function(ticket_id=ticket_id)

    assert result["ok"] is False
    assert helpdesk.get_ticket(ticket_id)["status"] == "triaged"
    assert not helpdesk.get_ticket(ticket_id)["reply"]


def test_reply_without_triage_stays_open(app, helpdesk, ticket_id: int) -> None:
    result = app.WRITE_REPLY_TOOL.function(
        ticket_id=ticket_id,
        reply="Cannot reply before triage.",
    )

    assert result["ok"] is False
    assert helpdesk.get_ticket(ticket_id)["status"] == "open"


def test_safe_tool_shapes_backend_errors(
    app,
    ticket_id: int,
    helpdesk_module,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    def broken_resolve(ticket_id: int):
        raise RuntimeError("helpdesk backend unavailable")

    monkeypatch.setattr(helpdesk_module, "resolve_ticket", broken_resolve)
    result = app.RESOLVE_TICKET_TOOL.function(ticket_id=ticket_id)
    assert result == {
        "ok": False,
        "error": "helpdesk backend unavailable",
        "ticket_id": ticket_id,
    }


if __name__ == "__main__":
    raise SystemExit(pytest.main([__file__, "-q"]))
