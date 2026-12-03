"""Pytest bootstrap for chapter 3 — fixtures shared by task + solution tests."""

from __future__ import annotations

from importlib import import_module
from typing import Any

import pytest

TICKET_ID = 1


@pytest.fixture(scope="session")
def app():
    """Chapter-1 agent re-export (tools live here)."""
    return import_module("3_testing.agent")


@pytest.fixture(scope="session")
def helpdesk_module():
    return import_module("infrastructure.helpdesk")


@pytest.fixture
def helpdesk():
    from infrastructure import helpdesk_sdk

    return helpdesk_sdk


@pytest.fixture(autouse=True)
def _reset_helpdesk_before_each(helpdesk):
    """Before/after every test: clean demo store."""
    helpdesk.reset()
    yield
    helpdesk.reset()


@pytest.fixture
def ticket_id() -> int:
    return TICKET_ID


@pytest.fixture
def truth(helpdesk, ticket_id: int) -> dict[str, Any]:
    return helpdesk.get_truth(ticket_id)
