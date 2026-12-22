# Data Directory

**Never commit raw datasets to this repository.** This file documents how to
obtain each dataset and lists verified SHA-256 checksums.

## Required Datasets

### 1. Colosseum / OpenRAN Gym ColO-RAN
- Website: https://openrangym.com/datasets/colosseum-coloran-dataset
- Access: Submit a New Team Request and email `colosseum@northeastern.edu`.
- Non-U.S. teams: eligibility is not explicitly documented on the public
  portal. Request confirmation before planning experiments.

### 2. TelecomTS
- Hugging Face release and GitHub code repository.
- 18 KPIs (base station and UE) at 100 ms resolution.
- Note: the dual-trace release has a documented time-alignment offset
  between the BS and UE streams. Handle explicitly during preprocessing.

### 3. SpotLight (robustness sub-study only)
- ACM MobiCom 2024 companion sample.
- Radio: 7,844 rows; platform: 3,235 rows; 60 anomaly intervals (6.4 s
  windows, interval-only labels, no fault-subtype labels).
- License: no explicit license file in the public sample. Use for read-only
  benchmarking and do not redistribute raw data.

### 4. Raca 4G LTE and 5G NR
- MMSys 2018 and 2020. Links in `paper/references.bib`.
- Used only for passive observational graph-stability audits.

### 5. Self-Hosted Fallback Testbed
- OCUDU + Open5GS + USRP X310 (or ZMQ RF).
- Follow the configuration in arXiv:2610.32254v1.
- For emulation without hardware: `ns3-oran` (arXiv:2611.13516v1).

## Layout After Local Preparation

```
data/
├── raw/                 # downloaded source bundles (gitignored)
├── processed/           # cleaned, split parquet files (gitignored)
└── manifests/           # YAML manifests with SHA-256 for every file
```

## Integrity Policy

Every parquet or CSV file we use must appear in a manifest with its
SHA-256 digest. The training entry point refuses to load any file whose
digest does not match.
