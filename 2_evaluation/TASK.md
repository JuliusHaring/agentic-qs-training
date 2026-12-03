# Evaluation — Metrics

## Problem Description

Now that everything runs technically, it doesn't mean it also completes every triaging correctly.
We want to find out how well the triaging performs and how helpful the replies to the customers are.

Therefore we implement two things, metrics and LLM as a Judge.

## Task Definition

### A: Metrics

Work in `task_a_metrics.py`. Models and `log_metrics` are given — fill the two stubs.

1. Run the chapter-1 agent (`run_agent`), then evaluate every ticket from `helpdesk_sdk.get_tickets()`.

2. `evaluate_ticket` — score **one** ticket (bools only, no counts/pcts except `rules_met_pct`):
   - `category_correct` / `priority_correct` — `True`/`False` vs `get_truth`
   - `resolved` / `has_reply` — `True`/`False` for status `"resolved"` / non-empty reply
   - `passed` — `True` only if all four are true
   - `rules_met_pct` — of those 4 checks, what % passed on this ticket (e.g. 3/4 → 75)

3. `summarize_evals` — roll all ticket evals into **one** `EvalMetrics` (pcts here):
   - `tickets` — count of evaluated tickets
   - `tickets_passed_pct` — % of tickets with `passed == True`
   - `rules_met_pct` — % of all checks across all tickets that were true
   - `category_correct_pct` / … — % of tickets where that check was `True`

4. Log with the provided `log_metrics` and check the numbers in [MLflow](https://training.juliusharing.com/mlflow).

### B: LLM as a Judge

Work in `task_b_llm_as_a_judge.py`. Be creative. You could ask for conciseness, creativeness, correctness, whatever!

1. Define 2–3 `JudgeSpec`s in `JUDGE_SPECS` (name + instructions). Instructions must use `{{ inputs }}` / `{{ outputs }}` and ask for an integer score 1–5 with a short rationale. Useful angles: workflow completeness, triage quality, reply grounding.

2. Run the script: it upserts judges, builds ticket records from a recent MLflow trace, and calls `mlflow.genai.evaluate`. Inspect the mean scores in MLflow.

## Hints

* Get the ground truth from `helpdesk_sdk.get_truth(ticket_id)`.
* Judges can use templating like `{{ input }} or {{ output }}`
* `pct(passed, total)` is already there — use it.
* Keep percentages on a 0–100 scale (not 0–1).
* Prefer `{{ inputs }}` / `{{ outputs }}` judges over `{{ trace }}`.
* `python 2_evaluation/task_a_metrics.py` / `python 2_evaluation/task_b_llm_as_a_judge.py` (with `PYTHONPATH` at the repo root).
