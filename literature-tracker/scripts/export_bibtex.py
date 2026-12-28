#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""BibTeX 双向转换：文献库 JSONL ⇄ .bib，打通 Zotero/EndNote/论文写作工作流。

仅依赖标准库。用法：
  python3 export_bibtex.py export --input reading_list.jsonl --output refs.bib
  python3 export_bibtex.py import --input refs.bib --output imported.jsonl

退出码：0 = 成功；1 = 输入错误。
"""
import argparse
import json
import re
import sys


def norm_authors(value):
    if isinstance(value, list):
        parts = [str(v).strip() for v in value if str(v).strip()]
    else:
        parts = [p.strip() for p in re.split(r";|\band\b", str(value or "")) if p.strip()]
    return parts


def make_citekey(rec, used):
    authors = norm_authors(rec.get("authors"))
    if authors:
        first = authors[0]
        # 兼容 "Last, First" 与 "First Last" 两种写法，取姓
        last_name = first.split(",")[0] if "," in first else first.split()[-1]
        last = re.sub(r"\W+", "", last_name.lower()) or "anon"
    else:
        last = "anon"
    year = (rec.get("published_date") or "")[:4] or str(rec.get("year") or "nd")
    word = re.sub(r"\W+", "", (rec.get("title") or "untitled").split()[0].lower())
    key = "%s%s%s" % (last, year, word)
    base, i = key, 1
    while key in used:
        key = "%s%s" % (base, chr(96 + i))  # keya, keyb ...
        i += 1
    used.add(key)
    return key


def bib_escape(text):
    return str(text or "").replace("&", r"\&").replace("%", r"\%")


def to_bibtex(records):
    used, entries = set(), []
    for r in records:
        key = make_citekey(r, used)
        fields = []
        authors = norm_authors(r.get("authors"))
        if authors:
            fields.append(("author", " and ".join(authors)))
        fields.append(("title", r.get("title", "")))
        journal = r.get("journal") or ""
        if journal and "arxiv" not in journal.lower():
            fields.append(("journal", journal))
        year = (r.get("published_date") or "")[:4] or r.get("year")
        if year:
            fields.append(("year", str(year)))
        if r.get("doi"):
            fields.append(("doi", r["doi"]))
        if r.get("url"):
            fields.append(("url", r["url"]))
        body = ",\n".join("  %s = {%s}" % (k, bib_escape(v)) for k, v in fields if v)
        entries.append("@article{%s,\n%s\n}" % (key, body))
    return "\n\n".join(entries) + "\n"


def split_bib_entries(text):
    """按 @ 切分条目，用花括号配平，容忍注释与空行。"""
    entries, depth, buf, start = [], 0, [], False
    for ch in text:
        if ch == "@" and depth == 0:
            if buf:
                buf = []
            start, buf = True, ["@"]
            continue
        if not start:
            continue
        buf.append(ch)
        if ch == "{":
            depth += 1
        elif ch == "}":
            depth -= 1
            if depth == 0:
                entries.append("".join(buf))
                start = False
    return entries


def parse_bib_entry(entry):
    m = re.match(r"@\w+\s*\{\s*[^,]+,(.*)\}\s*$", entry, re.S)
    if not m:
        return None
    body, fields = m.group(1), {}
    # 字段切分：key = {value} 或 key = "value"，花括号配平
    for fm in re.finditer(r'(\w+)\s*=\s*[\{\"]', body):
        key = fm.group(1).lower()
        i = fm.end() - 1
        if body[i] == "{":
            depth, j = 1, i + 1
            while j < len(body) and depth:
                if body[j] == "{":
                    depth += 1
                elif body[j] == "}":
                    depth -= 1
                j += 1
            value = body[i + 1:j - 1]
        else:
            j = body.find('"', i + 1)
            value = body[i + 1:j] if j != -1 else ""
        fields[key] = re.sub(r"\s+", " ", value).replace(r"\&", "&").replace(r"\%", "%").strip()
    return fields


def from_bibtex(text):
    records = []
    for entry in split_bib_entries(text):
        f = parse_bib_entry(entry)
        if not f or not f.get("title"):
            continue
        records.append({
            "title": f.get("title", ""),
            "authors": "; ".join(a.strip() for a in f.get("author", "").split(" and ") if a.strip()),
            "journal": f.get("journal", f.get("booktitle", "")),
            "published_date": ("%s-01-01" % f["year"]) if f.get("year", "").isdigit() else "",
            "doi": f.get("doi", ""),
            "url": f.get("url", ""),
            "abstract": f.get("abstract", ""),
            "cited_by_count": 0,
            "source": "bibtex",
            "matched_query": "",
        })
    return records


def main():
    ap = argparse.ArgumentParser(description="文献库 JSONL ⇄ BibTeX 转换")
    ap.add_argument("mode", choices=["export", "import"], help="export: JSONL→.bib；import: .bib→JSONL")
    ap.add_argument("--input", required=True)
    ap.add_argument("--output", required=True)
    args = ap.parse_args()

    try:
        with open(args.input, "r", encoding="utf-8") as f:
            text = f.read()
    except Exception as e:
        print("输入读取失败: %s" % e, file=sys.stderr)
        return 1

    if args.mode == "export":
        records = [json.loads(l) for l in text.splitlines() if l.strip()]
        if not records:
            print("输入为空", file=sys.stderr)
            return 1
        out = to_bibtex(records)
        note = "已导出 %d 条 → %s" % (len(records), args.output)
    else:
        records = from_bibtex(text)
        if not records:
            print("未解析到任何 BibTeX 条目", file=sys.stderr)
            return 1
        out = "\n".join(json.dumps(r, ensure_ascii=False) for r in records) + "\n"
        note = "已导入 %d 条 → %s" % (len(records), args.output)

    try:
        with open(args.output, "w", encoding="utf-8") as f:
            f.write(out)
    except Exception as e:
        print("输出写入失败: %s" % e, file=sys.stderr)
        return 1
    print(note)
    return 0


if __name__ == "__main__":
    sys.exit(main())
