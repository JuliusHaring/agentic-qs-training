from __future__ import annotations

from importlib import import_module
from pprint import pprint

import mlflow
from pydantic import BaseModel, Field

from infrastructure import helpdesk_sdk
from utils.mlflow import setup_mlflow

run_agent = import_module("1_tracability_observability.loesung").main


class RuleChecks(BaseModel):
    category_correct: bool
    priority_correct: bool
    resolved: bool
    has_reply: bool


class TicketEval(BaseModel):
    ticket_id: int
    checks: RuleChecks
    passed: bool
    rules_met_pct: float = Field(description="0–100, share of rules passed for this ticket")


class EvalMetrics(BaseModel):
    tickets: float
    tickets_passed_pct: float = Field(description="0–100, tickets where every rule passed")
    rules_met_pct: float = Field(description="0–100, share of all rule checks that passed")
    category_correct_pct: float
    priority_correct_pct: float
    resolved_pct: float
    has_reply_pct: float


def pct(passed: int, total: int) -> float:
    # 0–100 percentage; 100 if total is 0
    if total == 0:
        return 100.0
    return round(100 * passed / total, 1)


def evaluate_ticket(ticket: dict[str, object]) -> TicketEval:
    # Per ticket, check against demo truth:
    # - category_correct, priority_correct, resolved, has_reply
    # - passed = all rules true
    # - rules_met_pct = share of those rules that passed for this ticket
    ticket_id = int(ticket["id"])  # type: ignore[arg-type]
    truth = helpdesk_sdk.get_truth(ticket_id)
    checks = RuleChecks(
        category_correct=ticket["category"] == truth["category"],
        priority_correct=ticket["priority"] == truth["priority"],
        resolved=ticket["status"] == "resolved",
        has_reply=bool(ticket["reply"]),
    )
    rules_passed = sum(1 for ok in checks.model_dump().values() if ok)
    return TicketEval(
        ticket_id=ticket_id,
        checks=checks,
        passed=rules_passed == len(checks.model_dump()),
        rules_met_pct=pct(rules_passed, len(checks.model_dump())),
    )


def summarize_evals(evals: list[TicketEval]) -> EvalMetrics:
    # Aggregate over all ticket evals:
    # - tickets = how many tickets were evaluated
    # - tickets_passed_pct = % of tickets where every rule passed
    # - rules_met_pct = % of all individual rule checks that passed
    # - <rule>_pct = % of tickets that passed that rule
    n = len(evals)
    all_checks = [flag for e in evals for flag in e.checks.model_dump().values()]
    return EvalMetrics(
        tickets=float(n),
        tickets_passed_pct=pct(sum(1 for e in evals if e.passed), n),
        rules_met_pct=pct(sum(1 for ok in all_checks if ok), len(all_checks)),
        category_correct_pct=pct(sum(1 for e in evals if e.checks.category_correct), n),
        priority_correct_pct=pct(sum(1 for e in evals if e.checks.priority_correct), n),
        resolved_pct=pct(sum(1 for e in evals if e.checks.resolved), n),
        has_reply_pct=pct(sum(1 for e in evals if e.checks.has_reply), n),
    )


def log_metrics(metrics: EvalMetrics, *, name: str = "2_evaluation_rules") -> None:
    # Print metrics and write them to an MLflow run
    pprint(metrics.model_dump())
    setup_mlflow()
    with mlflow.start_run(run_name=name):
        mlflow.log_metrics(metrics.model_dump())


async def main():
    # Run agent → evaluate each ticket → summarize → log
    await run_agent(limit=2)
    evals = [evaluate_ticket(ticket) for ticket in helpdesk_sdk.get_tickets()]
    metrics = summarize_evals(evals)
    log_metrics(metrics)
    return metrics


if __name__ == "__main__":
    import asyncio

    print(asyncio.run(main()))
