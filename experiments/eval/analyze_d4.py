"""개선 2 평가: 사례별 퓨샷 D4(hint_ablation_d4_run.ipynb)를 D3 최종·이전 조건들과 v3·v4 두 채점으로 비교한다.
사용법: PYTHONPATH=src:experiments/tegcer:experiments/hint_quality python3 experiments/eval/analyze_d4.py \
        experiments/eval/hint_ablation_d4_run.ipynb results/eval"""
import sys, os, json, collections
from math import comb
import checker_v3, hint_checker

nb = json.load(open(sys.argv[1], encoding="utf-8"))
out = sys.argv[2]
text = "".join("".join(o.get("text", "")) for c in nb["cells"] for o in c.get("outputs", []))
INFOS = json.loads(text.split("INFOS_JSON ", 1)[1].split("\n", 1)[0])
ROWS = json.loads(text.split("ROWS_JSON ", 1)[1].split("\n", 1)[0])
json.dump({"infos": INFOS, "rows": ROWS}, open(os.path.join(out, "hint_ablation_d4_rows.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
tcs = {t["id"]: t for t in json.load(open("results/test_cases/test_cases_v1.json", encoding="utf-8"))["cases"]}


def rows(path, cond=None):
    return [r for r in json.load(open(os.path.join(out, path), encoding="utf-8"))["rows"] if cond is None or r["cond"] == cond]


src = {"B": rows("hint_ablation_rows.json", "B"), "D2": rows("hint_ablation_d2_rows.json"), "D3": rows("hint_ablation_d3v4_rows.json"),
       "D4": ROWS, "E": rows("hint_ablation_rows.json", "E"),
       "GB": [v["GB"] for v in json.load(open(os.path.join(out, "api_compare_rows.json"), encoding="utf-8")).values() if "GB" in v]}
NAMES = {"B": "Qwen 7B + 퓨샷", "D2": "이전 시스템 (D2)", "D3": "개선 1 최종 (숨은 수정 검증 + v4)", "D4": "**개선 1 + 2 (사례별 퓨샷)**",
         "E": "Qwen 7B + 사람 진단 (상한)", "GB": "gpt-oss-120b + 같은 프롬프트"}
S = collections.defaultdict(dict)  # 조건 -> id -> 지표 (모든 조건을 같은 코드로 다시 채점)
for c, rs in src.items():
    for r in rs:
        t = tcs[r["id"]]
        case = {"buggy_line": t["buggy_line"], "fixed_lines": t["fixed_lines"], "fix": []}
        r3 = checker_v3.check_hint(case, r["hint"])
        r4 = hint_checker.check_hint(dict(case, code=t["code"]), r["hint"])
        S[c][r["id"]] = {"pass3": not r3, "leak3": checker_v3.is_leak(r3), "pass4": not r4, "leak4": hint_checker.is_leak(r4),
                         "line": bool(r["line_right"]), "sec": r["sec"], "kind": r["kind"]}
ids = sorted(S["D4"])
L = []
P = L.append
P("# 개선 2: 사례별 퓨샷 (시험 사례 50개)\n")
P("| 조건 | v3 통과 | v3 유출 | v4 통과 | v4 유출 | 정답 줄 | 평균 시간 |")
P("|---|---|---|---|---|---|---|")
for c in NAMES:
    m = [S[c][i] for i in ids]
    P(f"| {NAMES[c]} | {sum(x['pass3'] for x in m)} | {sum(x['leak3'] for x in m)} | {sum(x['pass4'] for x in m)} | {sum(x['leak4'] for x in m)} |"
      f" {sum(x['line'] for x in m)} | {sum(x['sec'] for x in m) / len(m):.1f}초 |")


def mc(a, b, f):
    x = sum(f(S[a][i]) and not f(S[b][i]) for i in ids)
    y = sum(f(S[b][i]) and not f(S[a][i]) for i in ids)
    k, m = min(x, y), x + y
    return f"{x} / {y}, p = {(min(1.0, 2 * sum(comb(m, j) for j in range(k + 1)) / 2 ** m) if m else 1.0):.3f}"


P("\nMcNemar 정확 검정 (앞 조건만 성공 / 뒤 조건만 성공)")
for a, b in (("D3", "D4"), ("D2", "D4"), ("D4", "GB")):
    P(f"- {a} vs {b}: v4 통과 {mc(a, b, lambda r: r['pass4'])} | v4 유출 없음 {mc(a, b, lambda r: not r['leak4'])} | "
      f"v3 통과 {mc(a, b, lambda r: r['pass3'])} | 정답 줄 {mc(a, b, lambda r: r['line'])}")
P("\n오류 종류별 (v4 통과 / 정답 줄)")
for k in ("compile_error", "link_error", "warning", "logic"):
    sub = [i for i in ids if S["D4"][i]["kind"] == k]
    if sub:
        P(f"- {k} ({len(sub)}개): " + ", ".join(f"{c} {sum(S[c][i]['pass4'] for i in sub)}/{sum(S[c][i]['line'] for i in sub)}" for c in ("D2", "D3", "D4", "GB")))
inf = {i["id"]: i for i in INFOS}
P(f"\n숨은 수정 검증 성공 {sum(bool(i.get('repair_ok')) for i in INFOS)}/{len(INFOS)}, 그중 정답 줄 {sum(bool(i.get('repair_line_right')) for i in INFOS)}")
cand = collections.Counter(r.get("n_candidates", 1) for r in ROWS)
P(f"3단계 후보 수: {dict(sorted(cand.items()))} (1 = 첫 그리디 후보가 바로 통과)")
P("v4 기준 남은 실패: " + "; ".join(f"{i} {', '.join(r['reasons_v4'])}" for r in ROWS for i in [r["id"]] if not r["pass_v4"]))
P("정답 줄을 못 짚은 사례: " + ", ".join(f"{i}(수정 줄 {inf[i].get('repair_line')}, 정답 {tcs[i]['line_no']})" for i in ids if not S["D4"][i]["line"]))
fs = [i for i in INFOS if i.get("fewshot_ids")]
P(f"사례별 퓨샷을 쓴 사례 {len(fs)}/{len(INFOS)}, 근접 중복으로 뺀 후보가 있던 사례 {sum(bool(i.get('fewshot_excluded')) for i in INFOS)}")
src_n = collections.Counter(x[0][0] if x[0][0] in "HT" else "C" for i in fs for x in i["fewshot_ids"])
P(f"고른 예시 출처: TEGCER {src_n['T']}, C-Pack {src_n['C']}, 직접 작성 {src_n['H']}")
open(os.path.join(out, "hint_ablation_d4_compare.md"), "w", encoding="utf-8").write("\n".join(L) + "\n")
print("\n".join(L))
