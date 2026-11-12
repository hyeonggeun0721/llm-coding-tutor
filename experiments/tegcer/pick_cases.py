import sys, csv, re, json, collections
csv.field_size_limit(10**9)
rows = list(csv.DictReader(open(sys.argv[1], newline="", encoding="utf-8", errors="replace")))
LINE_RE = re.compile(r"^[^\n:]*:(\d+):(\d+): error: (.*)$", re.M)
counts = collections.Counter(r["errSet_diffs"] for r in rows)
picked, seen_msgs = [], collections.Counter()
for cls, n in counts.most_common(60):
    best = None
    for r in rows:
        if r["errSet_diffs"] != cls: continue
        src = r["sourceText"].replace("\r", "")
        if not src.isascii() or not (8 <= src.count("\n") + 1 <= 22) or len(src) > 520: continue
        errs = LINE_RE.findall(r["errorClang"])
        if len(errs) != 1: continue
        try: ln = int(r["lineNums_Text"])
        except ValueError: continue
        if int(errs[0][0]) != ln: continue
        if "main" not in src or "\t\t\t\t" in src: continue
        cand = (len(src), r, errs[0], ln, src)
        if best is None or abs(len(src) - 330) < abs(best[0] - 330): best = cand
    if best is None: continue
    _, r, err, ln, src = best
    msg = err[2]
    key = re.sub(r"'[^']*'", "ID", msg)
    if seen_msgs[key] >= 2: continue
    seen_msgs[key] += 1
    lines = src.split("\n")
    picked.append({"cls": cls.replace("\n", " "), "n": n, "line_no": ln, "msg": msg, "code": src,
                   "buggy_line": lines[ln - 1], "buggy_tok": r["sourceLineText"].strip(), "fixed_tok": r["targetLineText"].strip()})
    if len(picked) == 21: break
json.dump(picked, open("tegcer_cases_raw.json", "w"), indent=1)
for i, p in enumerate(picked, 1):
    print(f"T{i:02d} [{p['n']}] {p['cls']!r} | L{p['line_no']} | {p['msg']}")
    print(f"     bug: {p['buggy_tok']}\n     fix: {p['fixed_tok']}")
