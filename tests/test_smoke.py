"""Smoke tests to verify the package imports cleanly."""

from __future__ import annotations


def test_import_root() -> None:
    import src  # noqa: F401


def test_import_causal() -> None:
    from src.causal import IntegerPRBRecourseSolver, ProvenanceTaggedDSCM  # noqa: F401


def test_import_models() -> None:
    from src.models import ActuationGapModel  # noqa: F401


def test_recourse_solver_returns_no_op_when_unimplemented() -> None:
    import numpy as np

    from src.causal import IntegerPRBRecourseSolver

    solver = IntegerPRBRecourseSolver()
    out = solver.solve(
        current_u=np.array([10, 10, 10]),
        prb_budget=30,
        sla_floors=[5, 5, 5],
        sla_ceilings=[20, 20, 20],
        churn_matrix=np.eye(3),
        counterfactual_sla_miss_fn=lambda u: 0.0,
        target_slice_index=0,
        target_threshold=0.1,
    )
    assert out.delta_u.shape == (3,)
