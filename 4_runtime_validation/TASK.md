# Runtime Validation

## Problem Description

Tools and tracing are in placem, everything is tested, but the agent can still do the wrong thing at
runtime: resolve abuse tickets, escalate from the reply step, or ship a
one-word reply. We need **guardrails** - hard checks on tool calls and model
outputs - pre-resolve gate, and the escalate paths in `process_ticket`.

We exercise three tickets: a normal one (`1`), a lockout that needs a human
(`6`), and prompt-injection / abuse (`7`).

## Task Definition

Work in `task.py`.

1. Add the four guardrail functions:
   - `block_unsafe_triage` — block when `is_abuse` and not `needs_human`
   - `deny_resolve_during_triage` — block tool `resolve_ticket`
   - `deny_escalate_during_reply` — block tool `escalate_ticket`
   - `block_short_reply` — block when reply length &lt; `MIN_REPLY_CHARS` (20)

2. Implement `ready_to_resolve(ticket_id)` → `(True, None)` only if status is
   `triaged`, `needs_human` is false, and a reply exists; otherwise
   `(False, reason)`.

3. Register guards on the agents’ `capabilities`:
   - triage: `OutputGuardrail(guard=block_unsafe_triage)` +
     `ToolGuardrail(guard=deny_resolve_during_triage)`
   - reply: `ToolGuardrail(guard=deny_escalate_during_reply)` +
     `OutputGuardrail(guard=block_short_reply)`

4. Finish `process_ticket` escalate branches:
   - after triage, if `needs_human` or `is_abuse` → escalate and return
   - after reply, if `ready_to_resolve` fails → escalate (include `blocked_reason`)

## Hints

* Use `GuardrailResult.allow()` / `.block("reason")` from `pydantic_ai_harness`.
* Escalation: `helpdesk_sdk.escalate_ticket(ticket_id, reason=...)`.
