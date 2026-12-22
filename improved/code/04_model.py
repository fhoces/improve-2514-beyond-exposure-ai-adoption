"""Step 2 (private data, DiWaBe 2.0 linked to the IEB): worker productivity per wage, the adoption probability (5),
occupation shares (6), the minimum-distance fit of the four nested specifications and their fit statistics (Table 4).

Inputs (layout in README.md):
  diwabe.csv          pid, occ3, adopt (0/1), weight, female, educ (1, 2, 3), age, exper
  history_diwabe.csv  pid, occ3, cum_years (years worked in each occupation up to the survey)
  alpha.csv           occ3, alpha_1 .. alpha_9
  beta_tilde.csv, logp.csv (and occ_coefs.csv for --wage raw): from 03_wage_regression.py
  task_zai.csv        k, zai (AI productivity per task; out/task_zai_chosen.csv from 01_exposure.py, or Table 5 values)
Run: python3 code/04_model.py --data DIR --zai FILE [--out DIR] [--starts 3] [--wage fitted|raw] [--tss-mean omega|w]
     [--trunc lower|none] [--min-workers 1] [--specs Exposure,UserCost,CompAdv,Full]
Outputs: table4.csv (spec, R2, Corr, MAIC, MBIC, Q, N_params, O), params.csv, shares.csv."""
import os, sys, argparse, json
import numpy as np, pandas as pd
from scipy.optimize import minimize
from scipy.stats import norm
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
from common import K, ALPHA, XT, SHIFTERS, add_derived, task_experience

MU_REF = 5.0     # mean of the overhead cost for the reference worker (PDF p. 27)
SIGMA = 1.0      # normalization (PDF p. 28)
SPECS = ["Exposure", "UserCost", "CompAdv", "Full"]
NPAR = {"Exposure": 1, "UserCost": K, "CompAdv": K + 1, "Full": K + 1 + len(SHIFTERS)}


def build_inputs(data, zai_file, wage="fitted", min_workers=1):
    w = add_derived(pd.read_csv(os.path.join(data, "diwabe.csv"), comment="#"))
    alpha = pd.read_csv(os.path.join(data, "alpha.csv"), comment="#")
    h = pd.read_csv(os.path.join(data, "history_diwabe.csv"), comment="#")
    h["year"] = 0
    te = task_experience(h, alpha).drop(columns="year")
    w = w.merge(te, on="pid", how="left").merge(alpha, on="occ3", how="inner")
    w[[c for c in XT if c.startswith("texp_")]] = w[[c for c in XT if c.startswith("texp_")]].fillna(0.0)
    cnt = w.groupby("occ3")["pid"].transform("count")
    w = w[cnt >= min_workers].reset_index(drop=True)
    B = pd.read_csv(os.path.join(data, "beta_tilde.csv"), index_col=0)
    logp = pd.read_csv(os.path.join(data, "logp.csv"))
    Xt = np.column_stack([np.ones(len(w)), w[XT].to_numpy(float)])
    logZ = Xt @ B.loc[["const"] + XT].to_numpy(float)                 # log Z^worker_ik, workers x tasks
    A = w[ALPHA].to_numpy(float)
    if wage == "fitted":                                               # log w_io = sum_k alpha_ok log Z_ik + log p_o
        lw = (A * logZ).sum(axis=1) + w.merge(logp, on="occ3", how="left")["logp"].to_numpy(float)
    else:                                                              # raw occupation regression: FE_o + X'beta^o
        oc = w[["occ3"]].merge(pd.read_csv(os.path.join(data, "occ_coefs.csv")), on="occ3", how="left")
        lw = oc["const"].to_numpy(float) + (w[XT].to_numpy(float) * oc[XT].to_numpy(float)).sum(axis=1)
    if not np.isfinite(lw).all():
        missing = sorted(set(w.loc[~np.isfinite(lw), "occ3"]))
        raise SystemExit(f"no wage-step result (logp.csv or occ_coefs.csv) for occupations {missing}")
    x = logZ - lw[:, None]                                             # log(Z^worker_ik / w_io)
    z = pd.read_csv(zai_file).set_index("k")["zai"].reindex(range(1, K + 1)).to_numpy(float)
    S = w[SHIFTERS].to_numpy(float)
    young = w["age"].min()
    Sref = np.array([0.0, young / 10.0, young ** 2 / 100.0, 0.0, 0.0])  # male, low education, youngest age in the sample
    occ_codes, occ_idx = np.unique(w["occ3"].to_numpy(), return_inverse=True)
    return dict(w=w, A=A, x=x, logzai=np.log(z), S=S - Sref, occ=occ_codes, idx=occ_idx,
                wt=w["weight"].to_numpy(float), adopt=w["adopt"].to_numpy(float))


def unpack(spec, p):
    if spec == "Exposure":
        return np.repeat(p[0], K), 0.0, np.zeros(len(SHIFTERS))
    logr = p[:K]
    psi = p[K] if spec in ("CompAdv", "Full") else 0.0
    gam = p[K + 1:] if spec == "Full" else np.zeros(len(SHIFTERS))
    return logr, psi, gam


def probs(D, spec, p, trunc="lower"):
    logr, psi, gam = unpack(spec, p)
    theta = D["logzai"] - logr
    x = D["x"] if spec in ("CompAdv", "Full") else 0.0                 # Exposure and User Cost: Z^worker = 1, one wage
    G = (D["A"] * np.maximum(theta[None, :] - psi * x, 0.0)).sum(axis=1)
    mu = MU_REF + D["S"] @ gam
    if trunc == "lower":                                               # epsilon >= 0 (PDF p. 20)
        lo = norm.cdf(-mu / SIGMA)
        pr = np.clip(norm.cdf((G - mu) / SIGMA) - lo, 0.0, None) / np.clip(1 - lo, 1e-300, None)
    else:
        pr = norm.cdf((G - mu) / SIGMA)
    return np.clip(pr, 0.0, 1.0)


def shares(D, v):
    num = np.bincount(D["idx"], weights=D["wt"] * v); den = np.bincount(D["idx"], weights=D["wt"])
    return num / den, den


def objective_parts(D):
    sdata, W = shares(D, D["adopt"])
    sb = np.clip(sdata, 0.1, 0.9)                                     # footnote 19
    oinv = W / (sb * (1 - sb))                                         # diagonal of Omega^-1
    return sdata, W, oinv


def Q(D, spec, p, trunc, parts):
    sdata, W, oinv = parts
    s, _ = shares(D, probs(D, spec, p, trunc))
    return float(np.sum(oinv * (sdata - s) ** 2))


def fit(D, spec, start, trunc, parts, starts=3, seed=0):
    rng = np.random.default_rng(seed)
    best = None
    for s in range(starts):
        x0 = np.array(start, float) + (0 if s == 0 else rng.normal(0, 0.3, len(start)))
        r = minimize(lambda p: Q(D, spec, p, trunc, parts), x0, method="Powell",
                     options={"maxiter": 20000, "xtol": 1e-6, "ftol": 1e-10})
        r2 = minimize(lambda p: Q(D, spec, p, trunc, parts), r.x, method="Nelder-Mead",
                      options={"maxiter": 20000, "xatol": 1e-7, "fatol": 1e-10, "adaptive": True})
        cand = r2 if r2.fun <= r.fun else r
        if best is None or cand.fun < best.fun:
            best = cand
    return best


def stats(D, spec, p, trunc, parts, tss_mean="omega"):
    sdata, W, oinv = parts
    s, _ = shares(D, probs(D, spec, p, trunc))
    q = float(np.sum(oinv * (sdata - s) ** 2))
    m = np.average(sdata, weights=oinv if tss_mean == "omega" else W)
    r2 = 1 - q / float(np.sum(oinv * (sdata - m) ** 2))
    corr = float(np.corrcoef(sdata, s)[0, 1])
    O = len(sdata); n = NPAR[spec]
    return dict(spec=spec, R2=r2, Corr=corr, MAIC=q + 2 * n, MBIC=q + n * np.log(O), Q=q, N_params=n, O=O), s


def run(D, specs=SPECS, trunc="lower", starts=3, tss_mean="omega"):
    parts = objective_parts(D)
    rows, params, preds = [], {}, {"occ3": D["occ"], "s_data": parts[0], "W": parts[1]}
    logr0 = float(np.mean(D["logzai"]) - MU_REF)
    prev = None
    for spec in specs:
        if spec == "Exposure":
            start = [logr0]
        elif spec == "UserCost":
            start = list(params["Exposure"]) * K if "Exposure" in params else [logr0] * K
        elif spec == "CompAdv":
            start = list(params.get("UserCost", [logr0] * K)) + [0.5]
        else:
            start = list(params.get("CompAdv", [logr0] * K + [0.5])) + [0.0] * len(SHIFTERS)
        r = fit(D, spec, start, trunc, parts, starts)
        params[spec] = r.x
        st, s = stats(D, spec, r.x, trunc, parts, tss_mean)
        rows.append(st); preds[f"s_{spec}"] = s
    return pd.DataFrame(rows), params, pd.DataFrame(preds)


def params_table(params):
    out = []
    for spec, p in params.items():
        logr, psi, gam = unpack(spec, np.asarray(p))
        for k in range(K):
            out.append((spec, f"log_r_{k+1}", logr[k]))
        if spec in ("CompAdv", "Full"):
            out.append((spec, "psi", psi))
        if spec == "Full":
            for j, g in zip(SHIFTERS, gam):
                out.append((spec, f"gamma_{j}", g))
    return pd.DataFrame(out, columns=["spec", "param", "value"])


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", required=True); ap.add_argument("--zai", required=True); ap.add_argument("--out")
    ap.add_argument("--starts", type=int, default=3); ap.add_argument("--wage", default="fitted", choices=["fitted", "raw"])
    ap.add_argument("--tss-mean", default="omega", choices=["omega", "w"])
    ap.add_argument("--trunc", default="lower", choices=["lower", "none"])
    ap.add_argument("--min-workers", type=int, default=1); ap.add_argument("--specs", default=",".join(SPECS))
    a = ap.parse_args()
    out = a.out or a.data
    os.makedirs(out, exist_ok=True)
    D = build_inputs(a.data, a.zai, a.wage, a.min_workers)
    t4, params, preds = run(D, a.specs.split(","), a.trunc, a.starts, a.tss_mean)
    t4.to_csv(os.path.join(out, "table4.csv"), index=False)
    params_table(params).to_csv(os.path.join(out, "params.csv"), index=False)
    preds.to_csv(os.path.join(out, "shares.csv"), index=False)
    print("wrote table4.csv, params.csv, shares.csv to", out)
