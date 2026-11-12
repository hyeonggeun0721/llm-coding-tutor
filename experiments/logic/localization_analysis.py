"""결함 위치 찾기 결과 분석: 조건 간 차이 검정(McNemar 정확 검정), 결함 유형별 적중, 설명의 정답 유출 검사.
사용법: python3 localization_analysis.py <C-Pack-IPAs 경로> <loc_cases.json> <loc_rows.json>
loc_rows.json: 노트북이 출력한 [id, 조건, 예측 줄, 답변] 목록"""
import os, re, sys, json, difflib
from collections import defaultdict
from math import comb

root, cases_p, rows_p = sys.argv[1:4]
cases = {c["id"]: c for c in json.load(open(cases_p, encoding="utf-8"))}
rows = json.load(open(rows_p, encoding="utf-8"))
S = os.path.join(root, "semantically_incorrect_submissions")
paths = {}
for dp, dn, fn in os.walk(S):
    if "info.md" in fn:
        paths[os.path.basename(dp)] = dp

R = defaultdict(dict)  # id -> cond -> (line, answer)
for i, cond, line, ans in rows:
    R[i][cond] = (line, ans)
hit = lambda i, c: R[i][c][0] in cases[i]["faulty_lines"] if R[i][c][0] else False
near = lambda i, c: any(abs(R[i][c][0] - l) <= 1 for l in cases[i]["faulty_lines"]) if R[i][c][0] else False
ids = sorted(R)
n = len(ids)


def mcnemar(a, b):
    """양측 정확 검정 p값과 (a만 맞음, b만 맞음)"""
    x = sum(hit(i, a) and not hit(i, b) for i in ids)
    y = sum(hit(i, b) and not hit(i, a) for i in ids)
    k, m = min(x, y), x + y
    p = min(1.0, 2 * sum(comb(m, j) for j in range(k + 1)) / 2 ** m) if m else 1.0
    return x, y, p


print(f"사례 {n}개")
for c in "ABC":
    print(f"조건 {c}: 적중 {sum(hit(i, c) for i in ids) / n:.1%}, ±1줄 {sum(near(i, c) for i in ids) / n:.1%}")
for a, b in (("A", "B"), ("B", "C"), ("A", "C")):
    x, y, p = mcnemar(a, b)
    print(f"McNemar {a} vs {b}: {a}만 맞음 {x}, {b}만 맞음 {y}, p = {p:.4f}")

print("\n결함 유형별 적중 (조건 C, 사례 5개 이상인 유형, 한 사례가 여러 유형에 들어갈 수 있음)")
by_t = defaultdict(list)
for i in ids:
    for t in set(cases[i]["fault_types"]):
        by_t[t].append(i)
for t, L in sorted(by_t.items(), key=lambda kv: -len(kv[1])):
    if len(L) >= 5:
        print(f"  {t}: {len(L)}개, A {sum(hit(i, 'A') for i in L) / len(L):.0%} / B {sum(hit(i, 'B') for i in L) / len(L):.0%} / C {sum(hit(i, 'C') for i in L) / len(L):.0%}")

# ---- 설명에 고친 코드가 드러나는지: 학생 코드와 사람이 고친 코드(_fixed.c)를 비교해 새로 들어간 토큰을 구한다 ----
C_TOKEN = re.compile(r"[A-Za-z_]\w*|\d+\.\d+|\d+|==|<=|>=|!=|&&|\|\||\+\+|--|[^\s\w]", re.ASCII)
DIRECTIVE = re.compile(r"바꾸|바꿔|바꿉|수정|추가|넣어|넣으|붙이|붙여|고치|고쳐|써야|쓰세요|사용해야|사용하세요|변경|대신|교체|해야")
sq = lambda s: re.sub(r"\s+", "", s)
leak = defaultdict(list)
for i in ids:
    dp = paths[i]
    fx = [f for f in os.listdir(dp) if f.endswith("_fixed.c")]
    if not fx:
        continue
    bug = cases[i]["code"].split("\n")
    fixed = open(os.path.join(dp, fx[0]), errors="replace").read().rstrip("\n").split("\n")
    added_lines, added_tok = [], set()
    for op, i1, i2, j1, j2 in difflib.SequenceMatcher(None, bug, fixed, autojunk=False).get_opcodes():
        if op in ("insert", "replace"):
            added_lines += [sq(l) for l in fixed[j1:j2] if len(sq(l)) >= 6]
            b, f = C_TOKEN.findall(" ".join(bug[i1:i2])), C_TOKEN.findall(" ".join(fixed[j1:j2]))
            for o, a1, a2, b1, b2 in difflib.SequenceMatcher(None, b, f, autojunk=False).get_opcodes():
                if o in ("insert", "replace"):
                    added_tok.update(t for t in f[b1:b2] if len(t) >= 1)
    for c in "ABC":
        ans = R[i][c][1]
        expl = ans.split("설명", 1)[-1]
        flat = sq(expl)
        why = None
        if "```" in ans:
            why = "코드블록"
        elif any(l in flat for l in added_lines):
            why = "고친 줄 그대로"
        else:
            for s in re.split(r"(?<=[.?!])\s+|\n+", expl):
                toks = set(C_TOKEN.findall(s)) - set(C_TOKEN.findall(cases[i]["code"]))
                if DIRECTIVE.search(s) and toks & added_tok:
                    why = "고칠 토큰 지시"
                    break
        leak[c].append((i, why))
print("\n설명의 정답 유출 (사람이 고친 코드 기준; 학생 코드에 이미 있는 토큰은 세지 않음)")
for c in "ABC":
    L = leak[c]
    bad = [x for x in L if x[1]]
    kinds = defaultdict(int)
    for _, w in bad:
        kinds[w] += 1
    print(f"  조건 {c}: {len(bad)}/{len(L)} ({len(bad) / max(len(L), 1):.1%}) {dict(kinds)}")
print("\n조건 C 유출 예 3개")
for i, w in [x for x in leak["C"] if x[1]][:3]:
    print(f"  [{i}] {w}: {R[i]['C'][1][:200]!r}")
print("\n조건 C 적중 예 2개 / 빗나간 예 2개")
for i in [i for i in ids if hit(i, "C")][:2] + [i for i in ids if not hit(i, "C")][:2]:
    print(f"  [{i}] 결함 줄 {cases[i]['faulty_lines']} 유형 {cases[i]['fault_types']} -> {R[i]['C'][1][:220]!r}")
