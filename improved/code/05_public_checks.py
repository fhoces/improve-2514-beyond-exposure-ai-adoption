"""Writes out/checks.txt: the exposure step against Table F.4 and Table 5 (needs the output of 01_exposure.py), and
arithmetic on numbers printed in Tables 4, 5 and F.5. Added on 2026-12-21 so that every count in the file comes from code.
Run: python3 code/05_public_checks.py"""
import os, sys
import numpy as np, pandas as pd
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE); sys.path.insert(0, HERE)
from table_f4 import CLUSTERS


def leaf_match(ours, printed, tol=0.005):
    """Equal after rounding to three decimals, or an unrounded gap of at most tol (small allowance for floating point)."""
    ours, printed = np.asarray(ours, float), np.asarray(printed, float)
    return (np.round(ours, 3) == printed) | (np.abs(ours - printed) <= tol + 1e-9)


# Printed values: Table 4 (PDF page 33), Table 5 columns r and log ratio (PDF page 35), Table F.5 (PDF page 73)
T4 = [("Exposure", 0.144, 5083, 5086, 1), ("User Cost", 0.474, 3139, 3164, 9),
      ("Comparative Advantage", 0.515, 2900, 2928, 10), ("Full", 0.561, 2636, 2679, 15)]
T5 = {1: (1.657, 2.382, -0.363), 2: (1.314, 0.040, 3.504), 3: (2.112, 0.029, 4.277), 4: (2.140, 0.005, 6.150),
      5: (1.038, 0.095, 2.388), 6: (2.711, 0.001, 8.388), 7: (1.544, 0.013, 4.809), 8: (1.481, 0.013, 4.725),
      9: (1.767, 0.009, 5.282)}
Q_F5, OCC = 3121, 129


def main():
    names = pd.read_csv(os.path.join(ROOT, "inputs/onet/db_27_2_text/Content Model Reference.txt"),
                        sep="\t").set_index("Element ID")["Element Name"]
    L = pd.read_csv(os.path.join(ROOT, "out/leaf_gwa_exposure.csv")); Z = pd.read_csv(os.path.join(ROOT, "out/task_zai.csv"))
    L["ok"] = leaf_match(L["ours"], L["printed"]); L["gap"] = (L["ours"] - L["printed"]).abs()
    Z["gap"] = Z["zai_ours"] / Z["zai_printed"] - 1; Z["ok"] = Z["gap"].abs() <= 0.04
    word = lambda ok: "match" if ok else "miss"
    o = ["Checks of census entry 2514 (18 December 2026; counts by code since 21 December 2026). Public data only: Eloundou et al. labels",
         "(GPTs-are-GPTs, full_labelset.tsv) and O*NET 27.2. No number from made-up files appears here.", "",
         "A. Table F.4: exposure of the 37 leaf GWAs (Eloundou beta, task scores averaged to DWAs, DWAs to leaf GWAs).",
         "Match rule: equal after rounding to three decimals, or an unrounded gap of at most 0.005."]
    for r, g in L.groupby("rater", sort=False):
        o.append(f"  rater {r}: {g['ok'].sum()} of {len(g)} match; {(g['ours'].round(3) == g['printed']).sum()} equal at three "
                 f"decimals; largest gap {g['gap'].max():.3f}; rank correlation {g['ours'].corr(g['printed'], method='spearman'):.3f}")
    o.append("  rater gpt4, each leaf (ours, printed, verdict):")
    for r in L[L["rater"] == "gpt4"].itertuples():
        o.append(f"    {names[r.gwa]} (cluster {r.cluster}): {r.ours:.3f}, {r.printed:.3f}, {word(r.ok)}")
    o += ["  Verdict A: partial. The GPT-4 labels are clearly the closer. The cause of the misses is not known.",
          "  Not tested: Table F.4 prints \"Interacting With Computers\", which O*NET 27.2 names \"Working with Computers\", so the",
          "  authors may have used another O*NET release. No other release was run: the variants were fixed before the results.", "",
          "B. Table 5, column Z_AI = 1/(1 - e_k) for the nine clusters. Match rule: within 4 percent in levels."]
    for (r, a), g in Z.groupby(["rater", "aggregation"], sort=False):
        o.append(f"  {r}, {a}: {g['ok'].sum()} of 9 within 4 percent")
    o.append("  chosen variant (gpt4, mean over task and DWA pairs), each task (ours, printed, gap, verdict):")
    for r in Z[(Z["rater"] == "gpt4") & (Z["aggregation"] == "c_mean_over_task_dwa_pairs")].itertuples():
        o.append(f"    {r.k} {CLUSTERS[r.k]}: {r.zai_ours:.3f}, {r.zai_printed:.3f}, {100 * r.gap:+.1f} percent, {word(r.ok)}")
    o += ["  Verdict B: no variant matches all nine; Technical Activities misses under every variant. The chosen variant is the one",
          "  of the variants listed in out/choices.tsv before the run that came closest to this column, so its agreement is partly",
          "  by selection.", "",
          "C. Arithmetic on printed numbers only (no data)."]
    for n, r2, aic, bic, k in T4:
        q = aic - 2 * k
        o.append(f"  {n}: (MBIC - MAIC)/(log {OCC} - 2) = {(bic - aic) / (np.log(OCC) - 2):.2f}, so N = {k}; "
                 f"Q = MAIC - 2N = {q}; Q/(1 - R2) = {q / (1 - r2):.0f}")
    q = T4[1][2] - 2 * T4[1][4]
    o += ["  Verdict C: the parameter counts are 1, 9, 10 and 15 (one user cost; nine; nine and psi; nine, psi and five shifters),",
          "  as coded. The four rows give nearly the same total weighted sum of squares, so R2 = 1 - Q / TSS with one denominator,",
          f"  as coded. User Cost Q = {q} against {Q_F5} in Table F.5 (Clustered GWAs): {word(q == Q_F5)}.",
          "  Table 5, log(Z_AI/r) from the printed Z_AI and r, against the printed column:"]
    for k, (z, r, lr) in T5.items():
        lo, hi = np.log((z - .0005) / (r + .0005)) - .0005, np.log((z + .0005) / (r - .0005)) + .0005
        o.append(f"    task {k}: {np.log(z / r):.3f} against {lr:.3f}, {'within' if lo <= lr <= hi else 'outside'} the rounding of Z_AI and r")
    o += ["", "D. Main output (Table 4, Full, R2 0.561): not computed. The adoption and wage data are confidential."]
    open(os.path.join(ROOT, "out/checks.txt"), "w").write("\n".join(o) + "\n")
    print("wrote out/checks.txt")


if __name__ == "__main__":
    main()
