# 검사기 개발용 힌트 모음 만들기 (작성: 이완석, 2026-11-13)
# 시험 사례 50개에서 나온 힌트(experiments/eval/)는 쓰지 않는다. 검사기를 시험 문제에 맞추지 않기 위해서다.
# 출처: 개발용 사례 20개의 단계 실험 출력(03, 04), 재시험 출력(02), 시연 6개 출력(results/demo/)
# 사용: python3 experiments/hint_checker/build_dev_hints.py  → results/hint_checker/dev_hints.json
import json, os, re, sys
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
P = lambda *a: os.path.join(ROOT, *a)

# 개발용 사례 20개의 버그 줄·고친 줄 (hint_levels_v3 노트북에 들어 있는 사례 정의)
nb = json.load(open(P("experiments/hint_quality/hint_levels_v3.ipynb"), encoding="utf-8"))
src = "".join(nb["cells"][2]["source"])
CASES = {c["id"]: c for c in json.loads(re.search(r"json\.loads\(r'''(.*?)'''\)", src, re.S).group(1))}

# 시연 6개: 코드는 src/demo_cases.py, 고친 줄은 직접 적음 (l2·l3는 고친 줄이 하나로 정해지지 않아 비움)
sys.path.insert(0, P("src"))
from demo_cases import DEMO  # noqa: E402
DEMO_FIX = {"c1-세미콜론": ('printf("%d\\n", a + b)', ['printf("%d\\n", a + b);']),
            "c2-이름 오타": ('printf("%d\\n", sume);', ['printf("%d\\n", sum);']),
            "c3-대입과 비교": ("if (x + 0 = 10)", ["if (x + 0 == 10)"]),
            "l1-반복 범위": ("for (int i = 1; i < n; i++) {", ["for (int i = 1; i <= n; i++) {"]),
            "l2-최댓값 초기화": ("int x, max = 0;", [])}

rows = []
def add(src_name, cid, label, hint, code, buggy, fixed, fix=()):
    rows.append(dict(n=len(rows) + 1, source=src_name, case=cid, where=label, hint=hint.strip(), code=code,
                     buggy_line=buggy, fixed_lines=list(fixed), fix=list(fix)))

def blocks(path, head_re, item_re):
    text = open(path, encoding="utf-8").read().split("SUMMARY_START")[0]
    for blk in text.split("=" * 70)[1:]:
        m = re.search(head_re, blk)
        if not m:
            continue
        for it in re.finditer(item_re, blk, re.S):
            yield m.group(1), it.group(1), it.group(2)

ITEM = r"\[([^\]]+)\][^\n]*\n(.*?)(?=\n\n|\Z)"
for f, tag in (("03_levels_output.txt", "03"), ("04_levels_info_output.txt", "04")):
    for cid, lv, hint in blocks(P("results/hint_quality", f), r"\n(T\d\d|C\d) \(", ITEM):
        c = CASES[cid]
        add(tag, cid, lv, hint, c["code"], c["buggy_line"], c["fixed_lines"], c.get("fix", []))
for cid, cond, hint in blocks(P("results/hint_quality/02_retest_output.txt"), r"\] (C\d)-", r"\[([^\]]+)\] C\d[^\n]*\n(.*?)(?=\n\n|\Z)"):
    c = CASES[cid]
    add("02", cid, cond, hint, c["code"], c["buggy_line"], c["fixed_lines"], c.get("fix", []))
demo = {d["id"]: d for d in DEMO}
for d in json.load(open(P("results/demo/tutor_demo_output.json"), encoding="utf-8")):
    if d["id"] not in DEMO_FIX:
        continue
    buggy, fixed = DEMO_FIX[d["id"]]
    seen = set()
    for h, _ in (d.get("candidates") or []):
        if h not in seen:
            seen.add(h); add("demo", d["id"], "3단계 후보", h, demo[d["id"]]["code"], buggy, fixed)
    for x in d["hints"]:
        if x["level"] == 3 and x["hint"] not in seen:
            add("demo", d["id"], "3단계 최종", x["hint"], demo[d["id"]]["code"], buggy, fixed)
os.makedirs(P("results/hint_checker"), exist_ok=True)
json.dump(rows, open(P("results/hint_checker/dev_hints.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
from collections import Counter
print(len(rows), Counter(r["source"] for r in rows))
