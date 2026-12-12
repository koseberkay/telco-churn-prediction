# Telco Customer Churn Prediction

An end-to-end, leakage-safe machine learning pipeline that predicts which telecom customers are about to cancel their subscription, and turns the model into concrete retention recommendations.

**Headline result (held-out test set, 1,409 customers):** ROC-AUC **0.841** · Recall **0.783** · Precision 0.504 · F1 0.614 — consistent with cross-validation, with no sign of overfitting or leakage.

---

## 1. Business problem

A telecom company wants to identify customers likely to churn *before* they leave, so the marketing team can target them with retention offers.

This is a binary classification problem (`Churn = Yes / No`), but the two kinds of mistakes are not equally expensive:

| Error | Meaning | Cost |
|---|---|---|
| False negative | A churner is missed and leaves | High — the customer is lost |
| False positive | A loyal customer gets an unnecessary offer | Low — one campaign wasted |

For that reason the project prioritises **Recall on the churn class** (without ignoring Precision) and evaluates the final threshold with an explicit cost model: *losing a customer = 5 units, one retention campaign = 1 unit*.

## 2. Dataset

- `telco_churn.csv` — 7,043 customers × 21 columns; it appears to be the widely used IBM Telco Customer Churn sample dataset.
- Target: `Churn` — 73.5% stay, **26.5% churn** (imbalanced; accuracy alone is misleading, a "nobody churns" model scores 73.5%).
- Features: demographics, phone/internet services, contract and billing information, `tenure`, `MonthlyCharges`, `TotalCharges`.

## 3. Pipeline at a glance

| Step | Notebook / script | What happens |
|---|---|---|
| 1. EDA | [`01_eda.ipynb`](01_eda.ipynb) | Target balance, numeric distributions, churn rate per category, correlations |
| 2. Cleaning | [`02_cleaning.ipynb`](02_cleaning.ipynb) | Fix hidden missing values, drop ID, sanity checks → `telco_clean.csv` |
| 3. Preprocessing | [`03_preprocessing.ipynb`](03_preprocessing.ipynb) | Encoding, scaling, stratified train/test split → `processed/` |
| 3.5 Audit | [`03b_audit.py`](03b_audit.py) | 22 automated leakage / logic checks before any model is trained |
| 4. Modeling | [`04_modeling.ipynb`](04_modeling.ipynb) | Baseline vs Logistic Regression vs Gradient Boosting, nested CV |
| 4b. Threshold | [`04b_cost_threshold.ipynb`](04b_cost_threshold.ipynb) | Cost-based decision threshold analysis |
| 5. Evaluation | [`05_evaluation.ipynb`](05_evaluation.ipynb) | One-time test-set evaluation, feature importance, business interpretation |
| 6. Report | [`06_build_report.py`](06_build_report.py) | Generates the written project report (`proje_raporu.docx`) |

## 4. Data cleaning decisions

Every step was chosen from two data-specific alternatives, not from a generic template.

| Issue found | Decision | Why |
|---|---|---|
| `TotalCharges` was read as text; **11 hidden blanks** that `isnull()` cannot see | Convert to numeric and fill with **0** (alternative: drop the 11 rows) | All 11 rows have `tenure = 0` — brand-new customers with no bill yet, so 0 is the true value. An `assert` guards this assumption in code. A constant fill also cannot leak information. |
| `customerID` unique per row | Dropped | No predictive value; invites memorisation |
| Outliers in numeric columns | Left untouched | All values inside realistic ranges (0–72 months, 18–119 monthly charge) |
| 22 fully duplicated rows after dropping the ID | Kept (documented) | Different customers can share a profile; their effect on the test score is ≤ ~0.5 pp (quantified in the audit) |
| `"No internet service"` / `"No phone service"` repeated across 7 columns | Collapsed to `"No"`; the information remains in `InternetService` / `PhoneService` | Removes redundant columns; 26 final features instead of ~30 |
| `TotalCharges ≈ tenure × MonthlyCharges` (corr. with tenure 0.83) | Kept, handled with L2 regularisation; an ablation shows removing it changes ROC-AUC by ≤ 0.0015 | Avoids discarding signal; collinearity addressed in the model |

## 5. Data-leakage prevention

Leakage was treated as a first-class concern throughout:

1. **Stateless rules before the split, learned statistics after it.** Deterministic recoding (e.g. `Yes → 1`) happens before `train_test_split`; anything that *learns* from data (one-hot categories, `StandardScaler` mean/std) is fitted **on the training set only**.
2. **Stratified 80/20 split** (`stratify=y`, `random_state=42`) → 5,634 train / 1,409 test rows, both with a 26.54% churn rate.
3. **`Pipeline` + nested cross-validation.** Preprocessing lives inside a scikit-learn `Pipeline`, so it is re-fitted in every CV fold. An outer 5-fold loop measures performance while an inner 3-fold loop tunes hyper-parameters, so tuning never sees the validation fold.
4. **Locked test set.** Model, hyper-parameters and threshold were written to `results/model_decision.json` *before* the test set was touched. The test set was opened exactly once in `05_evaluation.ipynb`.
5. **An independent audit before modeling** ([`03b_audit.py`](03b_audit.py), report in [`denetim_raporu.md`](denetim_raporu.md)): **22 checks → 16 PASS, 6 WARN, 0 FAIL**. Among them:
   - no feature leaks the target (strongest single-feature AUC is only 0.735 for `tenure`);
   - the split was independently re-derived and matched the saved files;
   - scaled `tenure` values were recomputed by hand with *train* statistics and matched for both train and test;
   - the fitted scaler's mean equals the training mean, not the full-data mean;
   - business-logic consistency (e.g. no internet ⇒ no internet add-ons).

   The audit also caught a subtle issue (cross-validating on already-scaled data leaks fold statistics), which led to saving raw features and running CV through a `Pipeline`.

## 6. Modeling

| Model (nested 5-fold CV on the training set, threshold 0.50) | Recall | Precision | F1 | ROC-AUC | PR-AUC |
|---|---|---|---|---|---|
| Baseline ("everyone stays") | 0.000 | 0.000 | 0.000 | 0.500 | 0.265 |
| **Logistic Regression** (L2, `C=30`, balanced) | 0.800 ± 0.044 | 0.516 ± 0.022 | 0.627 ± 0.028 | 0.846 ± 0.014 | 0.659 ± 0.021 |
| HistGradientBoosting (balanced) | 0.821 ± 0.029 | 0.516 ± 0.019 | 0.634 ± 0.021 | 0.850 ± 0.013 | 0.667 ± 0.022 |

- The two models are statistically tied (ROC-AUC difference 0.004 vs. fold-to-fold std 0.013). The best boosting model used `max_depth = 1`, i.e. no feature interactions — the signal is essentially additive.
- **Logistic Regression was chosen** because, at equal performance, it is simpler and explainable to business stakeholders.
- Class imbalance is handled with `class_weight="balanced"`.
- The hyper-parameter grid was widened after a grid-edge check showed the best values sat on the boundary; scores then plateaued.

### Decision threshold

The cost model (loss = 5, campaign = 1) gave a nominal optimum of 0.37 if every campaign succeeds. However, the gain difference to 0.50 was only 0.014 units per customer (bootstrap 90% CI [−0.001, +0.029], i.e. indistinguishable from zero), and **0.50 is more robust** when campaign success is lower (optimum moves to 0.54 at 70% and 0.68 at 50% success). The threshold was therefore set to **0.50**.

![Cost-based threshold analysis](figures/09_cost_based_threshold.png)

## 7. Results on the held-out test set

Evaluated once, with the locked configuration (Logistic Regression, threshold 0.50):

| Metric | Baseline | CV (train) | **Test** | Test 95% CI (bootstrap) |
|---|---|---|---|---|
| ROC-AUC | 0.500 | 0.846 | **0.841** | [0.818, 0.861] |
| Recall (churn) | 0.000 | 0.800 | **0.783** | [0.741, 0.822] |
| Precision (churn) | 0.000 | 0.516 | **0.504** | [0.465, 0.544] |
| F1 | 0.000 | 0.627 | **0.614** | [0.576, 0.649] |
| PR-AUC | 0.265 | 0.659 | **0.627** | [0.575, 0.680] |
| Accuracy | 0.735 | 0.748 | 0.738 | [0.715, 0.762] |

No metric deviates from its cross-validation estimate by more than two standard deviations → no evidence of overfitting or leakage.

![Test-set confusion matrix](figures/09_test_confusion_matrix.png)

**What this means:** the model flags 41% of customers and catches **293 of the 374 customers who actually churned (78%)**, at the cost of 288 false alarms. Among flagged customers about half really churn, versus 26.5% for random targeting (~1.9× lift).

![Test ROC and Precision-Recall curves](figures/10_test_roc_pr_curves.png)

### Financial impact (net gain per customer vs. doing nothing)

| Campaign success rate | Model | Contact everyone | Contact nobody |
|---|---|---|---|
| 100% | **0.627** | 0.327 | 0 |
| 70% | **0.315** | −0.071 | 0 |
| 50% | **0.108** | −0.336 | 0 |

The model beats both naive strategies in every scenario, and stays profitable even if retention campaigns are only half as effective as hoped.

## 8. Key findings and business recommendations

![Churn rate by category](figures/04_churn_rate_by_category.png)

![Permutation importance](figures/11_permutation_importance.png)

| Finding | Evidence | Recommendation |
|---|---|---|
| **Month-to-month contracts** are the strongest single churn signal | 42.7% churn vs 2.8% on two-year contracts; the model puts the odds ~4.2× higher than two-year and ~2.1× higher than one-year contracts | Incentivise migration to 1–2 year contracts |
| **Fiber optic internet** is the biggest service-level risk factor | 41.9% churn; ~13× higher odds than DSL in the model | Prioritise month-to-month fiber customers for retention offers; investigate price/quality issues |
| **Electronic check payers** churn most | 45.3% churn vs 15–19% for other methods; ~1.5× higher odds than automatic payment | Nudge customers toward automatic bank/card payment |
| **New customers** are the most fragile | Median tenure of churners is 10 months (38 for stayers); 52.9% churn in the first 6 months vs 9.5% after 48 months | Proactive onboarding and outreach in the first six months |
| Gender, phone service, number of lines | Churn-rate differences under 4 points | Not useful for targeting |

Most important features by permutation importance: `InternetService` > `tenure` > `MonthlyCharges` > `Contract` > streaming services.

## 9. Limitations

- The test set is small (1,409 customers), so confidence intervals are wide (e.g. Recall ±4 pp).
- The campaign success rate is unknown; the financial results rely on assumptions (hence the 100% / 70% / 50% scenarios).
- The data is a single snapshot: churners' `tenure` is frozen at exit while active customers' keeps growing, so real-world performance may differ somewhat.
- The 22 duplicate rows were kept (effect quantified as ≤ ~0.5 pp).
- Coefficients of correlated features must be read jointly — e.g. `MonthlyCharges` has a negative coefficient because it overlaps with internet type and streaming services. One-hot groups are compared *within* the group (no reference level is dropped).
- The model reveals association, not causation.

## 10. Reproducing the results

Requires Python 3 and the versions listed in [`requirements.txt`](requirements.txt).

```bash
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt

# Run the pipeline in order, from the project root
for nb in 01_eda 02_cleaning 03_preprocessing 04_modeling 04b_cost_threshold 05_evaluation; do
  jupyter nbconvert --to notebook --execute --inplace $nb.ipynb
done

python 03b_audit.py        # leakage / logic audit (run after 03_preprocessing)
python 06_build_report.py  # regenerate proje_raporu.docx
```

Note: `04b_cost_threshold.ipynb` needs `results/oof_predictions.csv`, which `04_modeling.ipynb` writes, and `05_evaluation.ipynb` reads `results/model_decision.json` — so keep the order above. All random seeds are fixed (`random_state=42`).

## 11. Repository structure

```
.
├── 01_eda.ipynb … 05_evaluation.ipynb   # pipeline notebooks (code + explanations)
├── 03b_audit.py                          # automated leakage / logic audit
├── 06_build_report.py                    # builds the Word report
├── telco_churn.csv                       # raw data
├── telco_clean.csv                       # cleaned data (output of step 2)
├── processed/                            # train/test splits (raw + processed) and fitted preprocessor
├── results/                              # CV scores, OOF predictions, test metrics, model decision
├── figures/                              # all charts used in this README and the report
├── denetim_raporu.md                     # audit report (Turkish)
├── proje_durumu.md                       # project log with every decision and its rationale (Turkish)
└── proje_raporu.docx                     # full written project report (Turkish)
```

> **Language note:** code, identifiers and chart titles are in English. The explanations inside the notebooks, the audit report, the project log and the Word report are written in Turkish.

