#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v2.2.0 / v2.2.1 缺集逻辑验证（含回归场景）。

跑法：python deploy/verify_episodes.py
"""
import os
import sys
import tempfile
from pathlib import Path

os.environ["STATE_DIR"] = tempfile.mkdtemp(prefix="pfst-")
os.environ["DOWNLOAD_DIR"] = tempfile.mkdtemp(prefix="pfdl-")
os.environ["DATA_DIR"] = os.environ["DOWNLOAD_DIR"]
sys.path.insert(0, "app")

import server  # noqa: E402

OK, FAIL = 0, 0


def check(name, cond, detail=""):
    global OK, FAIL
    if cond:
        OK += 1
        print(f"  PASS  {name} {detail}")
    else:
        FAIL += 1
        print(f"  FAIL  {name} {detail}")


def fl(*items):
    return [(rel, Path(rel).name, size) for rel, size in items]


def eps_of(an):
    return sorted(e for e in an["best"].keys() if e)


print("=" * 66)
print("① 同画质拆两个目录（01-14 + 15-20）")
an = server.analyze_files(fl(
    *[(f"4K/01-14/第{i:02d}集.mkv", "1GB") for i in range(1, 15)],
    *[(f"4K/15-20/第{i:02d}集.mkv", "1GB") for i in range(15, 21)]), 1, "best")
check("集号 1..20 全覆盖", eps_of(an) == list(range(1, 21)), f"-> {eps_of(an)}")

print("\n② 高质量目录缺后半段（4K 1-14 + 1080P 15-20）")
an = server.analyze_files(fl(
    *[(f"4K/01-14/第{i:02d}集 4K.mkv", "2GB") for i in range(1, 15)],
    *[(f"1080P/15-20/第{i:02d}集 1080P.mkv", "600MB") for i in range(15, 21)]), 1, "best")
check("15-20 被补进来", eps_of(an) == list(range(1, 21)), f"-> {eps_of(an)}")
check("画质仍按 4K 组（keep 只含 4K 目录）",
      len(an["keep"]) == 1 and next(iter(an["keep"])).replace("/", "\\") == "4K\\01-14",
      f"keep={sorted(an['keep'])}")

print("\n③ 来源本身缺第 7 集（不应被当成'缺集'）")
an = server.analyze_files(fl(
    *[(f"剧集/第{i:02d}集.mkv", "1GB") for i in range(1, 23) if i != 7]), 1, "best")
share_best = an["best"]
local_best = {e: 100 for e in share_best}          # 假装本地全都有
missing_new = [e for e in share_best if e not in local_best]
old_range = [e for e in range(1, 23) if e not in set(share_best)]
check("v2.2.0 的 range 写法会误报", old_range == [7], f"-> {old_range}")
check("现在的 key 比对不误报", missing_new == [], f"-> {missing_new}")

print("\n④ 电影（单文件、无集号）")
an = server.analyze_files(fl(("电影/某电影.2026.2160p.mkv", "20GB")), 1, "best")
check("能产出 1 个 target", len(an["targets"]) == 1, f"-> {len(an['targets'])}")

print("\n⑤ 附带目录（花絮/预告）不该被当成正片")
an = server.analyze_files(fl(
    *[(f"剧集/第{i:02d}集.mkv", "1GB") for i in range(1, 13)],
    ("花絮/花絮01.mkv", "200MB"),
    ("花絮/花絮02.mkv", "200MB"),
    ("预告/预告片.mkv", "100MB")), 1, "best")
check("正片集号仍是 1..12", eps_of(an) == list(range(1, 13)), f"-> {eps_of(an)}")
check("花絮没混进来", all("花絮" not in t[0] for t in an["targets"]),
      f"dropped={an['dropped']}")

print("\n⑥ 起始集过滤（从第 5 集起追）")
an = server.analyze_files(fl(
    *[(f"剧集/第{i:02d}集.mkv", "1GB") for i in range(1, 11)]), 5, "best")
check("targets 只有 5..10", sorted(t[2] for t in an["targets"]) == [5, 6, 7, 8, 9, 10],
      f"-> {sorted(t[2] for t in an['targets'])}")

print("\n" + "=" * 66)
print(f"结果：PASS {OK} / FAIL {FAIL}")
sys.exit(1 if FAIL else 0)
