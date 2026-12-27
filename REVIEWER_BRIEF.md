# Paper 2 — Project Overview

**Title.** *Actuation-Aware Interventional Counterfactual Resource Control for Strongly Coupled Multi-xApp Conflicts in Open RAN.*

**Authors.** Jaloliddin To'ychiboyev (NewUU), Abdug'ofur O. Rakhimov (TUIT), Mahmudjon A. Sadikov (TUIT).

**Repository.** `https://github.com/jaloliddintoychiboyev/causal-oran-recourse`

---

## 1. What problem does this paper solve?

Open RAN lets multiple independent **xApps** (micro-services at the Near-RT RIC) compete to control the same radio resources in near-real-time. Two xApps that both decide "move this UE to another cell", or "increase the slice's PRB cap", will produce **conflicts** that today's Conflict Mitigation Modules (CMMs) resolve with simple last-writer-wins or static-priority rules. These rules collapse under three realistic stresses: (a) **actuation gap** — what an xApp *requests* is not what the scheduler *delivers*; (b) **processing-delay stress** — a slower xApp is simply dropped under a DROP-late policy and never participates; (c) **feedback coupling** — one xApp's action changes the inputs the other xApp sees, making observational correlations unreliable.

**Who established these problem statements, with venue rank:**

- **Polese et al., IEEE Communications Surveys & Tutorials, 2023 (Q1, IF 35.6)** — Q1 survey on O-RAN architecture, interfaces, and research challenges. Our framing of the Near-RT RIC + E2 + xApp stack comes straight from this survey's taxonomy.
- **Brach del Prever et al., IEEE Transactions on Mobile Computing, 2025 (Q1, IF 7.9)** — PACIFISTA: the current benchmark for conflict evaluation at the RIC. We position against it as "observational, not interventional".
- **Wadud et al., arXiv 2611.38917 (2026) — lifecycle survey** — surveys conflict management across SON / CAN / O-RAN; identifies the open gap on *post-resolution verification* which this paper fills.

This paper proposes an **actuation-aware, interventional-causal, counterfactual-recourse** framework that explicitly models the gap, builds a provenance-tagged causal graph, and solves a constrained integer PRB-reallocation program under SLA floors and donor-slice penalties.

## 2. Key references — role in the paper

Format: **[role] Reference (venue, rank).** — what we take from it.

### Problem statement and surveys

- **[Q1 survey]** Polese et al., IEEE Communications Surveys & Tutorials, 2023. — O-RAN architecture taxonomy we build on.
- **[Survey]** Wadud et al., arXiv 2611.38917 (2026). — Conflict-management lifecycle; identifies the verification gap we fill.
- **[Q1 journal]** Brik et al., IEEE Communications Surveys & Tutorials, 2024. — XAI in 6G O-RAN; cited for the explainability / confidence-gating requirement.

### Closest prior works on the same problem

- **[Closest prior / benchmark]** Brach del Prever et al., IEEE Transactions on Mobile Computing, 2025 (Q1) — **PACIFISTA**: conflict evaluation framework. We extend it by making actions interventional, not observational.
- **[Closest prior / benchmark]** Brach del Prever et al., Proc. IEEE INFOCOM 2026 — Predicting Conflict Impact; the follow-up to PACIFISTA.
- **[Prior scenario]** Wadud et al., arXiv 2611.13516 (2026) — **Confidence-Aware xApp Conflict Triage**. The two-xApp (CCO + ESO) ns3-oran scenario we implement and extend is a generalization of theirs.
- **[Q1 journal baseline]** Varshney et al., IEEE Vehicular Technology Magazine, 2025 (Q1) — **XAI4C**: explainable conflict detection in the Near-RT RIC. Cited as the explainability baseline.
- **[Baseline]** Al Shami et al., arXiv 2503.03523 (2025) — **GRAPHICA**: GCN-based xApp conflict prediction. Cited as the structural-learning baseline.
- **[Baseline]** Marantis et al., IEEE Transactions on Vehicular Technology, 2026 (Q1 journal, IF 6.1) — **DS-RAN-XAP**: dual-stage explainable anomaly prediction.
- **[Baseline]** Fatehi et al., accepted to IEEE ICC, arXiv 2602.11076 (2026) — **AE-MAPPO**: attention-enhanced multi-agent PPO for RAN slicing.
- **[Baseline]** Sun et al., ACM MobiCom 2024 — **SpotLight**: Q1 anomaly-detection baseline in Open RAN.

### Methodological scaffolding

- **[Framework we adapt]** Wachter, Mittelstadt, Russell, Harvard JOLT 2017. — The original *counterfactual recourse* paradigm. We adapt it for integer PRB allocation under SLA floors.
- **[Q1 journal]** Runge et al., Science Advances, 2019 (Q1, IF 11.7) — **PCMCI+**: time-series causal discovery. Used to populate observational-tier DSCM edges.
- **[Conference method]** Pamfil et al., Proc. AISTATS 2020 — **DYNOTEARS**: structure learning from time-series data. Complementary to PCMCI+.
- **[Conference method]** Angelopoulos et al., Proc. ICLR 2024 — **Conformal Risk Control**: the calibration method behind our tolerate / defer / mitigate confidence gate.

### Testbed and simulator

- **[Q1 journal testbed]** Polese et al., IEEE Transactions on Mobile Computing, 2022 (Q1) — **ColO-RAN**: the Colosseum-based testbed we cite for pending extension.
- **[Simulator]** NIST ns3-oran module (public release). — The actual simulator we run the 4-seed × 2-CMM sweep in.

## 3. Contributions — with the paper each one builds on / improves over

| # | Contribution | Builds on | Improves over |
|---|---|---|---|
| 1 | **Explicit soft-cap actuation-gap response model** $g_\theta$ linking requested → realized allocations | 3GPP scheduler specs | PACIFISTA (Brach del Prever 2025) which treats the actuation layer as transparent |
| 2 | **Provenance-tagged Dynamic Structural Causal Model** with 5-tier edges (*phys / prot / obs / int / asm*) | PCMCI+ (Runge 2019) for obs-tier, DYNOTEARS (Pamfil 2020) for structure | Observational-only conflict graphs (GRAPHICA, Al Shami 2025) where edges carry no evidence label |
| 3 | **Per-base-station integer PRB counterfactual-recourse solver** under SLA floors + donor penalties + SPD churn weight | Wachter 2017 (counterfactual recourse formalism) | Continuous or rule-based baselines that violate the integer feasibility of the PRB allocator |
| 4 | **Confidence-gated execution** (tolerate / defer / mitigate) using ensemble disagreement + conformal residuals | Angelopoulos 2024 (conformal risk control) | Wadud 2026 (triage) generalised beyond the two-xApp pair |
| 5 | **Appendix A proof** of $H$-step counterfactual rollout-error bound (Lemma + Theorem + tightness Proposition) | Lipschitz-composition arguments standard in SCM literature | Papers that report rollout accuracy without a provable bound |
| 6 | **ns3-oran two-xApp scenario** (178-line C++, 3 eNBs + 4 UEs, 4 seeds × 2 CMM policies) with SQLite instrumentation | Wadud 2026 scenario | Their single-CMM, two-xApp smoke test |
| 7 | **Integer-recourse Pareto sweep** calibrated by the measured delivery fraction (0.908); shows $+1.4\%$ optimism of gap-blind predictor | Our own actuation-gap fit (contribution 6) | Prior recourse evaluations that use $p_{\mathrm{del}}=1$ implicitly |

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

- **Delivery fraction (both CMMs identical):** $0.908 \pm 0.072$. Under processing-delay stress one xApp is systematically starved — the RSRP xApp lands **zero** commands across all 8 runs. Both baseline CMMs collapse to the same statistics because there is no conflict at the CMM layer to mitigate; the recourse must happen upstream.
- **Actuation latency, delivered commands:** $136 \pm 162$ ms. The spread quantifies why the soft-cap response model is necessary even without a CMM collision.
- **Integer PRB recourse (HiGHS MILP, median solver 41 ms):** full Pareto curve from $\alpha_c{=}0$ (aggressive $\Delta \mathbf{u} = (-20,+24,-4)$, target SLA miss $\approx 0$, churn 59.2) to $\alpha_c{\ge}0.05$ plateau ($\Delta \mathbf{u} = (-4,+7,-3)$, miss 0.51, churn 16.9).
- **Gap-aware vs gap-blind, same integer action:** gap-blind predictor reports 0.500 expected SLA miss, gap-aware reports 0.514 — $+1.4\%$ absolute optimism of the gap-blind view.

The repository contains the ns3-oran scenario source, every SQLite trace, the analysis scripts, and the figure-generation code needed to reproduce every number above.
