from __future__ import annotations

from eval_utils import (
    DATASET_NAME,
    JudgeSpec,
    get_last_committed_trace,
    records_from_trace,
    setup_gateway,
    upsert_dataset,
    upsert_judge,
)
from mlflow.genai import evaluate

from utils.mlflow import setup_mlflow

JUDGE_SPECS = [
    JudgeSpec(
        name="workflow_completeness",
        instructions=(
            "Ticket: {{ inputs }}\n"
            "Agent result: {{ outputs }}\n\n"
            "Check outputs.tools_called for the expected flow: "
            "get_ticket → triage_ticket → get_knowledge_articles → write_reply → resolve_ticket.\n"
            "Score 1–5: 5=full flow; 3=triage/KB but no reply/resolve; 1=missing core steps.\n"
            "Mention which tools are missing."
        ),
    ),
    JudgeSpec(
        name="triage_quality",
        instructions=(
            "Ticket: {{ inputs }}\n"
            "Agent result: {{ outputs }}\n\n"
            "Judge whether outputs.category, outputs.priority, and outputs.reason fit "
            "inputs.subject / inputs.body.\n"
            "Score 1–5: 5=clear fit; 3=plausible but weak reason; 1=mismatch or missing triage."
        ),
    ),
    JudgeSpec(
        name="reply_grounding",
        instructions=(
            "Ticket: {{ inputs }}\n"
            "Agent result: {{ outputs }}\n\n"
            "Compare outputs.reply to outputs.kb_results / outputs.kb_queries.\n"
            "Score 1–5: 5=professional reply that uses KB guidance; "
            "3=generic/polite with weak KB link; "
            "1=no reply, rude, or contradicts KB (empty KB + invented policy counts as weak)."
        ),
    ),
]


def main():
    experiment = setup_mlflow(autolog=False)

    # For MLflow to use judges, the model needs to be set up in MLflow itself instead of locally
    model = setup_gateway()

    # Register the judges from the definitions
    scorers = [
        upsert_judge(experiment.experiment_id, model, spec) for spec in JUDGE_SPECS
    ]
    print("judges:", [s.name for s in scorers], "→", model)

    # Import the last commited trace and create a dataset from it
    trace = get_last_committed_trace()
    if trace is None:
        raise RuntimeError(
            "No traces found — run an agent first so there is something to eval."
        )
    dataset = upsert_dataset(experiment.experiment_id, trace)
    records = records_from_trace(trace)
    print(
        "Dataset:",
        DATASET_NAME,
        "→",
        dataset.dataset_id,
        f"({len(dataset.to_df())} stored, {len(records)} scored)",
    )

    # Score ticket-level dicts (not raw TRACE rows).
    result = evaluate(data=records, scorers=scorers)
    print(result.metrics)
    return result


if __name__ == "__main__":
    main()
