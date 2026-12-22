# Causal O-RAN Recourse

**Paper:** _Actuation-Aware Interventional Counterfactual Resource Control for Strongly Coupled Multi-xApp Conflicts in Open RAN_

Primary flagship project of the two-paper portfolio.
Authors: Jaloliddin Toychiboyev (New Uzbekistan University, MSc AI & ML) and
Mahmudjon A. Sadikov (TUIT), with faculty supervision.

> This repository was originally created as `xai-kpi-degradation`. The original
> Raca 4G LTE / XAI-KPI-degradation draft lives on the branch
> `v0-legacy-raca-draft` and is being refactored into a separate repository
> (`ran-impairment-survival`) for the parallel paper, _Physics-Bounded Latent
> Service-Impairment Filtering and Multi-State Inter-RAT Survival in Partially
> Observed Cellular Networks_.

## Scientific Contribution (In One Paragraph)

Multi-vendor Open RAN deployments execute concurrent xApps over shared radio
resources, creating direct, indirect, and implicit control conflicts. Recent
work covers (a) graph-ECDF prediction of conflict impact (PACIFISTA, INFOCOM
2026), (b) GCN-based conflict prediction on synthesized data (GRAPHICA, IEEE
TMC 2026), (c) SHAP attribution (XAI4C, IEEE VTM Oct. 2025), (d) command-bus
intent detection on real hardware (arXiv:2610.32254v1, Oct. 2026), (e)
pre-actuation lifecycle synchronization (VeraRAN, arXiv:2608.01047v3), (f)
offline counterfactual attribution over logged E2/A1/O1 chains (Context Graph,
arXiv:2611.16879v1), and (g) confidence-aware two-xApp triage
(arXiv:2611.13516v1). None of these jointly address the **actuation gap** (the
measured discrepancy between requested PRB intents and realized allocations),
**online feedback-coupled counterfactual recourse** across heterogeneous
multi-slice xApps, or **feasibility-constrained integer PRB recourse** under
SLA floors and donor-slice penalties.

We propose an **actuation-aware, interventional counterfactual
resource-control framework** combining:

1. **Actuation-Gap Modeling.** An explicit soft-cap response model
   `P(a_t^del | a_t^req, y_{t-1})` linking requested slice/UE control intents
   to realized allocations.
2. **Provenance-Tagged DSCM.** A Dynamic Structural Causal Model whose edges
   and lags are classified into five provenance tiers (physical, protocol,
   observational, interventional, assumed).
3. **Integer PRB Counterfactual Recourse.** A per-base-station solver with
   symmetric positive-definite churn cost, SLA floors, and donor-slice
   penalties.
4. **Confidence-Gated Execution.** Uncertainty-calibrated
   tolerate/defer/mitigate gating generalized beyond 2-xApp pairs.

## Target Venues (In Order of Preference)

1. _ACM MobiCom_
2. _IEEE INFOCOM_
3. _IEEE Transactions on Mobile Computing_ (TMC)
4. _IEEE Transactions on Network and Service Management_ (TNSM)

## Repository Layout

```
.
├── paper/                 # LaTeX source for the manuscript
│   ├── main.tex           # IEEEtran journal template entry point
│   ├── references.bib     # verified bibliography
│   ├── sections/          # modular section files
│   └── figures/           # placeholder figures
├── src/
│   ├── causal/            # DSCM + integer PRB recourse solver
│   ├── models/            # actuation-gap response model
│   ├── baselines/         # PACIFISTA, GRAPHICA, XAI4C, AE-MAPPO replicas
│   ├── data/              # Colosseum / OCUDU / TelecomTS loaders
│   └── evaluation/        # interventional + classical metrics
├── configs/               # YAML experiment configs
├── scripts/               # train / evaluate / dataset preparation entry points
├── data/README.md         # dataset download and checksum instructions
├── tests/                 # smoke tests
├── requirements.txt
├── LICENSE                # MIT
└── .gitignore
```

## Installation

```bash
python -m venv .venv
source .venv/bin/activate   # on Windows: .venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

## Running the Experimental Protocol

All experimental numbers in `paper/main.tex` are currently placeholder
(`[PENDING RUN]`). Research-integrity policy: no number is added to the
manuscript until it is produced by `scripts/train.py` and `scripts/evaluate.py`
from a seeded run on a published dataset release.

```bash
python scripts/train.py --config configs/default.yaml --seed 1
python scripts/evaluate.py --config configs/default.yaml --seed 1
```

## Testbed Access

**Primary (external):** Colosseum / OpenRAN Gym at Northeastern University
(256 SDRs, 128 SRNs). Submit a New Team Request and email
`colosseum@northeastern.edu`. Non-U.S. eligibility is not explicitly
documented on the public portal; request confirmation before planning
experiments there.

**Fallback (self-hosted):** OCUDU + Open5GS + Near-RT RIC + USRP (or ZMQ RF
front-end), matching the setup used in arXiv:2610.32254v1. For emulation
without hardware, use `ns3-oran` (see arXiv:2611.13516v1).

## Ethics and Data Handling

This repository uses **only** publicly released datasets and open testbeds.
No operator-internal or employer data is included or will be ingested.

## Citing

If you use any file in this repository, please cite the manuscript (bibkey
provided once the venue is confirmed).
