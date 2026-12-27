# Reviewer Brief — Paper 2

**Title.** *Actuation-Aware Interventional Counterfactual Resource Control for Strongly Coupled Multi-xApp Conflicts in Open RAN.*

**Authors.** Jaloliddin To'ychiboyev (NewUU), Abdug'ofur O. Rakhimov (TUIT), Mahmudjon A. Sadikov (TUIT).

**Target venue.** A Q1 Open-RAN / networking / causal-ML venue (final choice open — draft kept un-trimmed so section budget is flexible).

**Repository.** `https://github.com/jaloliddintoychiboyev/causal-oran-recourse`
**Overleaf (edit access).** *[paste the Share → Link Sharing → "Read & Edit" URL here]*

---

## 1. What problem does this paper solve?

Open RAN lets multiple independent **xApps** (micro-services at the Near-RT RIC) compete to control the same radio resources in near-real-time. Two xApps that both decide "move this UE to another cell", or "increase the slice's PRB cap", will produce **conflicts** that today's Conflict Mitigation Modules (CMMs) resolve with simple last-writer-wins or static-priority rules. These rules collapse under three realistic stresses: (a) **actuation gap** — what an xApp *requests* is not what the scheduler *delivers*; (b) **processing-delay stress** — a slower xApp is simply dropped under a DROP-late policy and never participates; (c) **feedback coupling** — one xApp's action changes the inputs the other xApp sees, making observational correlations unreliable.

Our paper proposes an **actuation-aware, interventional-causal, counterfactual-recourse** framework that explicitly models the gap, builds a provenance-tagged causal graph, and solves a constrained integer PRB-reallocation program under SLA floors and donor-slice penalties. The output is an action the Near-RT RIC can defensibly justify.

## 2. Who have we read (the key references we lean on)

Closest prior works and Q1 surveys used as background:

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

## 3. What this paper contributes

1. An **explicit soft-cap actuation-gap response model** $g_\theta$ linking requested slice/UE intents to realized allocations — first-class model, not a correction layer.
2. A **provenance-tagged Dynamic Structural Causal Model (DSCM)** with every edge and lag labeled by one of five tiers: *physical, protocol, observational, interventional, assumed* — so a reviewer can tell which claims are safe vs which depend on assumption.
3. A **per-base-station integer PRB counterfactual-recourse solver** under SLA floors and donor-slice penalties with a symmetric positive-definite churn weight.
4. **Confidence-gated execution** (tolerate / defer / mitigate) using ensemble disagreement + conformal residual intervals.
5. **Appendix A: a proof of an $H$-step counterfactual rollout-error bound** with Lemma + Theorem + a tightness Proposition on a directed linear chain.
6. **Real ns3-oran two-xApp (CCO + ESO) conflict scenario** with 4-seed × 2-CMM sweep, 8 collected SQLite traces, and the actuation-gap statistics measured empirically.
7. **Integer-recourse Pareto sweep** calibrated by the measured gap, showing the SLA-miss vs churn trade-off and the $+1.4\%$ optimism of a gap-blind predictor against a gap-aware one on the same integer action.

## 4. What's in the draft right now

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

- **Delivery fraction (both CMMs identical):** $0.908 \pm 0.072$. Under processing-delay stress one xApp is systematically starved — the RSRP xApp lands **zero** commands across all 8 runs. Both baseline CMMs collapse to the same statistics because there is no conflict at the CMM layer to mitigate; **the recourse must happen upstream** (at the Non-RT rApp during LM training).
- **Actuation latency, delivered commands:** $136 \pm 162$ ms. The spread quantifies why the soft-cap response model is necessary even without a CMM collision.
- **Integer PRB recourse (HiGHS MILP, median solver 41 ms):** full Pareto curve from $\alpha_c{=}0$ (aggressive $\Delta \mathbf{u} = (-20,+24,-4)$, target SLA miss $\approx 0$, churn 59.2) to $\alpha_c{\ge}0.05$ plateau ($\Delta \mathbf{u} = (-4,+7,-3)$, miss 0.51, churn 16.9).
- **Gap-aware vs gap-blind, same integer action:** gap-blind predictor reports 0.500 expected SLA miss, gap-aware reports 0.514 — **$+1.4\%$ absolute optimism** of the gap-blind view, in the direction that makes a conflict system falsely confident.

## 6. Where I'd like your eyes

- §3 (system model) — is the actuation-gap formalism $A_t^{\mathrm{req}} \to A_t^{\mathrm{del}}$ cleanly stated? Would a Q1 reviewer find the notation self-contained?
- §4.2 (provenance-tagged DSCM) — is the 5-tier edge labeling (phys / prot / obs / int / asm) justified clearly enough, or does it need a worked example?
- Appendix A — is the proof of the $H$-step rollout bound rigorous? The induction + path-weight argument assumes stationary intervention + Lipschitz composition — are those assumptions acceptable?
- §5 as a whole — the ns3-oran observational results are *preliminary*; the planned interventional corpus (scripted $do$-interventions on PRB caps) is still pending. Is the current §5 enough for a first full submission (with the interventional sweep framed as follow-up), or should we collect the interventional corpus first?
- §6 conclusion — does the framing ("CMM policies collapse → recourse must move upstream to the rApp") read as the main take-away, or would you want it stated differently?

The GitHub repo has the ns3-oran scenario source, every SQLite trace, the analysis scripts, and the figure-generation code needed to reproduce every number above.
