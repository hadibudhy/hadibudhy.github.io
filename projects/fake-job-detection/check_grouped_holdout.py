"""Subgroup fraud-rate distribution and company-grouped holdout check for EMSCAD.

Companion script to fake_job_ml_v2.py (kept separate so published #L anchors stay stable).
"""

from __future__ import annotations

import hashlib
from pathlib import Path

import lightgbm as lgb
import numpy as np
import pandas as pd
from sklearn.decomposition import TruncatedSVD
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import f1_score, precision_score, recall_score
from sklearn.model_selection import GroupShuffleSplit
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OrdinalEncoder

ROOT = Path(__file__).resolve().parents[2]
SOURCE = ROOT / "analysis_data" / "raw" / "fake_job_postings.csv"
EXPECTED_SHA256 = "59253295129d8b6a27607f9904f7d4ddf4dbb0ee35e079c7eb51b58b5e62bf60"

TEXT_COLS = ["title", "company_profile", "description", "requirements", "benefits"]
CAT_COLS = ["employment_type", "required_experience", "required_education", "industry", "function"]
TAB_COLS = [
    "telecommuting", "has_company_logo", "has_questions",
    "text_len", "word_count", "has_salary", "has_dept",
    "has_profile", "has_requirements", "missing_count",
    "has_url", "has_phone", "exclamation_ct", "caps_ratio",
] + CAT_COLS


def main() -> None:
    actual = hashlib.sha256(SOURCE.read_bytes()).hexdigest()
    if actual != EXPECTED_SHA256:
        raise ValueError(f"EMSCAD SHA-256 mismatch: {actual}")

    df = pd.read_csv(SOURCE)
    df["text_all"] = df[TEXT_COLS].fillna("").agg(" ".join, axis=1)
    df["text_len"] = df["text_all"].str.len()
    df["word_count"] = df["text_all"].str.split().str.len()
    df["has_salary"] = df["salary_range"].notna().astype(int)
    df["has_dept"] = df["department"].notna().astype(int)
    df["has_profile"] = df["company_profile"].notna().astype(int)
    df["has_requirements"] = df["requirements"].notna().astype(int)
    df["missing_count"] = df[TEXT_COLS].isna().sum(axis=1)
    df["has_url"] = df["text_all"].str.contains(r"http|www\.|\.com", case=False, regex=True).astype(int)
    df["has_phone"] = df["text_all"].str.contains(r"\d{3}[-.\s]\d{3}", regex=True).astype(int)
    df["exclamation_ct"] = df["text_all"].str.count(r"!")
    df["caps_ratio"] = df["text_all"].apply(lambda x: sum(1 for c in x if c.isupper()) / max(len(x), 1))
    for col in CAT_COLS:
        df[col] = df[col].fillna("missing").astype(str)

    print("=== SUBGROUP FRAUD RATES ===")
    for col in ("has_profile", "has_company_logo", "telecommuting"):
        stats = df.groupby(col)["fraudulent"].agg(["size", "sum", "mean"]).round(4)
        print(col, stats.to_dict("index"))

    cp = df["company_profile"].fillna("").str.strip().str.lower().str[:120]
    fallback = (df["title"].fillna("") + "|" + df["location"].fillna("")).str.strip().str.lower()
    groups = np.where(cp != "", "cp:" + cp, "fb:" + fallback)
    print(f"Unique groups: {pd.Series(groups).nunique()} of {len(df)}")

    gss = GroupShuffleSplit(n_splits=1, test_size=0.20, random_state=42)
    tr_i, te_i = next(gss.split(df, df["fraudulent"], groups))
    y_tr = df.iloc[tr_i]["fraudulent"].to_numpy()
    y_te = df.iloc[te_i]["fraudulent"].to_numpy()
    print(f"Grouped split: train={len(tr_i)} (fraud={y_tr.sum()}), test={len(te_i)} (fraud={y_te.sum()})")

    lr = Pipeline([
        ("tfidf", TfidfVectorizer(max_features=15000, ngram_range=(1, 2), sublinear_tf=True, min_df=2)),
        ("clf", LogisticRegression(class_weight="balanced", max_iter=1000, C=1.0, random_state=42)),
    ])
    lr.fit(df.iloc[tr_i]["text_all"], y_tr)
    p_lr = lr.predict_proba(df.iloc[te_i]["text_all"])[:, 1]
    pred_lr = (p_lr >= 0.50).astype(int)
    print(
        f"Grouped Text-only LR @0.50: reviews={pred_lr.sum()}, tp={(pred_lr & y_te).sum()}, "
        f"fp={(pred_lr & (1 - y_te)).sum()}, P={precision_score(y_te, pred_lr):.4f}, "
        f"R={recall_score(y_te, pred_lr):.4f}, F1={f1_score(y_te, pred_lr):.4f}"
    )

    enc = OrdinalEncoder(handle_unknown="use_encoded_value", unknown_value=-1)
    x_tab_tr = df.iloc[tr_i][TAB_COLS].copy()
    x_tab_te = df.iloc[te_i][TAB_COLS].copy()
    x_tab_tr[CAT_COLS] = enc.fit_transform(x_tab_tr[CAT_COLS]).astype(float)
    x_tab_te[CAT_COLS] = enc.transform(x_tab_te[CAT_COLS]).astype(float)

    vec = TfidfVectorizer(max_features=15000, ngram_range=(1, 2), sublinear_tf=True, min_df=2)
    svd = TruncatedSVD(n_components=100, random_state=42)
    s_tr = svd.fit_transform(vec.fit_transform(df.iloc[tr_i]["text_all"]))
    s_te = svd.transform(vec.transform(df.iloc[te_i]["text_all"]))

    x_tr_c = pd.DataFrame(np.hstack([x_tab_tr.to_numpy(), s_tr]))
    x_te_c = pd.DataFrame(np.hstack([x_tab_te.to_numpy(), s_te]))
    spw = float((y_tr == 0).sum() / (y_tr == 1).sum())
    clf = lgb.LGBMClassifier(
        n_estimators=400, learning_rate=0.05, num_leaves=31,
        scale_pos_weight=spw, random_state=42, verbosity=-1,
    )
    clf.fit(x_tr_c, y_tr)
    p_comb = clf.predict_proba(x_te_c)[:, 1]
    pred_c = (p_comb >= 0.30).astype(int)
    print(
        f"Grouped Combined LGBM @0.30: reviews={pred_c.sum()}, tp={(pred_c & y_te).sum()}, "
        f"fp={(pred_c & (1 - y_te)).sum()}, P={precision_score(y_te, pred_c):.4f}, "
        f"R={recall_score(y_te, pred_c):.4f}, F1={f1_score(y_te, pred_c):.4f}"
    )


if __name__ == "__main__":
    main()
