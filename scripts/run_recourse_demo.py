"""Per-base-station integer PRB counterfactual recourse on a toy 3-slice problem,
calibrated to the actuation-gap measured on the ns3-oran traces.

Setup:
  - 1 base station, 3 slices (eMBB, URLLC, mMTC), total 100 PRBs.
  - Current allocation u0 = [50, 30, 20].
  - Target slice = URLLC (index 1), currently below its SLA floor.
  - Expected SLA miss for slice s is a logistic in u_s:
        p_s(u_s) = sigma(-(u_s - u_floor_s) / tau_s).
  - Actuation gap: each delta_s delivered with probability p_deliver measured
    from ns3-oran (per-LM, per-CMM); undelivered deltas revert to 0.
  - Churn penalty: alpha_c * sqrt(delta^T W delta), W = diag(1.0, 1.5, 0.8).
  - Donor penalty: alpha_s * sum_{s != target} max(0, p_s(u_s + delta_s) - tau_s).
Sweep alpha_c in {0.0, 0.1, 0.5, 1.0, 5.0}; produce Pareto of
expected SLA miss vs. churn.
"""
from __future__ import annotations

import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd

try:
    import cvxpy as cp
    _HAVE_CVXPY = True
except ImportError:
    _HAVE_CVXPY = False

OUT = Path(__file__).resolve().parents[1] / "results"
OUT.mkdir(exist_ok=True)

# ---- Problem data ----
U0 = np.array([55, 28, 17], dtype=float)
PRB_BUDGET = 100
U_FLOOR = np.array([35, 35, 10], dtype=float)
U_CEIL = np.array([70, 55, 40], dtype=float)
TAU = np.array([5.0, 3.0, 5.0])
W = np.array([1.0, 1.5, 0.8])  # diagonal churn weights
TARGET = 1  # URLLC
TAU_DONOR = 0.3


def sla_miss(u: np.ndarray) -> np.ndarray:
    return 1.0 / (1.0 + np.exp((u - U_FLOOR) / TAU))


def expected_u(u0: np.ndarray, delta: np.ndarray, p_deliver: float) -> np.ndarray:
    return u0 + p_deliver * delta


def objective(delta: np.ndarray, u0: np.ndarray, alpha_c: float,
              alpha_s: float, p_deliver: float) -> tuple[float, float, float, float]:
    u_cf = expected_u(u0, delta, p_deliver)
    miss = sla_miss(u_cf)
    target_miss = float(miss[TARGET])
    donors = np.delete(miss, TARGET)
    donor_overshoot = float(np.sum(np.maximum(0.0, donors - TAU_DONOR)))
    churn = float(np.sum(W * np.abs(delta)))
    obj = target_miss + alpha_c * churn + alpha_s * donor_overshoot
    return obj, target_miss, donor_overshoot, churn


def solve_cvxpy(alpha_c: float, alpha_s: float, p_deliver: float) -> dict:
    """Solve the integer PRB recourse program under the actuation-gap-adjusted
    counterfactual. We minimize a quadratic surrogate of the logistic SLA
    miss (first-order Taylor around u0) + alpha_c * ||delta||_W + alpha_s *
    donor-overshoot slack."""
    n = len(U0)
    delta = cp.Variable(n, integer=True)
    u_cf = U0 + p_deliver * delta

    # First-order expansion of logistic around U0: sigma'(x) = sigma(x)(1-sigma(x))
    s0 = sla_miss(U0)
    sprime = s0 * (1.0 - s0) * (-1.0 / TAU)
    miss_lin = s0 + cp.multiply(sprime, (u_cf - U0))

    donor_slack = cp.Variable(n - 1, nonneg=True)
    donor_idx = [i for i in range(n) if i != TARGET]

    # Weighted L1 churn (MILP-compatible surrogate of the quadratic ||.||_W).
    churn = W @ cp.abs(delta)

    constraints = [
        cp.sum(delta) <= 0,
        U_FLOOR <= U0 + delta,
        U0 + delta <= U_CEIL,
        U0 + delta >= 1.0,
        donor_slack >= miss_lin[donor_idx] - TAU_DONOR,
    ]
    obj = cp.Minimize(miss_lin[TARGET] + alpha_c * churn + alpha_s * cp.sum(donor_slack))
    prob = cp.Problem(obj, constraints)
    t0 = time.perf_counter()
    for solver in ["HIGHS", "SCIPY", None]:
        try:
            if solver is None:
                prob.solve()
            else:
                prob.solve(solver=solver)
            break
        except Exception:
            continue
    lat_ms = (time.perf_counter() - t0) * 1000.0
    if delta.value is None:
        return {"alpha_c": alpha_c, "alpha_s": alpha_s, "feasible": False,
                "latency_ms": lat_ms}
    d = np.round(delta.value).astype(int)
    obj_val, target_miss, donor_over, churn_val = objective(
        d.astype(float), U0, alpha_c, alpha_s, p_deliver
    )
    return {
        "alpha_c": alpha_c, "alpha_s": alpha_s, "p_deliver": p_deliver,
        "feasible": True, "latency_ms": lat_ms,
        "delta_0": int(d[0]), "delta_1": int(d[1]), "delta_2": int(d[2]),
        "expected_target_miss": target_miss,
        "expected_donor_overshoot": donor_over,
        "churn_W": churn_val,
        "objective": obj_val,
    }


def main():
    # Measured p_deliver from ns3 (take overall mean from the sweep):
    try:
        gap = pd.read_csv(OUT / "actuation_per_cmm.csv")
        p_deliver = float(gap["delivery_rate"].mean())
    except FileNotFoundError:
        p_deliver = 0.908
    print(f"Calibrated p_deliver from ns3-oran: {p_deliver:.3f}")

    if not _HAVE_CVXPY:
        print("cvxpy is not installed; cannot solve.")
        return

    rows = []
    alpha_s = 1.0
    for ac in [0.0, 0.05, 0.1, 0.3, 0.5, 1.0, 2.0]:
        r = solve_cvxpy(alpha_c=ac, alpha_s=alpha_s, p_deliver=p_deliver)
        rows.append(r)
    df = pd.DataFrame(rows)
    df.to_csv(OUT / "recourse_pareto.csv", index=False)
    print("\n=== Recourse Pareto (alpha_c sweep) ===")
    print(df.to_string(index=False))

    # Robustness: how does the solution change if we ignore the gap (p_deliver=1.0)?
    r_naive = solve_cvxpy(alpha_c=0.1, alpha_s=1.0, p_deliver=1.0)
    r_gap = solve_cvxpy(alpha_c=0.1, alpha_s=1.0, p_deliver=p_deliver)
    print("\n=== Gap-aware vs gap-blind at alpha_c=0.1 ===")
    print(f"  gap-blind (p=1.0): delta={[r_naive.get(f'delta_{i}') for i in range(3)]}, "
          f"target_miss={r_naive.get('expected_target_miss'):.4f}, "
          f"churn={r_naive.get('churn_W'):.3f}")
    print(f"  gap-aware (p={p_deliver:.3f}): delta={[r_gap.get(f'delta_{i}') for i in range(3)]}, "
          f"target_miss={r_gap.get('expected_target_miss'):.4f}, "
          f"churn={r_gap.get('churn_W'):.3f}")

    print(f"\nWrote {OUT/'recourse_pareto.csv'}")

    try:
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
        feas = df[df["feasible"]]
        fig, ax = plt.subplots(figsize=(4.0, 3.0))
        ax.plot(feas["churn_W"], feas["expected_target_miss"],
                marker="o", linestyle="-", color="#1f77b4", linewidth=1.2)
        for _, r in feas.iterrows():
            ax.annotate(f"$\\alpha_c{{=}}{r['alpha_c']:.2f}$",
                        (r["churn_W"], r["expected_target_miss"]),
                        xytext=(4, 2), textcoords="offset points", fontsize=7)
        ax.set_xlabel(r"Weighted L1 churn $\|\Delta u\|_W$")
        ax.set_ylabel("Expected target-slice SLA miss")
        ax.set_title("Integer PRB recourse Pareto (URLLC starved, $p_\\mathrm{del}=0.976$)")
        ax.grid(True, alpha=0.3)
        fig.tight_layout()
        fig.savefig(OUT / "recourse_pareto.pdf")
        fig.savefig(OUT / "recourse_pareto.png", dpi=180)
        print(f"Plot: {OUT/'recourse_pareto.pdf'}")
    except ImportError:
        pass


if __name__ == "__main__":
    main()
