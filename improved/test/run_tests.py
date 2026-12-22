"""Runs the chain on the made-up files and writes only "passed" or "failed" per check to test/RESULT.txt.
No number from the made-up files is printed or written. Tolerances of T2 and T3 were set before the first run; T1 was
replaced after the first run (see the note written to RESULT.txt).
Run: python3 test/run_tests.py   (about three minutes with OMP_NUM_THREADS=1, much longer with many threads)"""
import os, sys, json, subprocess, importlib.util
import numpy as np, pandas as pd
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE); CODE = os.path.join(ROOT, "code")
sys.path.insert(0, CODE)
PY = sys.executable


def mod(name):
    spec = importlib.util.spec_from_file_location(name.replace(".py", "").lstrip("0123456789_"), os.path.join(CODE, name))
    m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m); return m


wage = mod("03_wage_regression.py"); model = mod("04_model.py")
res = []
def check(name, ok):
    res.append(f"{name}: {'passed' if ok else 'failed'}")

def sh(*a):
    return subprocess.run([PY] + list(a), capture_output=True, text=True).returncode == 0

# T0: the made-up sets are written
EX, ST = os.path.join(HERE, "made_up_exact"), os.path.join(HERE, "made_up_paper_scale")
check("T0a made-up set, exact adoption, written", sh(os.path.join(HERE, "make_data.py"), EX, "20000", "1", "--exact"))
check("T0b made-up set, 0/1 adoption at the paper's sample size, written", sh(os.path.join(HERE, "make_data.py"), ST, "6105", "2"))

# T0d: the match rule behind the count of out/checks.txt A. On 2026-12-18 the rule was applied to rounded values, and two
# gaps of 0.0048 were counted as misses.
lm = mod("05_public_checks.py").leaf_match
check("T0d match rule of Table F.4: a gap of 0.0048 matches, a gap of 0.0052 does not",
      list(lm([0.1048, 0.0952, 0.1052, 0.0948], [0.1] * 4)) == [True, True, False, False])

# T1: wage step. A first version (made-up wages with an error term, tolerance 0.05 on every task coefficient) failed
# for both methods; diagnosis: age with age squared is imprecise at 60 persons per occupation, and experience equals the
# sum of the nine task-experience terms by the paper's own definitions (PDF p. 26), so those ten
# coefficients are not separately identified. Replaced by a test on wages without error, where the algebra must hold.
NF = os.path.join(HERE, "made_up_no_wage_noise")
check("T0c made-up set, wages without error, written", sh(os.path.join(HERE, "make_data.py"), NF, "3000", "3", "--no-wage-noise"))
pl = pd.read_csv(os.path.join(NF, "planted_beta_tilde.csv"), index_col=0)
plp = pd.read_csv(os.path.join(NF, "planted_logp.csv"))
from common import XT as XT_, add_derived, task_experience, ALPHA as AL
ident = [j for j in XT_ if j != "exper10" and not j.startswith("texp_")]
nonid = ["exper10"] + [j for j in XT_ if j.startswith("texp_")]
liab, alpha = wage.load(NF)
check("T1 identity: experience equals the sum of task experience in the made-up LIAB",
      bool(np.allclose(liab["exper10"], liab[[j for j in XT_ if j.startswith("texp_")]].sum(axis=1))))
for method in ("byocc", "interacted"):
    B, logp, _ = wage.run(NF, method)
    check(f"T1 wage step ({method}), no wage error: identified task coefficients equal planted (1e-4)",
          bool(np.abs(B.loc[ident].to_numpy() - pl.loc[ident].to_numpy()).max() < 1e-4))
    Xn = liab[nonid].to_numpy(float)
    dpred = Xn @ (B.loc[nonid].to_numpy() - pl.loc[nonid].to_numpy())
    check(f"T1 wage step ({method}), no wage error: experience terms give the planted prediction (1e-4)",
          bool(np.abs(dpred).max() < 1e-4))
    m = alpha.merge(logp, on="occ3").merge(plp.rename(columns={"logp": "lp0"}), on="occ3")
    A = m[AL].to_numpy(float)
    fe_ours = A @ B.loc["const"].to_numpy() + m["logp"].to_numpy()
    fe_pl = A @ pl.loc["const"].to_numpy() + m["lp0"].to_numpy()
    check(f"T1 wage step ({method}), no wage error: occupation intercepts equal planted (1e-4)",
          bool(np.abs(fe_ours - fe_pl).max() < 1e-4))

# T1u: the same, with occupations that do not all have the same industries. Added on 2026-12-21: the first version of the
# byocc method gave each occupation its own controls and failed this test.
UN = os.path.join(HERE, "made_up_uneven")
check("T1u made-up set, wages without error, industries differ by occupation, written",
      sh(os.path.join(HERE, "make_data.py"), UN, "3000", "4", "--no-wage-noise", "--uneven-industries"))
pl = pd.read_csv(os.path.join(UN, "planted_beta_tilde.csv"), index_col=0)
plp = pd.read_csv(os.path.join(UN, "planted_logp.csv"))
alpha = pd.read_csv(os.path.join(UN, "alpha.csv"), comment="#")
for method in ("byocc", "interacted"):
    B, logp, _ = wage.run(UN, method)
    m = alpha.merge(logp, on="occ3").merge(plp.rename(columns={"logp": "lp0"}), on="occ3")
    A = m[AL].to_numpy(float)
    d = A @ (B.loc["const"].to_numpy() - pl.loc["const"].to_numpy()) + m["logp"].to_numpy() - m["lp0"].to_numpy()
    check(f"T1u wage step ({method}): occupation intercepts equal planted (1e-4)", bool(np.abs(d).max() < 1e-4))
    check(f"T1u wage step ({method}): identified task coefficients equal planted (1e-4)",
          bool(np.abs(B.loc[ident].to_numpy() - pl.loc[ident].to_numpy()).max() < 1e-4))

# T2: with planted wage inputs and exact adoption, the optimizer returns the planted model parameters
import shutil
for f in ("planted_beta_tilde.csv", "planted_logp.csv"):
    shutil.copy(os.path.join(EX, f), os.path.join(EX, f.replace("planted_", "")))
D = model.build_inputs(EX, os.path.join(EX, "zai.csv"))
pm = json.load(open(os.path.join(EX, "planted_model.json")))
t4, params, preds = model.run(D, starts=2)
p = model.params_table(params).set_index(["spec", "param"])["value"]
lr = np.array([p[("Full", f"log_r_{k}")] for k in range(1, 10)])
check("T2 Full: log user costs within 0.05 of planted", bool(np.abs(lr - np.array(pm["logr"])).max() < 0.05))
check("T2 Full: psi within 0.05 of planted", bool(abs(p[("Full", "psi")] - pm["psi"]) < 0.05))
g = np.array([p[("Full", f"gamma_{j}")] for j in model.SHIFTERS])
check("T2 Full: gamma within 0.05 of planted", bool(np.abs(g - np.array(pm["gamma"])).max() < 0.05))
r2 = t4.set_index("spec")["R2"]
check("T2 Full: R2 above 0.999 when adoption is the planted probability", bool(r2["Full"] > 0.999))
check("T2 R2 weakly increasing over Exposure, User Cost, Comparative Advantage, Full",
      bool(all(np.diff(r2[model.SPECS].to_numpy()) >= -1e-9)))
check("T2 parameter counts 1, 9, 10, 15", list(t4["N_params"]) == [1, 9, 10, 15])
sd, W = preds["s_data"].to_numpy(), preds["W"].to_numpy(); sb = np.clip(sd, 0.1, 0.9); oi = W / (sb * (1 - sb))
q = [float((oi * (sd - preds[f"s_{s}"].to_numpy()) ** 2).sum()) for s in model.SPECS]
tss = float((oi * (sd - (oi * sd).sum() / oi.sum()) ** 2).sum())
check("T2 MAIC - 2N and MBIC - N log O equal Q computed again from the shares",
      bool(np.allclose(t4["MAIC"] - 2 * t4["N_params"], q) and np.allclose(t4["MBIC"] - t4["N_params"] * np.log(len(sd)), q)))
check("T2 R2 equals 1 - Q / weighted total sum of squares, computed again from the shares",
      bool(np.allclose(t4["R2"], 1 - np.array(q) / tss)))

# T3: the whole chain from the LIAB layout to Table 4 at the paper's sample size, by the command line
ok = sh(os.path.join(CODE, "03_wage_regression.py"), "--data", ST)
ok = ok and sh(os.path.join(CODE, "04_model.py"), "--data", ST, "--zai", os.path.join(ST, "zai.csv"), "--starts", "2")
check("T3 chain runs end to end (03 then 04) at the paper's sample size", ok)
if ok:
    t = pd.read_csv(os.path.join(ST, "table4.csv"))
    check("T3 Table 4 layout: four rows, R2, Corr, MAIC, MBIC finite", len(t) == 4 and bool(np.isfinite(t[["R2", "Corr", "MAIC", "MBIC"]].to_numpy()).all()))
    check("T3 R2 weakly increasing across the nested specifications", bool(all(np.diff(t["R2"].to_numpy()) >= -1e-6)))
ok = sh(os.path.join(CODE, "04_model.py"), "--data", ST, "--zai", os.path.join(ST, "zai.csv"), "--starts", "1",
        "--wage", "raw", "--trunc", "none", "--tss-mean", "w", "--out", os.path.join(HERE, "tmp_inter"))
check("T3 switches --wage raw --trunc none --tss-mean w run", ok)

note = ("First run (2026-12-18), since replaced: T1 wage step (byocc) recovers planted task coefficients within 0.05: failed;"
        " T1 wage step (interacted) recovers planted task coefficients within 0.05: failed. Cause: imprecision with an error"
        " term, and experience equal to the sum of task experience (not identified separately). Replaced by the no-error T1.\n"
        "2026-12-21: T1u added. The byocc method then in use failed it (occupation intercepts); passed after the correction in code/03_wage_regression.py.\n"
        "2026-12-21: the last check (switches) failed in a fresh copy, since 04_model.py did not create its --out folder; corrected in 03 and 04.\n")
open(os.path.join(HERE, "RESULT.txt"), "w").write(
    "Made-up files only (header MADE UP, FOR EXECUTION ONLY). Each check: passed or failed.\n" + note + "\n".join(res) + "\n")
# the made-up sets and every file derived from them are removed; run this script again to regenerate them
for d in (EX, ST, NF, UN, os.path.join(HERE, "tmp_inter")):
    shutil.rmtree(d, ignore_errors=True)
print("\n".join(res))
