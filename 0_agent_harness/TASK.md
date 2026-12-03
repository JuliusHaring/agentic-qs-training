# Chapter 0 — Agent Harness

**Scenario:** A helpdesk must auto-handle normal tickets only (skip abuse / human cases). Two specialists collaborate: triage classifies, reply drafts from the knowledge base, then code resolves.

**Constraints / domain facts:**
- Categories: `billing` | `technical` | `account` | `other`
- Priorities: `low` | `medium` | `high`
- Skip tickets whose demo truth has `is_abuse` or `needs_human` (`helpdesk_sdk.get_demo_truth`)
- Triage persists via `classify_ticket` (`TRIAGE_TOOLS`); reply uses KB search + `write_reply` (`REPLY_TOOLS`) and must not resolve; code calls `resolve_ticket` after reply

**Your work:** Follow the `# TODO` comments — tighten the handoff model, select the right tickets, write prompts, and wire tools onto both agents.

`python -m 0_agent_harness.task` · Solution: `loesung.py`
