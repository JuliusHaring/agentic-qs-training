# Testing

## Problem Description

Whatever we call should be tested, for example Tools.

## Task Definition

Open `tests/task_tests.py`. The four tests are stubs (`pass`). Fill each body
using the fixtures pytest already injects (`app`, `helpdesk`, `ticket_id`,
`truth`, …). Call tools like `app.GET_TICKET_TOOL.function(...)`.

1. `test_full_contract_resolves_with_truth`  
   Drive the happy path yourself: get ticket → triage with `truth` → fetch
   knowledge → write a reply → resolve. Then assert the ticket is `resolved`,
   category/priority match `truth`, and `reply` is non-empty.

2. `test_resolve_without_reply_stays_triaged`  
   Get + triage, then call resolve **without** writing a reply. Assert the tool
   result has `ok: False` and the ticket is still `triaged` (no reply).

3. `test_reply_without_triage_stays_open`  
   Call `write_reply` while the ticket is still `open`. Assert `ok: False` and
   status stays `open`.

4. `test_safe_tool_shapes_backend_errors`  
   Make the backend blow up (`resolve_ticket` raises). Call
   `RESOLVE_TICKET_TOOL` and assert you get
   `{"ok": False, "error": ..., "ticket_id": ...}` instead of an exception.

## Hints

* Don’t reset the helpdesk yourself — the autouse fixture already does that.
* For (4): `monkeypatch.setattr(helpdesk_module, "resolve_ticket", broken)` —
  patch the **module** function the SDK/tool calls, not an instance method.
* Run: `python 3_testing/tests/task_tests.py`
