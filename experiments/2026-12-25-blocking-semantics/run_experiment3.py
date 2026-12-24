"""run_experiment3.py — 执行 PREREG.md（b4a21c1）：any/all/majority 三口径预测力。

三变体全部报告，不只报最优；判定线在 PREREG 里已固化，本脚本不引入新阈值。
"""
from __future__ import annotations

import csv
import json
import os
import random
import sys

SIM = r"D:\github-music\garden-simulator"
HERE = os.path.dirname(os.path.abspath(__file__))
EXP1 = os.path.join(os.path.dirname(HERE), "2026-12-25-garden-blocked-backtest")
MEDIAN = 6            # PREREG §1：≥ 中位数即"推进不弱"
THRESH = 0.40         # PREREG §3.1
sys.path.insert(0, os.path.join(SIM, "engine"))
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(HERE)), "tools"))
import sim_engine as E              # noqa: E402
from gap_metrics import gap_metrics  # noqa: E402

m = json.load(open(os.path.join(EXP1, "map.json"), encoding="utf-8"))["mapped"]
cw = json.load(open(os.path.join(EXP1, "commits_window.json"), encoding="utf-8"))["counts"]
nodes, edges = E.load(os.path.join(SIM, "data", "graph.json"))
edges_x = E._expand(nodes, edges)

rows = []
for nid, repo in sorted(m.items()):
    sub = cw[repo]["window_substantive"]
    rows.append({"node": nid, "repo": repo, "substantive": sub,
                 "real": 1 if sub >= MEDIAN else 0})

per_mode = {}
for mode in E.BLOCK_MODES:
    blocked = E.effectively_blocked(nodes, edges_x, mode)
    for r in rows:
        r[mode] = 0 if r["node"] in blocked else 1
    per_mode[mode] = sorted(k for k, v in m.items() if v and k in blocked)

reals = [r["real"] for r in rows]
ones = sum(reals)
null_rmse = (sum((1 - x) ** 2 for x in reals) / len(rows)) ** 0.5
print("   样本 = %d ｜ real=1（实质提交 ≥%d）= %d ｜ null 基线 RMSE = %.4f" % (
    len(rows), MEDIAN, ones, null_rmse))

rnd = random.Random(20261225)
perms = {}
for mode in E.BLOCK_MODES:
    lab = [r[mode] for r in rows]
    vals = []
    for _ in range(200):
        sh = lab[:]
        rnd.shuffle(sh)
        vals.append(gap_metrics([{"condition": r["repo"], "sim": s, "real": r["real"]}
                                 for r, s in zip(rows, sh)])["rmse"])
    vals.sort()
    perms[mode] = vals[int(0.95 * len(vals))]

results = {}
detail = []
for mode in E.BLOCK_MODES:
    pairs = [{"condition": r["repo"], "sim": r[mode], "real": r["real"]} for r in rows]
    g = gap_metrics(pairs)
    verdict = ("无效（零方差）" if g["nrmse"] is None
               else "通过" if g["rmse"] <= THRESH else "未通过")
    ratio = g["rmse"] / null_rmse if null_rmse else None
    results[mode] = dict(g, verdict=verdict, null_rmse=round(null_rmse, 6),
                         gain_ratio=round(ratio, 4) if ratio else None,
                         gain_ok=bool(ratio and ratio <= 0.85),
                         perm_q95=round(perms[mode], 6),
                         beats_permutation=bool(g["rmse"] < perms[mode]),
                         blocked_nodes=per_mode[mode])
    print("   V[%-9s] RMSE=%.4f nRMSE=%s → %s ｜ /null=%.4f（≤0.85→%s）"
          " ｜ 置换95分位=%.4f（<→%s） ｜ 判阻塞 %d 个" % (
              mode, g["rmse"], g["nrmse"], verdict, ratio or -1,
              "达标" if results[mode]["gain_ok"] else "不达标",
              perms[mode], "优于随机" if results[mode]["beats_permutation"] else "不可区分",
              len(per_mode[mode])))
    for r in rows:
        detail.append({"mode": mode, "repo": r["repo"], "node": r["node"],
                       "substantive": r["substantive"], "real": r["real"],
                       "sim": r[mode], "wrong": int(r[mode] != r["real"])})

with open(os.path.join(HERE, "detail.csv"), "w", encoding="utf-8", newline="") as f:
    w = csv.DictWriter(f, fieldnames=["mode", "repo", "node", "substantive",
                                      "real", "sim", "wrong"], lineterminator="\n")
    w.writeheader()
    w.writerows(detail)

# PREREG §4：结论口径事先约定
if all(not results[k]["gain_ok"] for k in E.BLOCK_MODES):
    concl = "三变体全部不达标 → 阻塞传播对实际推进无预测力，瓶颈名单不得用于排期"
elif all(results[k]["gain_ok"] for k in E.BLOCK_MODES):
    ndiff = len(set(tuple(results[k]["blocked_nodes"]) for k in E.BLOCK_MODES))
    concl = "三变体均达标，但本窗口区分度不足（口径判定组合数=%d）" % ndiff
else:
    good = [k for k in E.BLOCK_MODES if results[k]["gain_ok"]]
    concl = "旧口径需替换为 %s（差异来自部分上游阻塞时下游仍可并行推进）" % ",".join(good)
results["_conclusion_rule"] = concl
json.dump(results, open(os.path.join(HERE, "result3.json"), "w", encoding="utf-8"),
          ensure_ascii=False, indent=1)
print("\n   结论口径（按 PREREG §4 自动落）：%s" % concl)
wrong_any = [d for d in detail if d["mode"] == "any" and d["wrong"]]
print("   V1(any) 判错 %d 个：%s" % (len(wrong_any), ", ".join(
    "%s(实质%d/sim%d)" % (d["repo"], d["substantive"], d["sim"]) for d in wrong_any[:8])))
