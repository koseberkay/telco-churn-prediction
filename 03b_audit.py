"""
Step 3.5 - Auditor gate.
Independent checks of the pipeline in 01-03 BEFORE any model is trained.
This script trains NO model (except tiny single-feature AUC scores used as a leakage detector).
Run from the project folder:  python3 03b_audit.py
"""
import joblib
import numpy as np
import pandas as pd
from sklearn.metrics import roc_auc_score
from sklearn.model_selection import train_test_split

PASS, WARN, FAIL = "PASS", "WARN", "FAIL"
results = []


def report(check_name, status, detail):
    results.append((check_name, status, detail))
    print(f"[{status}] {check_name}: {detail}")


# ---------------------------------------------------------------- load
raw = pd.read_csv("telco_churn.csv")
clean = pd.read_csv("telco_clean.csv")
X_train = pd.read_csv("processed/X_train.csv")
X_test = pd.read_csv("processed/X_test.csv")
y_train = pd.read_csv("processed/y_train.csv").squeeze("columns")
y_test = pd.read_csv("processed/y_test.csv").squeeze("columns")
preprocessor = joblib.load("processed/preprocessor.joblib")

# ---------------------------------------------------------------- 1. target leakage
print("\n=== 1. TARGET LEAKAGE ===")
leaky_names = [c for c in X_train.columns if "churn" in c.lower()]
report("No column name contains 'churn'", PASS if not leaky_names else FAIL, str(leaky_names or "ok"))
report("customerID not in features", PASS if "customerID" not in X_train.columns else FAIL, "ok")

single_auc = {}
for col in X_train.columns:
    auc = roc_auc_score(y_train, X_train[col])
    single_auc[col] = max(auc, 1 - auc)  # direction does not matter
top = pd.Series(single_auc).sort_values(ascending=False).head(5).round(3)
max_auc = top.iloc[0]
report("Single-feature AUC (leak detector, suspicious if > 0.85)",
       PASS if max_auc < 0.85 else FAIL,
       f"max = {max_auc} ({top.index[0]}); top5: {top.to_dict()}")

# ---------------------------------------------------------------- 2. re-derive the split independently
print("\n=== 2. SPLIT REPRODUCTION & ROW ALIGNMENT ===")
y_all = (clean["Churn"] == "Yes").astype(int)
X_all = clean.drop(columns=["Churn"])
idx_train, idx_test = train_test_split(
    X_all.index, test_size=0.2, stratify=y_all, random_state=42
)
report("Train + test row count equals dataset size",
       PASS if len(X_train) + len(X_test) == len(clean) else FAIL,
       f"{len(X_train)} + {len(X_test)} = {len(X_train) + len(X_test)} (dataset {len(clean)})")
report("Train/test indices disjoint",
       PASS if set(idx_train).isdisjoint(idx_test) else FAIL, "ok")
report("Saved y_train matches independently re-derived labels",
       PASS if np.array_equal(y_all.loc[idx_train].values, y_train.values) else FAIL,
       "row order of y_train.csv equals split order")
report("Saved y_test matches independently re-derived labels",
       PASS if np.array_equal(y_all.loc[idx_test].values, y_test.values) else FAIL, "ok")
report("Label encoding: Yes=1 / No=0",
       PASS if (y_all.sum() == (clean["Churn"] == "Yes").sum()) else FAIL,
       f"positives = {int(y_all.sum())}")
report("Stratification",
       PASS if abs(y_train.mean() - y_test.mean()) < 0.002 else WARN,
       f"train {y_train.mean():.4f} vs test {y_test.mean():.4f}")

# feature alignment: recompute scaled tenure by hand using TRAIN statistics only
tr_mean, tr_std = clean.loc[idx_train, "tenure"].mean(), clean.loc[idx_train, "tenure"].std(ddof=0)
manual_train = (clean.loc[idx_train, "tenure"].values - tr_mean) / tr_std
manual_test = (clean.loc[idx_test, "tenure"].values - tr_mean) / tr_std
report("Scaled tenure (train) equals manual calc with TRAIN stats",
       PASS if np.allclose(manual_train, X_train["tenure"].values, atol=1e-6) else FAIL, "ok")
report("Scaled tenure (test) equals manual calc with TRAIN stats (not test stats)",
       PASS if np.allclose(manual_test, X_test["tenure"].values, atol=1e-6) else FAIL, "ok")

scaler = preprocessor.named_transformers_["scale"]
full_mean = clean["tenure"].mean()
report("Fitted scaler mean is train mean, not full-data mean",
       PASS if np.isclose(scaler.mean_[0], tr_mean) and not np.isclose(scaler.mean_[0], full_mean) else FAIL,
       f"scaler {scaler.mean_[0]:.4f} | train {tr_mean:.4f} | full {full_mean:.4f}")

# ---------------------------------------------------------------- 3. logic consistency
print("\n=== 3. LOGIC CONSISTENCY ===")
all_X = pd.concat([X_train, X_test])
internet_addons = ["OnlineSecurity", "OnlineBackup", "DeviceProtection",
                   "TechSupport", "StreamingTV", "StreamingMovies"]
no_internet = all_X["InternetService_No"] == 1
report("InternetService=No  =>  all 6 internet add-ons are 0",
       PASS if (all_X.loc[no_internet, internet_addons] == 0).all().all() else FAIL,
       f"{int(no_internet.sum())} customers without internet")
no_phone = all_X["PhoneService"] == 0
report("PhoneService=0  =>  MultipleLines=0",
       PASS if (all_X.loc[no_phone, "MultipleLines"] == 0).all() else FAIL,
       f"{int(no_phone.sum())} customers without phone")
report("No missing values in processed data",
       PASS if all_X.isnull().sum().sum() == 0 else FAIL, "0 NaN")
onehot_groups = {"InternetService_": 3, "Contract_": 3, "PaymentMethod_": 4}
ok = all((all_X[[c for c in all_X.columns if c.startswith(p)]].sum(axis=1) == 1).all()
         for p in onehot_groups)
report("Each one-hot group sums to exactly 1 per row", PASS if ok else FAIL, "ok")

# ---------------------------------------------------------------- 4. duplicates across train/test
print("\n=== 4. DUPLICATE ROWS ACROSS TRAIN/TEST ===")
feature_cols = list(X_train.columns)
train_keys = pd.util.hash_pandas_object(X_train.round(6).assign(_y=y_train.values), index=False)
test_keys = pd.util.hash_pandas_object(X_test.round(6).assign(_y=y_test.values), index=False)
n_overlap = int(test_keys.isin(set(train_keys)).sum())
report("Test rows with an identical (features + label) twin in train",
       PASS if n_overlap == 0 else WARN,
       f"{n_overlap} of {len(X_test)} test rows ({n_overlap / len(X_test) * 100:.2f}%)")
feat_only_train = pd.util.hash_pandas_object(X_train.round(6), index=False)
feat_only_test = pd.util.hash_pandas_object(X_test.round(6), index=False)
n_feat_overlap = int(feat_only_test.isin(set(feat_only_train)).sum())
report("Test rows with identical FEATURES in train (any label)",
       PASS if n_feat_overlap == 0 else WARN, f"{n_feat_overlap} rows")
n_dups_clean = int(clean.duplicated().sum())
report("Duplicate rows in telco_clean.csv (known from Step 2)",
       PASS if n_dups_clean == 0 else WARN, f"{n_dups_clean} rows")

# ---------------------------------------------------------------- 5. collinearity
print("\n=== 5. COLLINEARITY ===")
corr_tc = X_train[["tenure", "MonthlyCharges", "TotalCharges"]].corr().round(2)
report("Corr(TotalCharges, tenure)",
       WARN if corr_tc.loc["TotalCharges", "tenure"] > 0.8 else PASS,
       f"{corr_tc.loc['TotalCharges', 'tenure']}  | with MonthlyCharges: {corr_tc.loc['TotalCharges', 'MonthlyCharges']}")
onehot_cols_all = [c for c in X_train.columns if c.startswith(tuple(onehot_groups))]
rank = np.linalg.matrix_rank(X_train.values.astype(float))
report("Perfect collinearity from full one-hot (dummy-variable trap)",
       WARN if rank < X_train.shape[1] else PASS,
       f"matrix rank {rank} vs {X_train.shape[1]} columns")

# ---------------------------------------------------------------- 6. dataset-level caveat
print("\n=== 6. STRUCTURAL CAVEAT (informational) ===")
churned_tenure = clean.loc[clean["Churn"] == "Yes", "tenure"].median()
kept_tenure = clean.loc[clean["Churn"] == "No", "tenure"].median()
report("tenure is measured at snapshot time (churners' tenure is frozen at exit)",
       WARN, f"median tenure churned={churned_tenure}, kept={kept_tenure}")

# ---------------------------------------------------------------- summary
print("\n=== SUMMARY ===")
counts = pd.Series([r[1] for r in results]).value_counts()
print(counts.to_dict())
