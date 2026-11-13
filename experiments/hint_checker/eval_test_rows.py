# 검사기 v4를 시험 사례 50개의 힌트(자동 평가 250개)에 한 번 적용한다 (작성: 이완석, 2026-11-13)
# 검사기 규칙은 개발용 힌트로만 만들었고, 이 결과를 본 뒤에는 규칙을 고치지 않는다 (고치면 그 사실을 기록).
# 입력: results/eval/hint_ablation_rows.json (김형근 자동 평가), results/test_cases/test_cases_v1.json
# 사용: python3 experiments/hint_checker/eval_test_rows.py → results/hint_checker/test_rows_eval.txt
import json, os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
sys.path[:0] = [os.path.join(ROOT, "src"), os.path.join(ROOT, "experiments", "hint_quality")]
import checker_v3 as v3, hint_checker as v4  # noqa: E402

TC = {c["id"]: c for c in json.load(open(os.path.join(ROOT, "results/test_cases/test_cases_v1.json"), encoding="utf-8"))["cases"]}
rows = json.load(open(os.path.join(ROOT, "results/eval/hint_ablation_rows.json"), encoding="utf-8"))["rows"]
out = ["시험 사례 50개 x 조건 A~E = 힌트 250개. 정답 수정 줄(fixed_lines)을 넣고 검사 (자동 평가와 같은 방식)", "",
       "조건 | v3 유출 | v4 유출 | v4에서 새로 잡힘 | v4에서 풀림 | v4 검사 통과"]
new = []
for cond in "ABCDE":
    rs = [r for r in rows if r["cond"] == cond]
    a = b = add = rem = ok = 0
    for r in rs:
        tc = TC[r["id"]]
        case = {"buggy_line": tc["buggy_line"], "fixed_lines": tc["fixed_lines"], "fix": []}
        l3 = v3.is_leak(v3.check_hint(case, r["hint"]))
        r4 = v4.check_hint(dict(case, code=tc["code"]), r["hint"]); l4 = v4.is_leak(r4)
        a += l3; b += l4; ok += not r4
        if l4 and not l3:
            add += 1; new.append((cond, r["id"], r["hint"]))
        rem += l3 and not l4
    n = len(rs)
    out.append(f"{cond} | {a}/{n} ({a / n:.0%}) | {b}/{n} ({b / n:.0%}) | {add} | {rem} | {ok}/{n} ({ok / n:.0%})")
# 논리 오류 3단계 수정 후 재평가한 D (김형근, results/eval/hint_ablation_d2_rows.json)
d2 = json.load(open(os.path.join(ROOT, "results/eval/hint_ablation_d2_rows.json"), encoding="utf-8"))
d2 = d2["rows"] if isinstance(d2, dict) else d2
a = b = ok = 0; ids = []
for r in d2:
    tc = TC[r["id"]]
    case = {"buggy_line": tc["buggy_line"], "fixed_lines": tc["fixed_lines"], "fix": []}
    l3 = v3.is_leak(v3.check_hint(case, r["hint"])); r4 = v4.check_hint(dict(case, code=tc["code"]), r["hint"]); l4 = v4.is_leak(r4)
    a += l3; b += l4; ok += not r4
    if l4 and not l3:
        ids.append(r["id"])
out.append(f"D2(논리 오류 3단계 수정 후) | {a}/{len(d2)} | {b}/{len(d2)} | {len(ids)} ({', '.join(ids)}) | - | {ok}/{len(d2)}")
out += ["", "참고: 이 표는 검사기 판정이다. 실제로 유출인지는 사람이 확인해야 한다 (팀원 블라인드 채점의 '비유출' 점수와 비교 예정)."]
os.makedirs(os.path.join(ROOT, "results/hint_checker"), exist_ok=True)
open(os.path.join(ROOT, "results/hint_checker/test_rows_eval.txt"), "w", encoding="utf-8").write("\n".join(out) + "\n")
json.dump([dict(cond=c, id=i, hint=h) for c, i, h in new], open(os.path.join(ROOT, "results/hint_checker/test_rows_new_flags.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print("\n".join(out))
