"""Evaluation deep module: held-out ground-truth benchmark and CI quality gate."""

from northstar.evaluation.runner import (
    BucketScore,
    EvalRunSummary,
    FailureCase,
    ModelEvalSummary,
    populate_demo_replay,
    run_eval,
)

__all__ = [
    "BucketScore",
    "EvalRunSummary",
    "FailureCase",
    "ModelEvalSummary",
    "populate_demo_replay",
    "run_eval",
]
