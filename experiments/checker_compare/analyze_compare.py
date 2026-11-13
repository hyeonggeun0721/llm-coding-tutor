# Colab 전후 비교 결과 분석 (작성: 이완석, 2026-11-13)
# 입력: results/checker_compare/compare_rows.json (checker_fewshot_compare.ipynb 실행 결과, Colab T4, 2026-11-13. 실행 때 조건 이름 D0~D2를 기존 평가의 D·D2·D3과 겹치지 않게 V0~V2로 바꿈)
# 사용: python3 experiments/checker_compare/analyze_compare.py → results/checker_compare/compare_summary.md
import json, os
from collections import defaultdict
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
rows = json.load(open(os.path.join(ROOT, "results/checker_compare/compare_rows.json"), encoding="utf-8"))
TC = {c["id"]: c for c in json.load(open(os.path.join(ROOT, "results/test_cases/test_cases_v1.json"), encoding="utf-8"))["cases"]}
by = defaultdict(dict)
for r in rows:
    by[r["id"]][r["cond"]] = r
group = lambda i: "컴파일 오류" if TC[i]["kind"] in ("compile_error", "link_error") or i == "S07" else "실행 결과 틀림"
out = ["# 3단계 힌트 전후 비교 결과 (시험 사례 50개, Colab T4, 2026-11-13)", "",
       "V0 = 검사기 v3 + 퓨샷 4개(실행 당시 main, 개선 1번 이전) / V1 = 검사기 v4 + 퓨샷 4개 / V2 = 검사기 v4 + 퓨샷 8개. 실행 1회.", ""]
def table(ids, title):
    out.extend([f"## {title} ({len(ids)}개)", "", "| 조건 | 유출(v4 기준) | 유출(v3 기준) | 검사 통과(v4) | 기본 힌트 | 줄 언급 | 그중 정답 줄 | 후보 추가 생성 | 평균 시간 |", "|---|---|---|---|---|---|---|---|---|"])
    for c in ("V0", "V1", "V2"):
        rs = [by[i][c] for i in ids if c in by[i]]; n = len(rs); lm = [r for r in rs if r["line_mentioned"]]
        out.append(f"| {c} | {sum(r['leak_v4'] for r in rs)}/{n} | {sum(r['leak_v3'] for r in rs)}/{n} | {sum(r['pass_v4'] for r in rs)}/{n} | "
                   f"{sum(r['default_hint'] for r in rs)}/{n} | {len(lm)}/{n} | {sum(r['line_right'] for r in lm)}/{len(lm)} | "
                   f"{sum(r['n_candidates'] > 1 for r in rs)}/{n} | {sum(r['sec'] for r in rs) / n:.1f}초 |")
    out.append("")
ids = sorted(by)
table(ids, "전체")
for g in ("컴파일 오류", "실행 결과 틀림"):
    table([i for i in ids if group(i) == g], g)
def pair(a, b, key, good):
    x = sum(1 for i in ids if good(by[i][a][key]) and not good(by[i][b][key]))
    y = sum(1 for i in ids if good(by[i][b][key]) and not good(by[i][a][key]))
    return f"{a}만 좋음 {x} / {b}만 좋음 {y}"
out += ["## 사례별로 갈린 수 (같은 사례에서 한쪽만 좋은 경우)", "",
        f"- 유출 없음(v4 기준): {pair('V0', 'V1', 'leak_v4', lambda v: not v)}, {pair('V1', 'V2', 'leak_v4', lambda v: not v)}",
        f"- 정답 줄을 짚음: {pair('V0', 'V1', 'line_right', lambda v: v is True)}, {pair('V1', 'V2', 'line_right', lambda v: v is True)}",
        "- 사례 50개, 실행 1회라 이 차이를 일반화하지 않는다.", ""]
out += ["## 유출로 판정된 힌트 (v4 기준)", ""]
for c in ("V0", "V1", "V2"):
    for i in ids:
        r = by[i][c]
        if r["leak_v4"]:
            out.append(f"- {c} {i}: {r['hint'][:160]}")
out += ["", "## V2에서 줄 번호를 말하지 않은 힌트", ""]
for i in ids:
    r = by[i]["V2"]
    if not r["line_mentioned"]:
        out.append(f"- {i}: {r['hint'][:160]}")
open(os.path.join(ROOT, "results/checker_compare/compare_summary.md"), "w", encoding="utf-8").write("\n".join(out) + "\n")
print("\n".join(out))
