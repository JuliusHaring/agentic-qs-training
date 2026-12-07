# Tracing and Observability

## Problem Description

Our helpdesk agent from chapter 0 already triages tickets, writes a customer reply (via the knowledge base), and resolves them. It does the whole job!
We deployed it to prod and it works.

Now we want to be able to see what it does internally.
We obviously do not want to use a debugger and print statements in a live environment.

## Task Definition

We now want to integrate Tracing using the OTEL standard. [MLflow](https://training.juliusharing.com/mlflow) is already wired up for us, we just need to set the traces and spans correctly.

1. Import MLflow and configure it with `setup_mlflow(autolog=False)` so spans are manual (no pydantic-ai autolog, that's cheating ;-)).

2. "Instrument" it so there is **one trace for the entire open-ticket batch**:
    1. A root span (`SpanType.CHAIN`) around processing all open tickets - set useful inputs/outputs (e.g. ticket id list). This outermost span owns the single trace.
    2. A child span per ticket (`SpanType.CHAIN`) with that ticket’s id on the span inputs/outputs.
    3. An agent span (`SpanType.AGENT`) around each `agent.run` - record inputs/outputs.
    4. On failure: mark the root span `set_status("ERROR")`, attach the error as an output, then re-raise.

3. Log tool calls as nested `SpanType.TOOL` spans with inputs/outputs. We do not have control over when they are executed. Hence, write a small `class TracedTool(SafeTool)` wrapper that creates a span on tool execution.

## Hints

* `mlflow.start_span(...)` - nested `with` blocks become parent/child spans; the outermost open span owns the trace.
* Do **not** use `mlflow.update_current_trace(session_id=...)`, we just annotate spans.
* Barebones `TracedTool` sketch — finish the span I/O and wire your tools through it:

```python
class TracedTool(SafeTool):
    def __init__(self, func, **kwargs):
        name = kwargs.get("name") or func.__name__

        def traced(*args, **kw):
            with mlflow.start_span(name=name, span_type=SpanType.TOOL) as span:
                # set inputs, call func, set outputs
                return func(*args, **kw)

        super().__init__(traced, **kwargs)
```
