# -*- coding: utf-8 -*-
"""sim-to-real 差距量化（K3 · 文档第 5 篇的准入判据）。

输入：条件配对的仿真值/真机值 CSV（列：condition, sim, real）。
输出：bias（平均差）、RMSE、nRMSE（按真机值域归一）、最大差距，以及对照
预注册阈值的五态判定。数字来自输入文件，工具不生成任何数据。

规则：差距必须在**留出的、未参与标定的条件**上单独报告——只报告标定点上的
差距等于没有量化差距。
"""
import argparse
import math
import csv
import json
import sys


def gap_metrics(pairs):
    n = len(pairs)
    diffs = [p["sim"] - p["real"] for p in pairs]
    bias = sum(diffs) / n
    rmse = math.sqrt(sum(d * d for d in diffs) / n)
    reals = [p["real"] for p in pairs]
    span = max(reals) - min(reals)
    nrmse = rmse / span if span else None
    return {"n": n, "bias": round(bias, 9), "rmse": round(rmse, 9),
            "nrmse": round(nrmse, 6) if nrmse is not None else None,
            "max_abs_gap": round(max(abs(d) for d in diffs), 9)}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--pairs", required=True, help="CSV 列：condition,sim,real")
    ap.add_argument("--threshold", type=float, default=None, help="预注册的 RMSE 阈值")
    a = ap.parse_args()
    pairs = []
    for r in csv.DictReader(open(a.pairs, encoding="utf-8-sig")):
        pairs.append({"condition": r["condition"], "sim": float(r["sim"]),
                      "real": float(r["real"])})
    if len(pairs) < 5:
        sys.exit("配对数 <5：拒绝给出结论，不伪造结果")
    m = gap_metrics(pairs)
    m["pairs_file"] = a.pairs
    if a.threshold is not None:
        # 零方差保护（2026-12-25 实验1 教训）：real 恒定时 RMSE 只反映流行率，
        # 判据会被平凡正确骗过（7/30 误判仍报"通过"）。此时一律拒绝出 verdict。
        m["threshold"] = a.threshold
        if m["nrmse"] is None:
            m["verdict"] = "无效（real 零方差，判据不可用）"
        else:
            m["verdict"] = "通过" if m["rmse"] <= a.threshold else "未通过"
    print(json.dumps(m, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
