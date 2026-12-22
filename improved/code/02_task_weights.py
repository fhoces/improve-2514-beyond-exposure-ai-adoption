"""Block B (public data, O*NET part): task weights alpha_ok for the nine clusters at O*NET-SOC level, from O*NET task
importance (IM), the task to DWA links and the DWA to leaf GWA links, normalized within occupation (Appendix C.1).
The step to German 3-digit KldB 2010 occupations (map_to_kldb) needs a crosswalk file that is not fetched in this run.

Run: python3 code/02_task_weights.py [--split equal|full]
  --split equal (default): a task's IM is divided equally among its DWAs, so each task counts once.
  --split full: a task's full IM counts for each of its DWAs.
Output: out/task_weights_onet.csv (soc, alpha_1 .. alpha_9)."""
import os, sys, argparse
import numpy as np, pandas as pd
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
from table_f4 import F4

ONET = os.path.join(ROOT, "inputs/onet/db_27_2_text")
CL = {e: c for e, c, _ in F4}


def onet_weights(split="equal"):
    tr = pd.read_csv(os.path.join(ONET, "Task Ratings.txt"), sep="\t")
    im = tr[tr["Scale ID"] == "IM"].rename(columns={"O*NET-SOC Code": "soc", "Task ID": "task", "Data Value": "im"})
    t2d = pd.read_csv(os.path.join(ONET, "Tasks to DWAs.txt"), sep="\t").rename(
        columns={"O*NET-SOC Code": "soc", "Task ID": "task", "DWA ID": "dwa"})[["soc", "task", "dwa"]].drop_duplicates()
    dref = pd.read_csv(os.path.join(ONET, "DWA Reference.txt"), sep="\t").rename(columns={"Element ID": "gwa", "DWA ID": "dwa"})
    p = t2d.merge(im[["soc", "task", "im"]], on=["soc", "task"]).merge(dref[["dwa", "gwa"]], on="dwa")
    p["cluster"] = p["gwa"].map(CL)
    if split == "equal":
        p["w"] = p["im"] / p.groupby(["soc", "task"])["dwa"].transform("count")
    else:
        p["w"] = p["im"]
    w = p.pivot_table(index="soc", columns="cluster", values="w", aggfunc="sum").reindex(columns=range(1, 10)).fillna(0.0)
    w = w.div(w.sum(axis=1), axis=0)
    w.columns = [f"alpha_{k}" for k in w.columns]
    return w.reset_index()


def map_to_kldb(weights_soc, crosswalk):
    """crosswalk: DataFrame with columns kldb3 and soc (O*NET-SOC 2019 codes), many to many, built from the public
    KldB 2010 to ISCO-08 key of the German employment agency and the ISCO-08 to SOC tables (PDF p. 15).
    German occupations matched to several O*NET occupations get the simple average of their weights (as the paper says);
    the result is normalized again within occupation."""
    m = crosswalk[["kldb3", "soc"]].drop_duplicates().merge(weights_soc, on="soc")
    a = m.groupby("kldb3")[[f"alpha_{k}" for k in range(1, 10)]].mean()
    return a.div(a.sum(axis=1), axis=0).reset_index()


if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("--split", default="equal", choices=["equal", "full"])
    a = ap.parse_args()
    w = onet_weights(a.split)
    w.to_csv(os.path.join(ROOT, "out/task_weights_onet.csv"), index=False)
    print("occupations", len(w), "rows summing to 1:", int(np.isclose(w.iloc[:, 1:].sum(axis=1), 1).sum()))
