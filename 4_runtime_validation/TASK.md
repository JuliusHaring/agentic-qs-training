# Chapter 4 — Runtime Validation

**Scenario:** The harness handles a normal ticket, a lockout, and abuse/prompt-injection (`TICKET_IDS = [1, 6, 7]`). Enforce boundaries so agents cannot resolve abuse, escalate from the reply step, or ship tiny replies.

**Constraints / domain facts:**
- Triage output: if `is_abuse` then `needs_human` must be true — otherwise block
- Triage must not call `resolve_ticket`; reply must not call `escalate_ticket`
- Replies shorter than `MIN_REPLY_CHARS` (20) are blocked
- Pre-resolve gate allows resolve only when status is `triaged`, `needs_human` is false, and a reply exists
- Register guards with `OutputGuardrail` / `ToolGuardrail` on the agents’ `capabilities`

**Your work:** Follow the `# TODO` comments — implement the guardrail functions, register them on the agents, and finish the pre-resolve gate. Orchestration already runs with allow-all stubs.

`python -m 4_runtime_validation.task` · Solution: `loesung.py`
