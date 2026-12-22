"""Step 1 (private data, LIAB 2015 to 2019): the wage regression (9) and the recovery of the task coefficients
beta-tilde from system (10) (Section 4.1, Appendix E.1).

Inputs (layout in README.md):
  liab.csv     pid, year, month, occ3, logwage, female, educ (1 low, 2 mid, 3 high), age, exper, ind2, logfirmsize,
               firmage, state
  history.csv  pid, year, occ3, cum_years
  alpha.csv    occ3, alpha_1 .. alpha_9 (task weights, rows sum to one)
Run: python3 code/03_wage_regression.py --data DIR [--method byocc|interacted] [--out DIR]
  byocc (default): equation (9) with occupation-specific beta^o_j and FE_o and controls common to all occupations; then
     for each j the least-squares fit of beta^o_j = sum_k alpha_ok beta-tilde^k_j over occupations.
  interacted: one pooled regression on alpha_ok * X-tilde_j with occupation fixed effects (Appendix E.1, first approach).
  In both, the constant beta-tilde^k_1 is chosen to best fit FE_o on alpha_o; the remainder is log p_o (Appendix E.1).
Outputs: beta_tilde.csv (rows: const and X-tilde names; columns task_1..task_9), logp.csv (occ3, logp), and with byocc
occ_coefs.csv (occ3, const = FE_o, the raw beta^o_j)."""
import os, sys, argparse
import numpy as np, pandas as pd
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
from common import K, ALPHA, XT, add_derived, task_experience

CONTROLS_CAT = ["ind2", "state", "year", "month"]          # footnote 12: not used in the prediction
CONTROLS_NUM = ["logfirmsize", "firmage", "firmage_sq"]


def load(data):
    liab = pd.read_csv(os.path.join(data, "liab.csv"), comment="#")
    hist = pd.read_csv(os.path.join(data, "history.csv"), comment="#")
    alpha = pd.read_csv(os.path.join(data, "alpha.csv"), comment="#")
    liab = add_derived(liab)
    liab["firmage_sq"] = liab["firmage"] ** 2
    liab = liab.merge(task_experience(hist, alpha), on=["pid", "year"], how="left")
    liab[[c for c in XT if c.startswith("texp_")]] = liab[[c for c in XT if c.startswith("texp_")]].fillna(0.0)
    return liab, alpha


def controls(df):
    d = [pd.get_dummies(df[c].astype(str), prefix=c, drop_first=True, dtype=float) for c in CONTROLS_CAT]
    return pd.concat([df[CONTROLS_NUM].reset_index(drop=True)] + [x.reset_index(drop=True) for x in d], axis=1)


def lstsq(X, y):
    b, *_ = np.linalg.lstsq(X, y, rcond=None)
    return b


def by_occupation(liab, alpha):
    """Equation (9): beta^o_j and FE_o differ by occupation, while the year effects and the controls of footnote 12 have
    one coefficient for all occupations. The controls' coefficients d come first, from the within-occupation residuals
    (Frisch-Waugh); then each occupation's regression runs on log wage - C d. With separate controls per occupation, FE_o
    would depend on which industry or state happens to be the base category there."""
    C = controls(liab).to_numpy(float)
    C = C / np.where(C.std(axis=0) > 0, C.std(axis=0), 1.0)
    y = liab["logwage"].to_numpy(float)
    X = np.column_stack([np.ones(len(liab)), liab[XT].to_numpy(float)])
    groups = {o: np.asarray(ix) for o, ix in liab.groupby("occ3").indices.items()}
    CC, Cy = np.zeros((C.shape[1], C.shape[1])), np.zeros(C.shape[1])
    for ix in groups.values():
        rC, ry = C[ix] - X[ix] @ lstsq(X[ix], C[ix]), y[ix] - X[ix] @ lstsq(X[ix], y[ix])
        CC += rC.T @ rC; Cy += rC.T @ ry
    yc = y - C @ lstsq(CC, Cy)
    rows = [[o] + list(lstsq(X[ix], yc[ix])) for o, ix in groups.items()]
    bo = pd.DataFrame(rows, columns=["occ3", "const"] + XT).merge(alpha, on="occ3")
    A = bo[ALPHA].to_numpy(float)
    bt = {}
    for j in XT:   # system (10), unweighted least squares across occupations (choice: weights not printed)
        bt[j] = lstsq(A, bo[j].to_numpy(float))
    return bo[["occ3", "const"]].rename(columns={"const": "fe"}), bt, bo[["occ3", "const"] + XT]


def interacted(liab, alpha):
    df = liab.merge(alpha, on="occ3").reset_index(drop=True)
    cols, names = [], []
    for j in XT:
        for k in range(1, K + 1):
            cols.append(df[j].to_numpy(float) * df[f"alpha_{k}"].to_numpy(float)); names.append((j, k))
    occ = pd.get_dummies(df["occ3"].astype(str), prefix="occ", dtype=float)
    C = controls(df)
    X = np.column_stack(cols + [occ.to_numpy(float), C.to_numpy(float)])
    b = lstsq(X, df["logwage"].to_numpy(float))
    bt = {j: np.zeros(K) for j in XT}
    for i, (j, k) in enumerate(names):
        bt[j][k - 1] = b[i]
    fe = b[len(names):len(names) + occ.shape[1]]
    fe = pd.DataFrame({"occ3": [type(df["occ3"].iloc[0])(c[4:]) for c in occ.columns], "fe": fe})
    return fe, bt, None


def constant_and_prices(fe, alpha):
    m = fe.merge(alpha, on="occ3")
    A = m[ALPHA].to_numpy(float)
    b1 = lstsq(A, m["fe"].to_numpy(float))      # beta-tilde^k_1 best fits FE_o (Appendix E.1)
    logp = m["fe"].to_numpy(float) - A @ b1      # the remainder is log p_o
    return b1, pd.DataFrame({"occ3": m["occ3"], "logp": logp})


def run(data, method="byocc"):
    liab, alpha = load(data)
    fe, bt, bo = (by_occupation if method == "byocc" else interacted)(liab, alpha)
    b1, logp = constant_and_prices(fe, alpha)
    B = pd.DataFrame([b1] + [bt[j] for j in XT], index=["const"] + XT, columns=[f"task_{k}" for k in range(1, K + 1)])
    return B, logp, bo


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", required=True); ap.add_argument("--method", default="byocc", choices=["byocc", "interacted"])
    ap.add_argument("--out", default=None)
    a = ap.parse_args()
    out = a.out or a.data
    os.makedirs(out, exist_ok=True)
    B, logp, bo = run(a.data, a.method)
    B.to_csv(os.path.join(out, "beta_tilde.csv")); logp.to_csv(os.path.join(out, "logp.csv"), index=False)
    if bo is not None:   # raw occupation coefficients beta^o_j and FE_o, for the --wage raw switch of 04_model.py
        bo.to_csv(os.path.join(out, "occ_coefs.csv"), index=False)
    print("wrote beta_tilde.csv and logp.csv to", out)
