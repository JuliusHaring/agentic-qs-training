from __future__ import annotations

import os
from collections import defaultdict
from typing import Any

import mlflow
from mlflow.entities import GatewayEndpointModelConfig, GatewayModelLinkageType
from mlflow.exceptions import MlflowException, RestException
from mlflow.genai import create_dataset, get_dataset, get_scorer
from mlflow.genai.judges import make_judge
from mlflow.tracking._tracking_service.utils import _get_store
from pydantic import BaseModel, Field

DATASET_NAME = "support_eval"


class JudgeSpec(BaseModel):
    name: str
    instructions: str
    feedback_value_type: Any = Field(default=int)


def upsert_judge(experiment_id: str, model: str, spec: JudgeSpec):
    """Create or bump one registered judge; return the loaded scorer."""

    judge = make_judge(
        name=spec.name,
        instructions=spec.instructions,
        feedback_value_type=spec.feedback_value_type,
        model=model,
    )
    judge.register(experiment_id=experiment_id)
    return get_scorer(name=spec.name, experiment_id=experiment_id)


def get_last_committed_trace():
    """Prefer a successful helpdesk trace (has write_reply); else newest trace."""

    mlflow.flush_trace_async_logging()
    traces = mlflow.search_traces(
        max_results=20,
        order_by=["timestamp_ms DESC"],
        return_type="list",
        include_spans=True,
    )
    for trace in traces:
        if any(span.name == "write_reply" for span in trace.data.spans):
            return trace
    return traces[0] if traces else None


def records_from_trace(trace) -> list[dict]:
    """One eval row per ticket_id, built from tool/agent spans (inputs/outputs judges)."""

    by_ticket: dict[int, dict] = defaultdict(
        lambda: {
            "inputs": {},
            "outputs": {
                "tools_called": [],
                "kb_results": [],
                "kb_queries": [],
            },
        }
    )

    for span in trace.data.spans:
        inputs = span.inputs or {}
        outputs = span.outputs or {}
        kwargs = inputs.get("kwargs") if isinstance(inputs, dict) else None
        kwargs = kwargs if isinstance(kwargs, dict) else {}

        ticket_id = None
        if isinstance(inputs, dict) and "ticket_id" in inputs:
            ticket_id = inputs["ticket_id"]
        elif "ticket_id" in kwargs:
            ticket_id = kwargs["ticket_id"]
        if ticket_id is None:
            continue
        ticket_id = int(ticket_id)
        row = by_ticket[ticket_id]
        row["outputs"]["tools_called"].append(span.name)

        if span.name == "get_ticket" and isinstance(outputs, dict):
            row["inputs"] = {
                "ticket_id": ticket_id,
                "subject": outputs.get("subject"),
                "body": outputs.get("body"),
                "customer": outputs.get("customer"),
            }
        elif span.name in ("triage_ticket", "agent_run", "process_ticket"):
            src = kwargs if span.name == "triage_ticket" else outputs
            if isinstance(src, dict):
                for key in ("category", "priority", "reason", "needs_human"):
                    if key in src and src[key] is not None:
                        row["outputs"][key] = src[key]
        elif span.name == "get_knowledge_articles":
            if "query" in kwargs:
                row["outputs"]["kb_queries"].append(kwargs["query"])
            if isinstance(outputs, dict) and outputs.get("result"):
                row["outputs"]["kb_results"].extend(outputs["result"])
        elif span.name == "write_reply":
            row["outputs"]["reply"] = kwargs.get("reply") or (
                outputs.get("reply") if isinstance(outputs, dict) else None
            )
        elif span.name == "resolve_ticket" and isinstance(outputs, dict):
            row["outputs"]["status"] = outputs.get("status")

    records = []
    for ticket_id, row in sorted(by_ticket.items()):
        if not row["inputs"]:
            row["inputs"] = {"ticket_id": ticket_id}
        records.append(row)
    return records


def upsert_dataset(experiment_id: str, trace):
    """Get or create the eval dataset, then merge ticket-level records from the trace."""

    try:
        dataset = get_dataset(name=DATASET_NAME)
    except MlflowException:
        dataset = create_dataset(name=DATASET_NAME, experiment_id=experiment_id)

    records = records_from_trace(trace) or [
        {
            "inputs": trace.data.request,
            "outputs": trace.data.response,
        }
    ]
    return dataset.merge_records(records)


def setup_gateway() -> str:
    """Upsert AI Gateway secret/model/endpoint from OPENAI_* env vars; return gateway:/name."""

    tracking_uri = os.environ["MLFLOW_TRACKING_URI"]
    participant = os.environ.get("PARTICIPANT_NAME", "local")
    api_key = os.environ["OPENAI_API_KEY"]
    api_base = os.environ.get("OPENAI_BASE_URL") or os.environ["OPENAI_API_BASE"]
    model_name = os.environ.get("OPENAI_MODEL", "gpt-4o-mini")

    secret_name = f"{participant}-openai"
    definition_name = f"{participant}-model"
    endpoint_name = participant

    mlflow.set_tracking_uri(tracking_uri)
    mlflow.gateway.set_gateway_uri(tracking_uri)
    store = _get_store()

    secrets = {s.secret_name: s for s in store.list_secret_infos()}
    if secret_name in secrets:
        secret = store.update_gateway_secret(
            secret_id=secrets[secret_name].secret_id,
            secret_value={"api_key": api_key},
            auth_config={"api_base": api_base},
            updated_by=participant,
        )
    else:
        secret = store.create_gateway_secret(
            secret_name=secret_name,
            secret_value={"api_key": api_key},
            provider="openai",
            auth_config={"api_base": api_base},
            created_by=participant,
        )

    definitions = {d.name: d for d in store.list_gateway_model_definitions()}
    if definition_name in definitions:
        definition = store.update_gateway_model_definition(
            model_definition_id=definitions[definition_name].model_definition_id,
            secret_id=secret.secret_id,
            model_name=model_name,
            provider="openai",
            updated_by=participant,
        )
    else:
        definition = store.create_gateway_model_definition(
            name=definition_name,
            secret_id=secret.secret_id,
            provider="openai",
            model_name=model_name,
            created_by=participant,
        )

    model_configs = [
        GatewayEndpointModelConfig(
            model_definition_id=definition.model_definition_id,
            linkage_type=GatewayModelLinkageType.PRIMARY,
        )
    ]
    try:
        endpoint = store.get_gateway_endpoint(name=endpoint_name)
        store.update_gateway_endpoint(
            endpoint_id=endpoint.endpoint_id,
            model_configs=model_configs,
            updated_by=participant,
            usage_tracking=False,
        )
    except RestException:
        store.create_gateway_endpoint(
            name=endpoint_name,
            model_configs=model_configs,
            created_by=participant,
            usage_tracking=False,
        )

    return f"gateway:/{endpoint_name}"
