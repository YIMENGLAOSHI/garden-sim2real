"""commits_window.py — 取映射仓在窗口内的非 ci: 提交数（先看有没有方差，再设计检验）。

只统计，不判定。产物 commits_window.json 供后续预注册实验当观测列。
"""
from __future__ import annotations

import json
import os
import subprocess
import sys
import time
import urllib.request

SIM = r"D:\github-music\garden-simulator"
HERE = os.path.dirname(os.path.abspath(__file__))
SINCE = os.environ.get("GARDEN_SINCE", "2026-12-11T00:00:00Z")
UNTIL = os.environ.get("GARDEN_UNTIL", "2026-12-25T23:59:59Z")


def token():
    p = subprocess.run(["git", "credential", "fill"],
                       input="protocol=https\nhost=github.com\n\n",
                       capture_output=True, text=True)
    for l in (p.stdout or "").splitlines():
        if l.startswith("password="):
            return l.split("=", 1)[1]
    raise RuntimeError("无 GitHub 凭据")


def owner():
    env = os.environ.get("GITHUB_REPOSITORY_OWNER")
    if env:
        return env
    p = subprocess.run(["git", "-C", SIM, "remote", "get-url", "origin"],
                       capture_output=True, text=True)
    return (p.stdout or "").strip().split("github.com")[-1].strip("/").split("/")[0]


OWNER = None
API = "https://api.github.com"


def gh(path, tok):
    req = urllib.request.Request(API + path, headers={
        "Authorization": "Bearer " + tok, "Accept": "application/vnd.github+json"})
    for k in range(6):
        try:
            return json.loads(urllib.request.urlopen(req, timeout=90).read().decode("utf-8"))
        except urllib.error.HTTPError as e:
            if e.code == 403:
                time.sleep(5 + 5 * k)
                continue
            if e.code == 404:
                return None
            raise
        except Exception:
            time.sleep(2 + 2 * k)
    raise RuntimeError("API 失败: " + path)


def main():
    global OWNER
    tok = token()
    OWNER = owner()
    m = json.load(open(os.path.join(HERE, "map.json"), encoding="utf-8"))["mapped"]
    rows = {}
    for nid, repo in sorted(m.items()):
        w_total = w_ci = w_code = 0
        before = 0
        page = 1
        while page <= 3:
            cs = gh("/repos/%s/%s/commits?per_page=100&page=%d&until=%s"
                    % (OWNER, repo, page, UNTIL), tok)
            if not isinstance(cs, list) or not cs:
                break
            for c in cs:
                d = c["commit"]["committer"]["date"]
                msg = (c["commit"].get("message") or "").splitlines()[0]
                is_ci = msg.startswith("ci:")
                if d >= SINCE and d <= UNTIL:
                    w_total += 1
                    if is_ci:
                        w_ci += 1
                    else:
                        w_code += 1
                elif d < SINCE:
                    before += 1
            if len(cs) < 100:
                break
            page += 1
        rows[repo] = {"node": nid, "window_total": w_total, "window_ci": w_ci,
                      "window_substantive": w_code, "before_snapshot": before,
                      "sha_probe": c.get("sha") if cs else None}
        time.sleep(0.1)

    json.dump({"since": SINCE, "until": UNTIL, "owner": OWNER,
               "counts": rows},
              open(os.path.join(HERE, "commits_window.json"), "w", encoding="utf-8"),
              ensure_ascii=False, indent=1)
    v = sorted(r["window_substantive"] for r in rows.values())
    print("   仓库 = %d ｜ 窗口内实质提交分布 = %s" % (len(v), v))
    print("   min=%d  中位=%d  max=%d  为 0 的仓 = %d" % (
        v[0], v[len(v) // 2], v[-1], sum(1 for x in v if x == 0)))
    print("   其中判被卡 7 仓的实质提交：")
    blocked = json.load(open(os.path.join(SIM, "data", "graph.json"), encoding="utf-8"))
    for repo, r in sorted(rows.items()):
        if r["node"] in ("G1", "G2", "G3", "G4", "H2", "N2", "J1"):
            print("     %-24s %3d 条（窗口总计 %d，其中 ci: %d）" % (
                repo, r["window_substantive"], r["window_total"], r["window_ci"]))


if __name__ == "__main__":
    main()
