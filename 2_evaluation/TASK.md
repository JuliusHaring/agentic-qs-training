# Chapter 2 — Evaluation

**Scenario:** Five tickets were seeded — including one intentional bad outcome (ticket 5). Build a quality report that mixes hard rules with an LLM judge.

**Constraints / domain facts:**
- Rule checks (vs `get_demo_truth` / ticket state): category matches, priority matches, `status == "resolved"`, reply is non-empty
- LLM judge returns `JudgeScore` (`helpful`, `correct_tone`, `grounded_in_kb`, `score` 1–5, `rationale`)
- Overall pass only when rules pass **and** `judge.score >= PASS_SCORE` (`PASS_SCORE = 3`)
- Report fields: `pass_rate` (%), `avg_judge_score`, `failed_ticket_ids`, `total`

**Your work:** Follow the `# TODO` comments — real rule checks, an LLM judge, combined verdicts, and a short summary report. Seeding and `main` already run with placeholders.

`python -m 2_evaluation.task` · Solution: `loesung.py`
