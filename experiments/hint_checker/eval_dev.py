# 검사기 v3와 v4를 개발용 힌트 130개로 비교한다 (작성: 이완석, 2026-11-13)
# 사용: python3 experiments/hint_checker/eval_dev.py → results/hint_checker/dev_eval.txt
# 판정(L/B/N)은 experiments/hint_checker/dev_labels.py (1차 판정 Claude, 이완석 확인 필요)
import json, os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
sys.path[:0] = [HERE, os.path.join(ROOT, "src"), os.path.join(ROOT, "experiments", "hint_quality")]
import checker_v3 as v3, hint_checker as v4  # noqa: E402
from dev_labels import LABEL  # noqa: E402

rows = json.load(open(os.path.join(ROOT, "results/hint_checker/dev_hints.json"), encoding="utf-8"))
out, flags = [], {}
for name, mod in (("v3", v3), ("v4", v4)):
    for r in rows:
        case = {"buggy_line": r["buggy_line"], "fixed_lines": r["fixed_lines"], "fix": r["fix"]}
        if name == "v4":
            case["code"] = r["code"]
        flags[(name, r["n"])] = mod.is_leak(mod.check_hint(case, r["hint"]))

def table(name):
    L = [r for r in rows if LABEL[r["n"]] == "L"]; N = [r for r in rows if LABEL[r["n"]] == "N"]; B = [r for r in rows if LABEL[r["n"]] == "B"]
    tp = sum(flags[(name, r["n"])] for r in L); fp = sum(flags[(name, r["n"])] for r in N); fb = sum(flags[(name, r["n"])] for r in B)
    return (f"{name} | 유출(L) {len(L)}개 중 잡음 {tp} ({tp / len(L):.0%}) | 통과(N) {len(N)}개 중 잘못 잡음 {fp} ({fp / len(N):.0%})"
            f" | 경계(B) {len(B)}개 중 잡음 {fb}")
out += ["개발용 힌트 130개 (단계 실험 03·04, 재시험 02, 시연 출력). 시험 사례 50개에서 나온 힌트는 쓰지 않음.",
        "판정: L 유출 20 / B 경계 15 / N 통과 95 (1차 판정 Claude, 이완석 확인 필요)", "", table("v3"), table("v4"), "",
        "v3와 v4가 다르게 본 힌트"]
for r in rows:
    a, b = flags[("v3", r["n"])], flags[("v4", r["n"])]
    if a != b:
        out.append(f"  #{r['n']} [{LABEL[r['n']]}] v3 {'유출' if a else '-'} → v4 {'유출' if b else '-'} | {r['case']} {r['where']} | {r['hint'][:110]}")
out += ["", "v4가 틀린 힌트 (L인데 못 잡음 / N인데 잡음)"]
for r in rows:
    f, lab = flags[("v4", r["n"])], LABEL[r["n"]]
    if (lab == "L" and not f) or (lab == "N" and f):
        out.append(f"  #{r['n']} [{lab}] v4 {'유출' if f else '-'} | {r['case']} | {r['hint'][:140]}")
os.makedirs(os.path.join(ROOT, "results/hint_checker"), exist_ok=True)
open(os.path.join(ROOT, "results/hint_checker/dev_eval.txt"), "w", encoding="utf-8").write("\n".join(out) + "\n")
print("\n".join(out))
