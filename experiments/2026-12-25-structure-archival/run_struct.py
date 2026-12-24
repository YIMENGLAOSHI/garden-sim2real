"""run_struct.py — 执行 PREREG.md（f5f418c）：入度=0 是否预测归档。

顺序：先算 → 再对照预注册门槛 → 写 result2.json。门槛已在上一提交固化，未改动。
"""
from __future__ import annotations

import csv
import json
import math
import os
import random
import sys

SIM = r"D:\github-music\garden-simulator"
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(HERE)), "tools"))
from gap_metrics import gap_metrics          # noqa: E402

live = json.load(open(os.path.join(SIM, "data", "graph_live.json"), encoding="utf-8"))
edges = json.load(open(os.path.join(SIM, "data", "edges_live.json"), encoding="utf-8"))

nodes = sorted(live["nodes"])
indeg = {n: 0 for n in nodes}
for e in edges:
    if e["to"] in indeg:
        indeg[e["to"]] += 1

pairs = []
for n in nodes:
    sim = 1 if indeg[n] == 0 else 0
    real = 1 if live["nodes"][n]["state"] == "archived" else 0
    pairs.append({"condition": n, "sim": sim, "real": real})

n_arch = sum(p["real"] for p in pairs)
n_zero_in = sum(p["sim"] for p in pairs)
hits = [p["condition"] for p in pairs if p["sim"] == 1 and p["real"] == 1]
missed = [p["condition"] for p in pairs if p["sim"] == 0 and p["real"] == 1]
print("   仓 %d ｜ 已归档 %d ｜ 入度=0 %d ｜ 入度=0 且归档 %d" % (
    len(nodes), n_arch, n_zero_in, len(hits)))

model = gap_metrics(pairs)

nullp = [{"condition": p["condition"], "sim": 0, "real": p["real"]} for p in pairs]
null = gap_metrics(nullp)

rnd = random.Random(20261225)
labels = [p["sim"] for p in pairs]
perms = []
for _ in range(200):
    shuffled = labels[:]
    rnd.shuffle(shuffled)
    perms.append(gap_metrics([{"condition": p["condition"], "sim": s, "real": p["real"]}
                              for p, s in zip(pairs, shuffled)])["rmse"])
perms.sort()
q95 = perms[int(0.95 * len(perms))]

gate_ratio = model["rmse"] / null["rmse"] if null["rmse"] else None
ok_gain = gate_ratio is not None and gate_ratio <= 0.85
ok_perm = model["rmse"] < q95
print("   模型 RMSE = %.4f  nRMSE = %s" % (model["rmse"], model["nrmse"]))
print("   零模型 RMSE = %.4f  → 比值 = %s（门槛 ≤0.85）→ %s" % (
    null["rmse"], round(gate_ratio, 4) if gate_ratio is not None else "n/a",
    "达标" if ok_gain else "不达标"))
print("   置换 95 分位 = %.4f（模型须 < 此值）→ %s" % (
    q95, "优于随机" if ok_perm else "与随机标签不可区分"))

out = {"prereg_commit": "f5f418c",
       "n_nodes": len(nodes), "n_archived": n_arch, "n_zero_indegree": n_zero_in,
       "model": model, "null_model": null,
       "gate_ratio": round(gate_ratio, 6) if gate_ratio is not None else None,
       "perm_q95": q95, "perm_trials": len(perms),
       "verdict_gain": ok_gain, "verdict_permutation": ok_perm,
       "hits_zero_in_and_archived": sorted(hits),
       "archived_but_referenced": sorted(missed)[:20]}
json.dump(out, open(os.path.join(HERE, "result2.json"), "w", encoding="utf-8"),
          ensure_ascii=False, indent=1)
with open(os.path.join(HERE, "pairs.csv"), "w", encoding="utf-8", newline="") as f:
    w = csv.DictWriter(f, fieldnames=["condition", "sim", "real"])
    w.writeheader()
    w.writerows(pairs)
print("   写出 result2.json / pairs.csv")
print("   入度=0 且归档：%s" % (", ".join(sorted(hits)[:12]) or "无"))
print("   被引用但仍归档（反例）：%s" % (", ".join(sorted(missed)[:12]) or "无"))
