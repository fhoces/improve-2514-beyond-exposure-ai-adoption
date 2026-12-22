"""Writes MADE-UP files in the layout of README.md, drawn from the model with planted parameters. MADE UP, FOR EXECUTION
ONLY: nothing here is data, and no number from these files may appear in any log, table or message.
Run: python3 test/make_data.py OUTDIR N_DIWABE SEED [--exact] [--no-wage-noise] [--uneven-industries]
  --exact: the adoption column holds each worker's planted probability instead of a 0/1 draw (a test of the optimizer).
  --no-wage-noise: wages carry no error term (a test of the wage step's algebra).
  --uneven-industries: each occupation appears in three of the five industries only, and the industries' wage effects are
    larger (a test that the occupation intercepts do not depend on which industries an occupation has)."""
import os, sys, json
import numpy as np, pandas as pd
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(os.path.dirname(HERE), "code"))
from common import K, ALPHA, XT, SHIFTERS, add_derived, task_experience

HDR = "# MADE UP, FOR EXECUTION ONLY\n"
out, n_dw, seed = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]); exact = "--exact" in sys.argv
noise = 0.0 if "--no-wage-noise" in sys.argv else 0.1
os.makedirs(out, exist_ok=True)
rng = np.random.default_rng(seed)
O = 129
occs = np.arange(101, 101 + O)
alpha = rng.dirichlet(np.full(K, 0.6), size=O)
alpha_df = pd.DataFrame(alpha, columns=ALPHA); alpha_df.insert(0, "occ3", occs)

# planted wage side: beta-tilde (const + X-tilde) by task, occupation prices
bt = pd.DataFrame(0.0, index=["const"] + XT, columns=[f"task_{k}" for k in range(1, K + 1)])
bt.loc["const"] = rng.normal(0, 1.0, K)
for j, sd in [("female", 0.15), ("educ_mid", 0.2), ("educ_high", 0.3), ("age10", 0.3), ("age10_sq", 0.03),
              ("exper10", 0.3), ("exper10_sq", 0.05)]:
    bt.loc[j] = rng.normal(0, sd, K)
for k in range(1, K + 1):
    bt.loc[f"texp_{k}"] = rng.normal(0, 0.05, K)
logp = pd.DataFrame({"occ3": occs, "logp": rng.normal(0, 0.2, O)})


def people(n, occ_of, start_pid):
    age = rng.integers(20, 65, n)
    df = pd.DataFrame({"pid": np.arange(start_pid, start_pid + n), "occ3": occ_of, "female": rng.integers(0, 2, n),
                       "educ": rng.integers(1, 4, n), "age": age})
    df["exper"] = np.minimum(rng.integers(0, 45, n), age - 18)
    hist = []
    for pid, o, ex in zip(df.pid, df.occ3, df.exper):
        own = rng.integers(0, ex + 1) if ex > 0 else 0
        hist.append((pid, o, float(own)))
        rest = ex - own
        if rest > 0:
            hist.append((pid, int(rng.choice(occs)), float(rest)))
    return df, pd.DataFrame(hist, columns=["pid", "occ3", "cum_years"])


def logZ_of(df, te):
    d = add_derived(df).merge(te, on="pid", how="left")
    d[[c for c in XT if c.startswith("texp_")]] = d[[c for c in XT if c.startswith("texp_")]].fillna(0.0)
    X = np.column_stack([np.ones(len(d)), d[XT].to_numpy(float)])
    return d, X @ bt.to_numpy(float)


# LIAB: 60 persons per occupation, three years each
per = 60
P, H = people(O * per, np.repeat(occs, per), 1)
uneven = "--uneven-industries" in sys.argv
rows = []
for yr in (2017, 2018, 2019):
    d = P.copy(); d["year"] = yr; d["month"] = rng.integers(1, 13, len(d)); rows.append(d)
L = pd.concat(rows, ignore_index=True)
Hy = pd.concat([H.assign(year=yr) for yr in (2017, 2018, 2019)], ignore_index=True)
te = task_experience(Hy, alpha_df)
d = add_derived(L).merge(te, on=["pid", "year"], how="left").merge(alpha_df, on="occ3").merge(logp, on="occ3")
X = np.column_stack([np.ones(len(d)), d[XT].to_numpy(float)])
logZ = X @ bt.to_numpy(float)
d["ind2"] = rng.integers(1, 6, len(d))
if uneven:      # occupation o has industries o, o+1 and o+2 (modulo 5)
    d["ind2"] = (d["occ3"] + rng.integers(0, 3, len(d))) % 5 + 1
ind_effect = np.array([0.0, 0.3, -0.2, 0.4, 0.1])[d["ind2"].to_numpy() - 1] if uneven else 0.03 * (d["ind2"] == 2)
d["state"] = rng.integers(1, 5, len(d))
d["logfirmsize"] = rng.normal(4, 1, len(d)); d["firmage"] = rng.integers(1, 40, len(d))
d["logwage"] = ((d[ALPHA].to_numpy() * logZ).sum(axis=1) + d["logp"] + 0.02 * (d["year"] - 2017)
                + 0.05 * d["logfirmsize"] + ind_effect + rng.normal(0, 1, len(d)) * noise)
cols = ["pid", "year", "month", "occ3", "logwage", "female", "educ", "age", "exper", "ind2", "logfirmsize", "firmage", "state"]
with open(os.path.join(out, "liab.csv"), "w") as f:
    f.write(HDR); d[cols].to_csv(f, index=False)
with open(os.path.join(out, "history.csv"), "w") as f:
    f.write(HDR); Hy[["pid", "year", "occ3", "cum_years"]].to_csv(f, index=False)
with open(os.path.join(out, "alpha.csv"), "w") as f:
    f.write(HDR); alpha_df.to_csv(f, index=False)

# DiWaBe-IEB: workers with adoption drawn from the model
occ_of = rng.choice(occs, n_dw)
W, HW = people(n_dw, occ_of, 10_000_000)
teW = task_experience(HW.assign(year=0), alpha_df).drop(columns="year")
dw = add_derived(W).merge(teW, on="pid", how="left").merge(alpha_df, on="occ3").merge(logp, on="occ3")
dw[[c for c in XT if c.startswith("texp_")]] = dw[[c for c in XT if c.startswith("texp_")]].fillna(0.0)
Xw = np.column_stack([np.ones(len(dw)), dw[XT].to_numpy(float)])
lz = Xw @ bt.to_numpy(float)
A = dw[ALPHA].to_numpy(float)
x = lz - ((A * lz).sum(axis=1) + dw["logp"].to_numpy())[:, None]
zai = 1 + rng.uniform(0.0, 1.7, K)
logr = np.log(zai) - rng.uniform(4.0, 7.0, K)
psi, gam = 0.8, np.array([0.5, -0.3, 0.05, 0.1, -0.35])
theta = np.log(zai) - logr
G = (A * np.maximum(theta[None, :] - psi * x, 0)).sum(axis=1)
young = dw["age"].min()
S = dw[SHIFTERS].to_numpy(float) - np.array([0, young / 10, young ** 2 / 100, 0, 0])
mu = 5 + S @ gam
from scipy.stats import norm
lo = norm.cdf(-mu)
p = np.clip(norm.cdf(G - mu) - lo, 0, None) / (1 - lo)
dw["adopt"] = p if exact else (rng.uniform(size=len(p)) < p).astype(float)
dw["weight"] = rng.uniform(0.5, 2.0, len(dw))
with open(os.path.join(out, "diwabe.csv"), "w") as f:
    f.write(HDR); dw[["pid", "occ3", "adopt", "weight", "female", "educ", "age", "exper"]].to_csv(f, index=False)
with open(os.path.join(out, "history_diwabe.csv"), "w") as f:
    f.write(HDR); HW.to_csv(f, index=False)
pd.DataFrame({"k": range(1, K + 1), "zai": zai}).to_csv(os.path.join(out, "zai.csv"), index=False)
# planted values, kept for the test script only
bt.to_csv(os.path.join(out, "planted_beta_tilde.csv")); logp.to_csv(os.path.join(out, "planted_logp.csv"), index=False)
json.dump({"logr": list(logr), "psi": psi, "gamma": list(gam)}, open(os.path.join(out, "planted_model.json"), "w"))
print("made-up files written to", out)
