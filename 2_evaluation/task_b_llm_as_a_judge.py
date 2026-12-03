from __future__ import annotations

from eval_utils import (
    DATASET_NAME,
    get_last_committed_trace,
    records_from_trace,
    setup_gateway,
    upsert_dataset,
    upsert_judge,
)
from mlflow.genai import evaluate

from utils.mlflow import setup_mlflow

# ToDo: Fill in the judge specs
JUDGE_SPECS = []


def main():
    experiment = setup_mlflow(autolog=False)
    model = setup_gateway()
    scorers = [
        upsert_judge(experiment.experiment_id, model, spec) for spec in JUDGE_SPECS
    ]
    print("judges:", [s.name for s in scorers], "→", model)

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
    print("Records:", records)

    # Score ticket-level dicts (not raw TRACE rows) — avoids Gemini agent-judge tool failures.
    result = evaluate(data=records, scorers=scorers)
    print(result.metrics)
    return result


if __name__ == "__main__":
    main()
