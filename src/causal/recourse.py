"""Per-base-station integer PRB counterfactual recourse."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Callable, Sequence

import numpy as np


@dataclass
class RecourseResult:
    delta_u: np.ndarray
    expected_sla_miss: float
    solver_latency_ms: float
    feasible: bool


class IntegerPRBRecourseSolver:
    """Solver for per-BS integer PRB recourse under SLA floors and donor-slice penalties.

    This is a scaffolding implementation. The MISOCP reformulation is
    provided for benchmarking and will be filled in during the experimental
    phase.
    """

    def __init__(
        self,
        churn_weight: float = 0.3,
        donor_penalty: float = 1.0,
        latency_budget_ms: float = 10.0,
    ) -> None:
        self.churn_weight = churn_weight
        self.donor_penalty = donor_penalty
        self.latency_budget_ms = latency_budget_ms

    def solve(
        self,
        current_u: np.ndarray,
        prb_budget: int,
        sla_floors: Sequence[int],
        sla_ceilings: Sequence[int],
        churn_matrix: np.ndarray,
        counterfactual_sla_miss_fn: Callable[[np.ndarray], np.ndarray],
        target_slice_index: int,
        target_threshold: float,
    ) -> RecourseResult:
        """Solve the per-BS integer PRB recourse program.

        TODO: Implement the cutting-plane plus local branch rounding
        routine described in Section IV.C of the manuscript. For now we
        return the no-op action.
        """
        _ = (
            current_u,
            prb_budget,
            sla_floors,
            sla_ceilings,
            churn_matrix,
            counterfactual_sla_miss_fn,
            target_slice_index,
            target_threshold,
        )
        return RecourseResult(
            delta_u=np.zeros_like(current_u),
            expected_sla_miss=float("nan"),
            solver_latency_ms=float("nan"),
            feasible=False,
        )
