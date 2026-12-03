# Chapter 1 — Tracing and Observability

**Scenario:** The helpdesk harness already processes tickets. Ops needs MLflow traces: one shared session, a parent span per ticket, child spans for triage/reply/resolve, and error status on failures.

**Constraints / domain facts:**
- Session id must include `PARTICIPANT_NAME` (env, default `"local"`) plus a unique suffix so this run’s traces group together
- Parent span covers the full ticket flow (`SpanType.CHAIN`); triage/reply are `SpanType.AGENT`; resolve is `SpanType.TOOL`
- Attach `session_id` and a `ticket_id` tag on the current trace; record useful span inputs/outputs
- On failure: mark the parent span `ERROR`, then re-raise
- Configure MLflow with `setup_mlflow(autolog=False)` (no pydantic-ai autolog)

**Your work:** Follow the `# TODO` comments — wrap the right steps in spans, attach a session, and surface useful inputs/outputs. Agents already run without tracing.

`python -m 1_tracing_observability.task` · Solution: `loesung.py`
