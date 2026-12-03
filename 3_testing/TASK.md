# Chapter 3 — Testing

**Scenario:** Before shipping the helpdesk agent, add deterministic tests with a scripted model and mock SDK (no live LLM). Cover happy path, a skipped-classify path, idempotent re-runs, and tool error shaping.

**Constraints / domain facts:**
- Happy-path tool sequence for `TICKET_ID`: `get_ticket` → `classify_ticket` (use `TICKET_TRUTH` category/priority, `needs_human=false`) → `search_knowledge_base` → `write_reply` → `resolve_ticket` → finish text
- Missing-classify path: never call `classify_ticket`; ticket must stay unresolved (`status` open, zero `resolve_ticket` calls)
- Idempotency: after a successful first run, script a second model that only `get_ticket` + finish; mutating tools (`classify_ticket` / `write_reply` / `resolve_ticket`) must stay at one call each
- Tool errors from the wrapper shape as `{"ok": False, "error": "<message>", "ticket_id": ...}` (see `infrastructure.tools.resolve_ticket`)

**Your work:** Follow the `# TODO` comments — script the model responses and fill in the test bodies. Helpers, agent, and mocks are ready.

`python -m 3_testing.tests.task_tests` · Solution: `tests/loesung_tests.py`
