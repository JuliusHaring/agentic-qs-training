from __future__ import annotations

import os

import mlflow


def setup_mlflow(autolog: bool = False):
    experiment = mlflow.set_experiment(os.environ.get("PARTICIPANT_NAME", "local"))
    if autolog:
        mlflow.pydantic_ai.autolog()
    return experiment
