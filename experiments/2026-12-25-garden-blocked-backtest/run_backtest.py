"""run_backtest.py — 按 PREREG.md 生成 map.json / pairs.csv 并算三种残差。

只读两个仓的落盘数据，不联网、不生成任何观测值。
"""
from __future__ import annotations

import csv
import json
import os
import random
import subprocess
import sys

SIM = r"D:\github-music\garden-simulator"
HERE = os.path.dirname(os.path.abspath(__file__))
SNAPSHOT = "2026-12-11T00:00:00Z"
sys.path.insert(0, os.path.join(SIM, "engine"))
import sim_engine as E      # noqa: E402

live = json.load(open(os.path.join(SIM, "data", "graph_live.json"), encoding="utf-8"))
old = json.load(open(os.path.join(SIM, "data", "graph.json"), encoding="utf-8"))
repos = sorted(live["nodes"])

mapping, excluded = {}, []
for nid, meta in old["nodes"].items():
    nm = (meta.get("name") or "").lower().strip()
    hits = [r for r in repos if nm and (nm == r.lower() or nm in r.lower())]
    if len(hits) == 1:
        mapping[nid] = hits[0]
    else:
        excluded.append({"node": nid, "name": meta.get("name"),
                         "reason": "多义" if len(hits) > 1 else "无命中",
                         "candidates": hits})

json.dump({"snapshot_date": SNAPSHOT, "mapped": mapping, "excluded": excluded,
           "rule": "旧图 name 子串匹配真实仓名，仅保留唯一命中"},
          open(os.path.join(HERE, "map.json"), "w", encoding="utf-8"),
          ensure_ascii=False, indent=1)

nodes, edges = E.load(os.path.join(SIM, "data", "graph.json"))
edges_x = E._expand(nodes, edges)
blocked = E.effectively_blocked(nodes, edges_x)
direct = set(E.blocked_nodes(nodes))

rows = []
for nid, repo in sorted(mapping.items()):
    sim = 1 if nid in blocked else 0
    lp = live["nodes"][repo].get("last_real_push") or ""
    real = 1 if (lp and lp < SNAPSHOT) else 0
    rows.append({"condition": repo, "sim": sim, "real": real,
                 "node": nid, "last_real_push": lp,
                 "direct_blocked": int(nid in direct)})

with open(os.path.join(HERE, "pairs.csv"), "w", encoding="utf-8", newline="") as f:
    w = csv.DictWriter(f, fieldnames=["condition", "sim", "real"])
    w.writeheader()
    for r in rows:
        w.writerow({k: r[k] for k in ("condition", "sim", "real")})
# 附带可复查明细（工具不读这个，只供人工核对）
with open(os.path.join(HERE, "pairs_detail.csv"), "w", encoding="utf-8", newline="") as f:
    w = csv.DictWriter(f, fieldnames=["condition", "node", "sim", "real",
                                      "direct_blocked", "last_real_push"])
    w.writeheader()
    w.writerows(rows)



sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(HERE)), "tools"))
from gap_metrics import gap_metrics as _gm          # noqa: E402


def run(path, label):
    rows_ = [{"condition": r["condition"], "sim": float(r["sim"]),
              "real": float(r["real"])}
             for r in csv.DictReader(open(path, encoding="utf-8-sig"))]
    d = _gm(rows_)
    d["verdict"] = ("无效（real 零方差）" if d["nrmse"] is None
                    else "通过" if d["rmse"] <= 0.50 else "未通过")
    print("   %-12s n=%d bias=%+.4f RMSE=%.4f nRMSE=%s max=%s -> %s" % (
        label, d["n"], d["bias"], d["rmse"], d["nrmse"], d["max_abs_gap"], d["verdict"]))
    return d


print("   映射：唯一 %d，排除 %d（多义 %d / 无命中 %d）" % (
    len(mapping), len(excluded),
    sum(1 for e in excluded if e["reason"] == "多义"),
    sum(1 for e in excluded if e["reason"] == "无命中")))
print("   模型预测被卡 = %d/%d   实际无进展 = %d/%d" % (
    sum(r["sim"] for r in rows), len(rows), sum(r["real"] for r in rows), len(rows)))
model = run(os.path.join(HERE, "pairs.csv"), "模型")

null_rows = [{"condition": r["condition"], "sim": 0, "real": r["real"]} for r in rows]
np_ = os.path.join(HERE, "pairs_nullmodel.csv")
with open(np_, "w", encoding="utf-8", newline="") as f:
    w = csv.DictWriter(f, fieldnames=["condition", "sim", "real"])
    w.writeheader()
    w.writerows(null_rows)
null = run(np_, "零模型")

perm = [{"condition": r["condition"], "real": r["real"], "sim": 0} for r in rows]
rnd = random.Random(20261225)
labels = [r["sim"] for r in rows]
rnd.shuffle(labels)
for r, s in zip(perm, labels):
    r["sim"] = s
pp = os.path.join(HERE, "pairs_permuted.csv")
with open(pp, "w", encoding="utf-8", newline="") as f:
    w = csv.DictWriter(f, fieldnames=["condition", "sim", "real"])
    w.writeheader()
    w.writerows(perm)
placebo = run(pp, "置换对照")

gain = None if null["rmse"] == 0 else model["rmse"] / null["rmse"]
print("\n   零模型门槛：模型/零模型 RMSE 比 = %s（要求 ≤0.85）→ %s" % (
    round(gain, 4) if gain is not None else "n/a",
    "达标" if gain is not None and gain <= 0.85 else "不达标"))
print("   负向对照：置换后 verdict = %s（必须为“未通过”，否则判据无效）" % placebo["verdict"])

wrong = [r for r in rows if r["sim"] != r["real"]]
print("   判错 %d 个：%s" % (len(wrong), ", ".join(
    "%s(sim%d/real%d)" % (r["condition"], r["sim"], r["real"]) for r in wrong[:10])))
