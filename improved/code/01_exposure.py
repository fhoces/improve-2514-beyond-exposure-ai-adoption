"""Block A (public data): task exposure e_k and AI productivity Z_AI_k = 1/(1 - e_k) for the nine task clusters.
Inputs: inputs/eloundou/full_labelset.tsv (Eloundou et al., GPTs-are-GPTs repository) and the O*NET 27.2 text database
(inputs/onet/db_27_2_text/: Tasks to DWAs.txt, DWA Reference.txt). Outputs: out/leaf_gwa_exposure.csv,
out/task_zai.csv, out/task_zai_chosen.csv. The variants run are the ones listed in out/choices.tsv before the run; none is added after."""
import os, sys
import numpy as np, pandas as pd
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
from table_f4 import F4, ZAI_PRINTED, CLUSTERS

ONET = os.path.join(ROOT, "inputs/onet/db_27_2_text")
lab = pd.read_csv(os.path.join(ROOT, "inputs/eloundou/full_labelset.tsv"), sep="\t")
lab = lab.rename(columns={"O*NET-SOC Code": "soc", "Task ID": "task"})
lab["task"] = lab["task"].astype(int)
lab["beta_gpt4"] = lab["beta"]
hum = {"E0": 0.0, "E1": 1.0, "E2": 0.5}
lab["beta_human"] = lab["human_exposure_agg"].map(hum)
t2d = pd.read_csv(os.path.join(ONET, "Tasks to DWAs.txt"), sep="\t").rename(
    columns={"O*NET-SOC Code": "soc", "Task ID": "task", "DWA ID": "dwa"})
dref = pd.read_csv(os.path.join(ONET, "DWA Reference.txt"), sep="\t").rename(columns={"Element ID": "gwa", "DWA ID": "dwa"})
pairs = t2d[["soc", "task", "dwa"]].drop_duplicates().merge(lab[["soc", "task", "beta_gpt4", "beta_human"]],
                                                           on=["soc", "task"], how="inner")
pairs = pairs.merge(dref[["dwa", "gwa"]], on="dwa", how="left")
cl = {e: c for e, c, _ in F4}; pr = {e: v for e, _, v in F4}
pairs["cluster"] = pairs["gwa"].map(cl)
diag = {"task_dwa_pairs_with_label": len(pairs), "tasks_labelled": lab["task"].nunique(),
        "tasks_matched": pairs["task"].nunique(), "dwas": pairs["dwa"].nunique(), "leaf_gwas": pairs["gwa"].nunique(),
        "pairs_without_cluster": int(pairs["cluster"].isna().sum())}

leaf_rows, task_rows = [], []
for rater in ["gpt4", "human"]:
    col = f"beta_{rater}"
    dwa = pairs.groupby(["gwa", "dwa"], as_index=False)[col].mean()
    leaf = dwa.groupby("gwa")[col].mean()
    for e, c, v in F4:
        leaf_rows.append({"rater": rater, "gwa": e, "cluster": c, "ours": leaf.get(e, np.nan), "printed": v})
    dwa["cluster"] = dwa["gwa"].map(cl)
    leafdf = leaf.rename("e").reset_index(); leafdf["cluster"] = leafdf["gwa"].map(cl)
    variants = {"a_mean_of_leaf_gwas": leafdf.groupby("cluster")["e"].mean(),
                "b_mean_over_dwas": dwa.groupby("cluster")[col].mean(),
                "c_mean_over_task_dwa_pairs": pairs.groupby("cluster")[col].mean()}
    for name, s in variants.items():
        for k in range(1, 10):
            e = s.get(k, np.nan)
            task_rows.append({"rater": rater, "aggregation": name, "k": k, "task": CLUSTERS[k], "e_k": e,
                              "zai_ours": 1 / (1 - e), "zai_printed": ZAI_PRINTED[k]})
os.makedirs(os.path.join(ROOT, "out"), exist_ok=True)
pd.DataFrame(leaf_rows).to_csv(os.path.join(ROOT, "out/leaf_gwa_exposure.csv"), index=False)
Z = pd.DataFrame(task_rows)
Z.to_csv(os.path.join(ROOT, "out/task_zai.csv"), index=False)
# the variant chosen in out/choices.tsv, in the layout 04_model.py reads
Z[(Z["rater"] == "gpt4") & (Z["aggregation"] == "c_mean_over_task_dwa_pairs")][["k", "zai_ours"]].rename(
    columns={"zai_ours": "zai"}).to_csv(os.path.join(ROOT, "out/task_zai_chosen.csv"), index=False)
print(diag)
