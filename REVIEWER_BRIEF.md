# Paper 2 — Project Overview

**Title.** *Actuation-Aware Interventional Counterfactual Resource Control for Strongly Coupled Multi-xApp Conflicts in Open RAN.*

**Authors.** Jaloliddin To'ychiboyev (NewUU), Abdug'ofur O. Rakhimov (TUIT), Mahmudjon A. Sadikov (TUIT).

**Repository.** `https://github.com/jaloliddintoychiboyev/causal-oran-recourse`

---

## 1. What problem does this paper solve?

Open RAN lets multiple independent **xApps** (micro-services at the Near-RT RIC) compete to control the same radio resources in near-real-time. Two xApps that both decide "move this UE to another cell", or "increase the slice's PRB cap", will produce **conflicts** that today's Conflict Mitigation Modules (CMMs) resolve with simple last-writer-wins or static-priority rules. These rules collapse under three realistic stresses: (a) **actuation gap** — what an xApp *requests* is not what the scheduler *delivers*; (b) **processing-delay stress** — a slower xApp is simply dropped under a DROP-late policy and never participates; (c) **feedback coupling** — one xApp's action changes the inputs the other xApp sees, making observational correlations unreliable.

This paper proposes an **actuation-aware, interventional-causal, counterfactual-recourse** framework that explicitly models the gap, builds a provenance-tagged causal graph, and solves a constrained integer PRB-reallocation program under SLA floors and donor-slice penalties.

## 2. Key references used

- **Polese *et al.* (IEEE TMC 2022) — ColO-RAN** and **Polese *et al.* (IEEE Communications Surveys & Tutorials, 2023)** — Q1 survey on O-RAN architecture; the testbed we emulate.
- **Brach del Prever *et al.* (IEEE TMC 2025, 2026) — PACIFISTA + INFOCOM 2026 extension** — the current benchmark for conflict evaluation at the RIC level.
- **Al Shami *et al.* (arXiv 2503.03523, 2025) — GRAPHICA** — graph-convolutional conflict prediction.
- **Varshney *et al.* (IEEE Vehicular Technology Magazine, 2025) — XAI4C** — explainable conflict detection in the Near-RT RIC.
- **Wadud *et al.* (arXiv 2611.13516, 2611.38917) — Confidence-Aware Triage + lifecycle survey** — the two-xApp scenario we extend with an actuation-gap model.
- **Sun *et al.* (ACM MobiCom 2024) — SpotLight** — Q1 anomaly-detection baseline in Open RAN.
- **Marantis *et al.* (IEEE TVT 2026) — DS-RAN-XAP** — dual-stage explainable anomaly prediction.
- **Runge *et al.* (Science Advances 2019) — PCMCI+**, **Pamfil *et al.* (AISTATS 2020) — DYNOTEARS** — causal discovery for time series we build on.
- **Wachter *et al.* (Harvard JOLT 2017)** — the original *counterfactual recourse* paradigm.
- **Angelopoulos *et al.* (ICLR 2024) — Conformal Risk Control** — the calibration method behind our tolerate / defer / mitigate gate.

## 3. Contributions

1. An **explicit soft-cap actuation-gap response model** $g_\theta$ linking requested slice/UE intents to realized allocations — first-class model, not a correction layer.
2. A **provenance-tagged Dynamic Structural Causal Model (DSCM)** with every edge and lag labeled by one of five tiers: *physical, protocol, observational, interventional, assumed*.
3. A **per-base-station integer PRB counterfactual-recourse solver** under SLA floors and donor-slice penalties with a symmetric positive-definite churn weight.
4. **Confidence-gated execution** (tolerate / defer / mitigate) using ensemble disagreement + conformal residual intervals.
5. **Appendix A: a proof of an $H$-step counterfactual rollout-error bound** with Lemma + Theorem + a tightness Proposition on a directed linear chain.
6. **Real ns3-oran two-xApp (CCO + ESO) conflict scenario** with 4-seed × 2-CMM sweep, 8 collected SQLite traces, and actuation-gap statistics measured empirically.
7. **Integer-recourse Pareto sweep** calibrated by the measured gap, showing the SLA-miss vs churn trade-off and the $+1.4\%$ optimism of a gap-blind predictor on the same integer action.

## 4. Draft state

| Section | Status |
|---|---|
| §1 Introduction | Complete. Positions against PACIFISTA, Wadud triage, GRAPHICA. |
| §2 Related work | Complete. 5 categories of baselines mapped. |
| §3 System model | Complete. Actuation gap, soft-cap, DSCM formalism. |
| §4 Methodology | Complete. Objective, soft-cap, DSCM learning, integer recourse, confidence gate, xApp/rApp split. |
| §5 Experiments | Complete up to interventional corpus: testbed + baselines + metrics + 3 preliminary subsections (ns3-oran two-xApp conflict, actuation-gap fit on 84 events, integer-recourse Pareto with figure). |
| §6 Conclusion | Complete. |
| Appendix A | Complete proof. |
| References | 23 entries, zero `\TODO` left. |

## 5. Headline results

Collected from an ns3-oran simulation of the Wadud-style two-xApp (distance-based CCO + RSRP-based ESO) handover-conflict scenario — 3 eNBs, 4 UEs, 120 s simulated time, 4 seeds × 2 CMM policies = 8 runs:

- **Delivery fraction (both CMMs identical):** $0.908 \pm 0.072$. Under processing-delay stress one xApp is systematically starved — the RSRP xApp lands **zero** commands across all 8 runs. Both baseline CMMs collapse to the same statistics because there is no conflict at the CMM layer to mitigate; the recourse must happen upstream (at the Non-RT rApp during LM training).
- **Actuation latency, delivered commands:** $136 \pm 162$ ms. The spread quantifies why the soft-cap response model is necessary even without a CMM collision.
- **Integer PRB recourse (HiGHS MILP, median solver 41 ms):** full Pareto curve from $\alpha_c{=}0$ (aggressive $\Delta \mathbf{u} = (-20,+24,-4)$, target SLA miss $\approx 0$, churn 59.2) to $\alpha_c{\ge}0.05$ plateau ($\Delta \mathbf{u} = (-4,+7,-3)$, miss 0.51, churn 16.9).
- **Gap-aware vs gap-blind, same integer action:** gap-blind predictor reports 0.500 expected SLA miss, gap-aware reports 0.514 — $+1.4\%$ absolute optimism of the gap-blind view.

The repository contains the ns3-oran scenario source, every SQLite trace, the analysis scripts, and the figure-generation code needed to reproduce every number above.
