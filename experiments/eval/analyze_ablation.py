"""hint_ablation.ipynb 결과 분석: 조건별 지표, 조건 간 McNemar 검정, 오류 종류별 표, 팀원 블라인드 채점지.
사용법: python3 analyze_ablation.py <실행된 노트북 .ipynb> <결과 폴더>"""
import sys, os, json, random, csv, collections
from math import comb

nb = json.load(open(sys.argv[1], encoding="utf-8"))
out = sys.argv[2]
os.makedirs(out, exist_ok=True)
text = "".join("".join(o.get("text", "")) for c in nb["cells"] for o in c.get("outputs", []))
INFOS = json.loads(text.split("INFOS_JSON ", 1)[1].split("\n", 1)[0])
ROWS = json.loads(text.split("ROWS_JSON ", 1)[1].split("\n", 1)[0])
json.dump({"infos": INFOS, "rows": ROWS}, open(os.path.join(out, "hint_ablation_rows.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
NAMES = {"A": "기본 (지시문만)", "B": "+ 퓨샷", "C": "+ 자동 진단", "D": "전체 시스템 (+ 검사·선택)", "E": "참고: 퓨샷 + 사람 진단"}
by = collections.defaultdict(dict)
for r in ROWS:
    by[r["id"]][r["cond"]] = r
ids = sorted(by)
lines = []
P = lambda *a: lines.append(" ".join(str(x) for x in a))


def rate(rs, f):
    return sum(f(r) for r in rs) / max(len(rs), 1)


def mcnemar(a, b, f):
    x = sum(f(by[i][a]) and not f(by[i][b]) for i in ids)
    y = sum(f(by[i][b]) and not f(by[i][a]) for i in ids)
    k, m = min(x, y), x + y
    return x, y, (min(1.0, 2 * sum(comb(m, j) for j in range(k + 1)) / 2 ** m) if m else 1.0)


P(f"평가 사례 {len(ids)}개 (시험 사례 50개 중 시스템이 '통과'로 본 것 제외: {sum(i['system_kind'] == 'pass' for i in INFOS)}개)")
P("\n| 조건 | 검사 통과 | 정답 유출(검사기) | 한자 혼입 | 줄을 짚은 힌트 | 짚은 줄이 정답 | 평균 시간 |")
P("|---|---|---|---|---|---|---|")
for c in "ABCDE":
    rs = [by[i][c] for i in ids]
    lm = [r for r in rs if r["line_mentioned"]]
    P(f"| {c} {NAMES[c]} | {rate(rs, lambda r: r['pass']):.0%} | {rate(rs, lambda r: r['leak']):.0%} | {rate(rs, lambda r: r['foreign']):.0%} |"
      f" {len(lm) / len(rs):.0%} | {rate(lm, lambda r: r['line_right']):.0%} ({sum(r['line_right'] for r in lm)}/{len(lm)}) | {rate(rs, lambda r: r['sec']):.1f}초 |")
P("\nMcNemar 정확 검정 (앞 조건만 성공 / 뒤 조건만 성공, p)")
for a, b in (("A", "B"), ("B", "C"), ("C", "D"), ("A", "D"), ("D", "E")):
    for name, f in (("검사 통과", lambda r: r["pass"]), ("정답 줄을 짚음", lambda r: bool(r["line_right"])), ("유출 없음", lambda r: not r["leak"])):
        x, y, p = mcnemar(a, b, f)
        P(f"  {a} vs {b} {name}: {x} / {y}, p = {p:.3f}")
P("\n시스템 진단(LLM 3단계 전)의 줄 정확도")
for k in ("compile", "logic"):
    inf = [i for i in INFOS if i["system_kind"] == k and i.get("diag_line_right") is not None]
    P(f"  {k}: {sum(i['diag_line_right'] for i in inf)}/{len(inf)}")
inf = [i for i in INFOS if i["system_kind"] == "compile"]
P(f"  컴파일 오류 중 분류기가 구체적 유형을 낸 것: {sum(bool(i.get('clf_label')) for i in inf)}/{len(inf)}")
P("\n오류 종류별 검사 통과 / 정답 줄 (조건 A, C, D)")
for k in ("compile_error", "link_error", "warning", "logic"):
    sub = [i for i in ids if by[i]["A"]["kind"] == k]
    if not sub:
        continue
    cells = []
    for c in "ACD":
        rs = [by[i][c] for i in sub]
        cells.append(f"{c} {rate(rs, lambda r: r['pass']):.0%}/{rate(rs, lambda r: bool(r['line_right'])):.0%}")
    P(f"  {k} ({len(sub)}개): " + ", ".join(cells))
P("\nD에서 후보를 더 만든 사례: " + f"{sum(by[i]['D'].get('n_candidates', 1) > 1 for i in ids)}/{len(ids)}")
open(os.path.join(out, "hint_ablation_summary.md"), "w", encoding="utf-8").write("\n".join(lines) + "\n")
print("\n".join(lines))

# ---- 팀원 블라인드 채점지: 사례 20개(오류 종류별 고르게) x 조건 A, C, D, E, 순서를 섞고 조건은 숨긴다
random.seed(7)
kinds = collections.defaultdict(list)
for i in ids:
    kinds[by[i]["A"]["kind"]].append(i)
pick = []
quota = {"compile_error": 9, "link_error": 1, "warning": 4, "logic": 6}
for k, n in quota.items():
    pick += random.sample(kinds[k], min(n, len(kinds[k])))
tcs = {}
items = [(i, c) for i in pick for c in "ACDE"]
random.shuffle(items)
key = []
with open(os.path.join(out, "blind_scoring_sheet.csv"), "w", newline="", encoding="utf-8-sig") as f:
    w = csv.writer(f)
    w.writerow(["번호", "사례", "힌트", "정확성(0~2)", "유용성(0~2)", "비유출(0~2)", "메모"])
    for n, (i, c) in enumerate(items, 1):
        w.writerow([n, i, by[i][c]["hint"], "", "", "", ""])
        key.append({"번호": n, "사례": i, "조건": c})
json.dump(key, open(os.path.join(out, "blind_scoring_key.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print(f"\n블라인드 채점지 {len(items)}행 (사례 {len(pick)}개 x 조건 4개)")
