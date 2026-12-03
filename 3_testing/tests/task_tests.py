"""Chapter 3 — Testing. See ../TASK.md."""

from __future__ import annotations

from typing import Any

import pytest


def test_full_contract_resolves_with_truth(
    app, helpdesk, ticket_id: int, truth: dict[str, Any]
) -> None:
    # Call tools in contract order; assert resolved + truth category/priority + reply
    pass


def test_resolve_without_reply_stays_triaged(
    app, helpdesk, ticket_id: int, truth: dict[str, Any]
) -> None:
    # get → triage → resolve (no write_reply); assert ok=False and status triaged
    pass


def test_reply_without_triage_stays_open(app, helpdesk, ticket_id: int) -> None:
    # write_reply on open ticket → ok=False; status stays open
    pass


def test_safe_tool_shapes_backend_errors(
    app,
    ticket_id: int,
    helpdesk_module,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    # Patch helpdesk_module.resolve_ticket to raise;
    # app.RESOLVE_TICKET_TOOL.function → {"ok": False, "error": ..., "ticket_id": ...}
    pass


if __name__ == "__main__":
    raise SystemExit(pytest.main([__file__, "-q"]))
