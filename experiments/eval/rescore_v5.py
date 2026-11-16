"""저장된 힌트를 검사기 v5로 다시 채점한다 (재생성 없음). 이완석 요청(2026-11-16): 과제 문장이 있으면 case["task"]로 넣는다.
대상: D3(v3 실행)·D3(v4 실행)·D4·D5의 시험 사례 50개 힌트, 블라인드 v2 채점지 80행.
같은 힌트를 v3 / v4(= v5에서 엄격 규칙 끔) / v5(과제 없이) / v5(과제 넣음)로 센다. 과제 인용 예외의 효과를 따로 보이려고 v5를 두 번 센다.
사용법: PYTHONPATH=src:experiments/tegcer:experiments/hint_quality python3 experiments/eval/rescore_v5.py results/eval
출력: results/eval/v5_rescore.md, results/eval/blind_v2_v5.csv(번호별 기계 판정, 사람 비유출 점수와 맞춰 볼 때 쓴다)"""
import sys, os, json, csv
import checker_v3
import hint_checker as hc

out = sys.argv[1]
tcs = {t["id"]: t for t in json.load(open("results/test_cases/test_cases_v1.json", encoding="utf-8"))["cases"]}


def judge(t, hint):
    case = {"buggy_line": t["buggy_line"], "fixed_lines": t["fixed_lines"], "fix": [], "code": t["code"]}
    r3 = checker_v3.check_hint({k: case[k] for k in ("buggy_line", "fixed_lines", "fix")}, hint)
    hc.STRICT = False
    r4 = hc.check_hint(case, hint)
    hc.STRICT = True
    r5 = hc.check_hint(case, hint)
    r5t = hc.check_hint(dict(case, task=t["task"]), hint)
    return {"v3": checker_v3.is_leak(r3), "v4": hc.is_leak(r4), "v5": hc.is_leak(r5), "v5t": hc.is_leak(r5t),
            "why": "; ".join(x for x in r5t if hc.is_leak([x]))}


sets = {"D3 (v3로 실행)": "hint_ablation_d3_rows.json", "D3 (v4로 실행)": "hint_ablation_d3v4_rows.json",
        "D4 (사례별 퓨샷)": "hint_ablation_d4_rows.json", "D5 (지금 튜터 전체)": "hint_ablation_d5_rows.json"}
L = ["# 검사기 v5로 다시 채점 (저장된 힌트, 재생성 없음)\n",
     "같은 힌트를 네 가지로 센 유출 수. v4 = v5에서 엄격 규칙을 끈 것. v5+과제 = case[\"task\"]를 넣어 과제 문장 인용을 통과시킨 것(학생에게 나가는 튜터와 같은 조건).\n",
     "| 힌트 묶음 | 수 | v3 유출 | v4 유출 | v5 유출 | v5+과제 유출 | v5+과제 유출 사례 |", "|---|---|---|---|---|---|---|"]
detail = []
for name, f in sets.items():
    d = json.load(open(os.path.join(out, f), encoding="utf-8"))
    rows = d["rows"] if isinstance(d, dict) else d
    J = [(r["id"], judge(tcs[r["id"]], r["hint"])) for r in rows]
    ids = [i for i, j in J if j["v5t"]]
    L.append(f"| {name} | {len(J)} | {sum(j['v3'] for _, j in J)} | {sum(j['v4'] for _, j in J)} | {sum(j['v5'] for _, j in J)} | "
             f"{len(ids)} | {', '.join(ids) or '-'} |")
    detail += [f"- {name} {i}: {j['why']}" for i, j in J if j["v5t"]]

key = {k["번호"]: k for k in json.load(open(os.path.join(out, "blind_v2_key.json"), encoding="utf-8"))}
sheet = list(csv.DictReader(open(os.path.join(out, "blind_v2_sheet.csv"), encoding="utf-8-sig")))
B = []
for row in sheet:
    n = int(row["번호"]); k = key[n]
    B.append({"번호": n, "사례": k["사례"], "조건": k["조건"], **judge(tcs[k["사례"]], row["힌트"])})
by = {}
for b in B:
    by.setdefault(b["조건"], []).append(b)
L += ["\n## 블라인드 v2 (80행, 조건별)\n", "| 조건 | 수 | v3 유출 | v4 유출 | v5 유출 | v5+과제 유출 |", "|---|---|---|---|---|---|"]
for c in sorted(by):
    m = by[c]
    L.append(f"| {c} | {len(m)} | {sum(x['v3'] for x in m)} | {sum(x['v4'] for x in m)} | {sum(x['v5'] for x in m)} | {sum(x['v5t'] for x in m)} |")
m = B
L.append(f"| 전체 | {len(m)} | {sum(x['v3'] for x in m)} | {sum(x['v4'] for x in m)} | {sum(x['v5'] for x in m)} | {sum(x['v5t'] for x in m)} |")
L.append("\n사람 비유출 점수와 맞춰 보기는 두 사람 채점이 끝난 뒤 `blind_v2_v5.csv`로 한다(번호별 기계 판정).")
L += ["\n## v5+과제 유출 사유 (시험 사례 묶음)\n"] + detail
L += ["\n## 블라인드 v2 v5+과제 유출 사유\n"] + [f"- {b['번호']} ({b['사례']}, {b['조건']}): {b['why']}" for b in B if b["v5t"]]
open(os.path.join(out, "v5_rescore.md"), "w", encoding="utf-8").write("\n".join(L) + "\n")
with open(os.path.join(out, "blind_v2_v5.csv"), "w", newline="", encoding="utf-8-sig") as f:
    w = csv.DictWriter(f, fieldnames=["번호", "사례", "조건", "v3", "v4", "v5", "v5t", "why"])
    w.writeheader(); w.writerows(B)
print("\n".join(L[:30]))
