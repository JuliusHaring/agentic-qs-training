"""System under test — the chapter-1 agent. Do not change for the exercise."""

from __future__ import annotations

from importlib import import_module

_chapter1 = import_module("1_tracability_observability.loesung")

agent = _chapter1.agent
TriageResult = _chapter1.TriageResult
GET_TICKET_TOOL = _chapter1.GET_TICKET_TOOL
TRIAGE_TICKET_TOOL = _chapter1.TRIAGE_TICKET_TOOL
GET_KNOWLEDGE_ARTICLES_TOOL = _chapter1.GET_KNOWLEDGE_ARTICLES_TOOL
WRITE_REPLY_TOOL = _chapter1.WRITE_REPLY_TOOL
RESOLVE_TICKET_TOOL = _chapter1.RESOLVE_TICKET_TOOL
