# Explainable Machine Learning for Predicting Cellular Network Performance Degradation Using KPI Data

Predicting — and explaining — short-term downlink throughput degradation in LTE
networks from radio key performance indicators (KPIs).

**Author:** Jaloliddin Toychiboyev ([ORCID 0009-0000-0181-9366](https://orcid.org/0009-0000-0181-9366))
**Supervisor:** Prof. Mahmud, Tashkent University of Information Technologies (TUIT)

> **Status:** analysis complete, manuscript in preparation.

---

## What this does

Given the last five seconds of a mobile user's radio measurements, the model
estimates the probability that downlink throughput will drop below 1 Mbps within
the next ten seconds — and uses SHAP to report *which KPIs drove that estimate*,
so a radio-planning engineer can act on the warning instead of trusting a black box.

The prediction target is the **onset** of degradation: samples where throughput is
already low are excluded, so the model cannot score well by simply restating that
a slow user is slow.

## Key results

Five-fold cross-validation, grouped by recording (no trace appears in both train
and test). Mean ± standard deviation across folds. Positive class = 3.9% of samples.

| Model | ROC-AUC | PR-AUC | Precision | Recall | F1 |
|---|---|---|---|---|---|
| Engineering rule (mean SNR cut-off) | 0.706 ± 0.011 | 0.098 ± 0.014 | 0.119 | 0.264 | 0.163 |
| Logistic regression | 0.798 ± 0.024 | 0.146 ± 0.028 | 0.177 | 0.375 | 0.240 |
| Random forest (default settings) | 0.829 ± 0.013 | 0.210 ± 0.022 | 0.226 | 0.379 | 0.278 |
| Random forest (tuned) | 0.826 ± 0.007 | 0.209 ± 0.020 | 0.215 | 0.415 | 0.282 |
| XGBoost (tuned) | 0.828 ± 0.014 | 0.209 ± 0.024 | 0.239 | 0.395 | 0.293 |

Untuned XGBoost scored below random forest (PR-AUC 0.173); after an equal tuning
budget the two are equivalent. Tuning changes which operating point each model
reaches more than it changes ranking quality.

PR-AUC is the headline metric because the classes are imbalanced: a random
classifier scores ≈ 0.039. The tuned models are therefore ≈ 5× better than chance
and ≈ 2× better than the hand-tuned engineering rule.

**Ablation — radio KPIs only.** Removing recent-throughput features drops the best
ROC-AUC to 0.745, barely above the SNR rule. Phone-side radio measurements alone
explain degradation poorly, which motivates operator-side load counters (PRB
utilisation, active users) that this dataset does not contain.

**Explainability.** In the radio-only model, RSRQ carries the largest share of
attribution (28%), ahead of RSRP (13%). Since RSRQ depends on total received power
— and therefore on load and interference, not coverage alone — this is consistent
with congestion rather than coverage being the dominant driver. The SNR
attribution curve is monotonic and physically sensible: risk rises steadily below
≈ 0 dB and is lowest above 15 dB.

SHAP reports what the model *uses*, not what *causes* degradation. The
handover-recency attribution, for example, varies while the observed degradation
rate across those bins stays flat — the model is combining that feature with
others, so it must not be read causally.

| Figure | Content |
|---|---|
| `figures/shap_groups_radio_only.png` | Share of attribution by KPI family |
| `figures/shap_beeswarm_radio_only.png` | Per-feature direction and spread |
| `figures/shap_dependence_radio.png` | SNR and handover-recency effects |

## Data

This repository does **not** redistribute the dataset. It uses the public 4G LTE
trace dataset of Raca et al.:

> D. Raca, J. J. Quinlan, A. H. Zahran, and C. J. Sreenan, "Beyond Throughput: a
> 4G LTE Dataset with Channel and Context Metrics," in *Proc. ACM Multimedia
> Systems Conference (MMSys)*, Amsterdam, 2018.

Download `LTE_Dataset.zip` from the authors' page
(<https://www.ucc.ie/en/misl/research/datasets/ivid_4g_lte_dataset/>) and unzip it
so the layout is:

```
data/Dataset/{bus,car,pedestrian,static,train}/*.csv
```

**Dataset characteristics.** 134 traces, 174,523 one-second samples, two Irish
commercial operators, five mobility types. After filtering to LTE samples where
the device was actively downloading, 114,322 samples remain; after restricting to
currently-healthy moments with a complete prediction horizon, 90,921 labelled
samples from 129 traces.

**Note on employer data.** No proprietary or operator-internal data is used in
this project. All results come from the public dataset above.

## Reproducing the results

```bash
git clone https://github.com/<your-username>/xai-kpi-degradation.git
cd xai-kpi-degradation
pip install -r requirements.txt

# place the dataset as described above, then:
python src/explore.py            # dataset description and sanity checks
python src/build_features.py     # writes results/features.pkl
python src/train_baselines.py    # baseline table + feature-group ablation
python src/tune.py               # equal-budget hyperparameter search (slowest step)
python src/explain.py            # SHAP attribution and figures
```

On two CPU cores: feature building and baselines take a few minutes each, SHAP
under a minute, and the hyperparameter search 10–15 minutes. No GPU is required.

`notebooks/reproduce.ipynb` runs the same pipeline step by step with explanation
between each stage. It works in JupyterLab and in Google Colab.

## Repository layout

```
src/config.py            all task constants in one place (threshold, horizon, window)
src/explore.py           step 1 - raw dataset description
src/build_features.py    step 2 - filtering, feature engineering, labelling
src/evaluation.py        shared trace-grouped cross-validation helpers
src/train_baselines.py   step 3 - baselines, engineering rule, ablation
src/tune.py              step 4 - equal-budget hyperparameter search
src/explain.py           step 5 - out-of-fold SHAP, figures
notebooks/reproduce.ipynb  narrated end-to-end walkthrough
results/                 metric tables (CSV) written by the scripts
figures/                 figures used in the paper
```

## Methodological choices

Decisions a reviewer would want stated explicitly:

1. **Grouped cross-validation.** Consecutive seconds within a recording are
   strongly correlated. Splitting by trace prevents leakage that would otherwise
   inflate every metric.
2. **No future information in features.** All rolling statistics use only the
   current and preceding samples.
3. **Label definition.** Degradation requires at least two *consecutive*
   sub-threshold seconds. A one-second rule was rejected because it labelled
   stationary users as the most degraded group (19%) — those single-second dips
   are application pauses, not radio events.
4. **Thresholds tuned on validation data only.** The decision threshold is chosen
   on an inner validation split, never on the test fold.
5. **Equal tuning budget.** Each model receives the same number of random
   hyperparameter configurations, so no model is disadvantaged by less tuning.
6. **Out-of-fold explanations.** Every SHAP value comes from a model that never
   saw that sample's trace.

## Limitations

- Measurements are **device-side**, not operator-side: the dataset contains no PRB
  utilisation, active-user counts, or cell configuration, which the ablation
  suggests are the missing drivers.
- Two operators in one country, collected in 2017–2018. Generalisation to other
  networks and to 5G is untested.
- Roughly 30% of samples are non-LTE (3G fallback) and are excluded. Fallback is
  itself a form of degradation and is not modelled here.
- SHAP attributions are associational, not causal.

## License

MIT (see `LICENSE`). The dataset is covered by its authors' own terms; cite the
MMSys 2018 paper if you use it.
