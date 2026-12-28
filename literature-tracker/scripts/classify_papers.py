#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""文献主题分类：按 topics.json 的中英文关键词表做确定性匹配。

用法：
  python3 classify_papers.py --input new.jsonl --topics topics.json --output classified.jsonl
  python3 classify_papers.py --input new.jsonl --topics topics.json --require-match --output classified.jsonl

退出码：0 = 成功；1 = 输入错误。
"""
import argparse
import json
import sys
from collections import Counter


def load_jsonl(path):
    records = []
    with open(path, "r", encoding="utf-8") as f:
        for i, line in enumerate(f, 1):
            line = line.strip()
            if not line:
                continue
            try:
                records.append(json.loads(line))
            except json.JSONDecodeError as e:
                print("第 %d 行 JSON 解析失败: %s" % (i, e), file=sys.stderr)
                return None
    return records


def main():
    ap = argparse.ArgumentParser(description="文献关键词主题分类")
    ap.add_argument("--input", required=True, help="输入 JSONL")
    ap.add_argument("--output", required=True, help="输出 JSONL")
    ap.add_argument("--topics", required=True, help="topics.json 主题词表")
    ap.add_argument("--require-match", action="store_true", help="只保留至少匹配一个主题的条目")
    ap.add_argument("--score", action="store_true", help="附加确定性相关性打分 relevance_score 并按分数降序输出")
    args = ap.parse_args()

    try:
        with open(args.topics, "r", encoding="utf-8") as f:
            topics = json.load(f)
    except Exception as e:
        print("topics 文件读取失败: %s" % e, file=sys.stderr)
        return 1

    records = load_jsonl(args.input)
    if records is None:
        return 1

    tier_pts = {"A+": 5, "A": 4, "B+": 3, "B": 2, "WP": 1}

    def relevance(r, title_text, abs_text, matched):
        """确定性相关性预打分：主题词命中 + 期刊层级 + 被引量，供智能体优先复核高分条目。"""
        hits = 0
        for tid in matched:
            for kw in topics[tid].get("keywords_en", []) + topics[tid].get("keywords_cn", []):
                kw = kw.lower()
                hits += 2 * title_text.count(kw) + abs_text.count(kw)
        cites = r.get("cited_by_count") or 0
        try:
            cite_pts = min(5, int(cites) // 10)
        except (TypeError, ValueError):
            cite_pts = 0
        return hits + tier_pts.get(r.get("journal_tier", ""), 0) + cite_pts

    kept, dropped, counts = [], 0, Counter()
    for r in records:
        title_text = str(r.get("title") or "").lower()
        abs_text = str(r.get("abstract") or "").lower()
        text = "%s %s" % (title_text, abs_text)
        matched = []
        for tid, info in topics.items():
            kws = info.get("keywords_en", []) + info.get("keywords_cn", [])
            if any(kw.lower() in text for kw in kws):
                matched.append(tid)
        if args.require_match and not matched:
            dropped += 1
            continue
        r["topics"] = matched
        r["topic_names"] = [topics[t].get("name_cn", t) for t in matched]
        if args.score:
            r["relevance_score"] = relevance(r, title_text, abs_text, matched)
        for t in matched:
            counts[t] += 1
        kept.append(r)

    if args.score:
        kept.sort(key=lambda r: -r["relevance_score"])

    with open(args.output, "w", encoding="utf-8") as f:
        for r in kept:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")

    print("保留 %d 条，过滤 %d 条" % (len(kept), dropped), file=sys.stderr)
    for tid, n in counts.most_common():
        print("  %s (%s): %d" % (tid, topics.get(tid, {}).get("name_cn", tid), n), file=sys.stderr)
    return 0


if __name__ == "__main__":
    sys.exit(main())
