"""Shared definitions: the worker characteristics X-tilde of the wage regression (PDF p. 26) and the
overhead-cost shifters X of the adoption model (PDF p. 27, Table 5 Panel B)."""
import numpy as np, pandas as pd

K = 9
ALPHA = [f"alpha_{k}" for k in range(1, K + 1)]
TEXP = [f"texp_{k}" for k in range(1, K + 1)]
# X-tilde without the constant: gender, education (three groups, low is the base), age and age squared, experience and
# experience squared, and task-specific experience (one per task). Ages and experience are scaled to keep the fit stable.
XT = ["female", "educ_mid", "educ_high", "age10", "age10_sq", "exper10", "exper10_sq"] + TEXP
SHIFTERS = ["female", "age10", "age100_sq", "educ_mid", "educ_high"]   # gamma_1 .. gamma_5 of Table 5


def add_derived(df):
    df = df.copy()
    df["educ_mid"] = (df["educ"] == 2).astype(float)
    df["educ_high"] = (df["educ"] == 3).astype(float)
    df["age10"] = df["age"] / 10.0
    df["age10_sq"] = df["age10"] ** 2
    df["age100_sq"] = df["age"] ** 2 / 100.0
    df["exper10"] = df["exper"] / 10.0
    df["exper10_sq"] = df["exper10"] ** 2
    return df


def task_experience(history, alpha):
    """history: pid, year, occ3, cum_years (years worked in occ3 up to that year). Returns pid, year, texp_1..texp_9 with
    texp_k = sum over occupations o of cum_years(o) * alpha_ok (PDF p. 26)."""
    h = history.merge(alpha, on="occ3", how="left")
    for k in range(1, K + 1):
        h[f"texp_{k}"] = h["cum_years"] * h[f"alpha_{k}"].fillna(0.0) / 10.0
    return h.groupby(["pid", "year"], as_index=False)[TEXP].sum()
