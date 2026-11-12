import sys, csv, collections, re
csv.field_size_limit(10**9)
path = sys.argv[1]
rows = []
with open(path, newline="", encoding="utf-8", errors="replace") as f:
    r = csv.DictReader(f)
    cols = r.fieldnames
    for row in r:
        rows.append(row)
print("columns:", cols)
print("rows:", len(rows))
ex = rows[0]
for k in cols:
    v = ex[k]
    print(f"--- {k}: {v[:200]!r}" if k not in ("sourceText", "targetText") else f"--- {k}: ({len(v)} chars, {v.count(chr(10))+1} lines)")
lens = sorted(r["sourceText"].count("\n") + 1 for r in rows)
print("source lines: median", lens[len(lens)//2], "p90", lens[int(len(lens)*.9)], "max", lens[-1])
for col in ("ErrSet", "errSet_diffs"):
    c = collections.Counter(r[col] for r in rows)
    n = len(rows)
    print(f"\n== {col}: {len(c)} classes")
    for th in (1, 5, 10, 30, 50, 100):
        print(f"  classes with >= {th} examples: {sum(1 for v in c.values() if v >= th)}")
    cum = 0
    marks = {10, 20, 30, 40, 50, 75, 100, 150, 212}
    for i, (k, v) in enumerate(c.most_common(), 1):
        cum += v
        if i in marks:
            print(f"  top {i:3d} classes cover {cum / n:.1%} (smallest of them has {v})")
    print("  top 12:")
    for k, v in c.most_common(12):
        print(f"    {v:5d}  {k[:90]!r}")
# errSet -> messages
ids = {}
with open(sys.argv[2], newline="", encoding="utf-8") as f:
    for row in csv.DictReader(f):
        ids[row["index"]] = row["error_message"]
c = collections.Counter(r["ErrSet"] for r in rows)
print("\n== ErrSet top 25 with clang message")
cum = 0
for k, v in c.most_common(25):
    cum += v
    names = " + ".join(ids.get(x.strip(), "?") for x in re.split(r"[;, ]+", k.strip("[]() ")) if x.strip())
    print(f"  {v:5d} {cum/len(rows):6.1%}  E{k}: {names[:110]}")
multi = sum(1 for r in rows if len([x for x in re.split(r"[;, ]+", r["ErrSet"].strip("[]() ")) if x.strip()]) > 1)
print("rows with more than one error in ErrSet:", multi, f"{multi/len(rows):.1%}")
