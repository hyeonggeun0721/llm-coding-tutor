"""D5(지금 튜터 전체) vs D3(개선 1 최종)를 같은 채점(v3, v4, v4+엄격)으로 비교한다.
사용법: PYTHONPATH=src:experiments/tegcer:experiments/hint_quality python3 experiments/eval/analyze_d5.py experiments/eval/hint_ablation_d5_run.ipynb results/eval"""
import sys, os, json, re
from math import comb
import checker_v3, tutor

nb = json.load(open(sys.argv[1], encoding="utf-8"))
out = sys.argv[2]
text = "".join("".join(o.get("text", "")) for c in nb["cells"] for o in c.get("outputs", []))
INFOS = json.loads(text.split("INFOS_JSON ", 1)[1].split("\n", 1)[0])
ROWS = json.loads(text.split("ROWS_JSON ", 1)[1].split("\n", 1)[0])
json.dump({"infos": INFOS, "rows": ROWS}, open(os.path.join(out, "hint_ablation_d5_rows.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
tcs = {t["id"]: t for t in json.load(open("results/test_cases/test_cases_v1.json", encoding="utf-8"))["cases"]}
src = {"D3": json.load(open(os.path.join(out, "hint_ablation_d3v4_rows.json"), encoding="utf-8")), "D5": {"infos": INFOS, "rows": ROWS}}
S = {}
for c, d in src.items():
    S[c] = {}
    inf = {i["id"]: i for i in d["infos"]}
    for r in d["rows"]:
        t = tcs[r["id"]]
        case = {"buggy_line": t["buggy_line"], "fixed_lines": t["fixed_lines"], "fix": []}
        r3 = checker_v3.check_hint(case, r["hint"])
        rs = tutor.check_hint(dict(case, code=t["code"]), r["hint"])
        S[c][r["id"]] = {"pass3": not r3, "leak3": checker_v3.is_leak(r3), "pass_s": not rs, "leak_s": tutor.is_leak(rs),
                         "line": bool(r["line_right"]), "sec": r["sec"], "default": bool(inf.get(r["id"], {}).get("l3_default")) or r["hint"].startswith(tuple(f"{k}번째 줄을 다시" for k in range(1, 60)))}
ids = sorted(S["D5"])
L = ["# D5(지금 튜터 전체) vs D3(개선 1 최종), 시험 사례 50개\n", "| 조건 | v3 통과 | v3 유출 | v4+엄격 통과 | v4+엄격 유출 | 정답 줄 | 평균 시간 |", "|---|---|---|---|---|---|---|"]
for c in ("D3", "D5"):
    m = [S[c][i] for i in ids]
    L.append(f"| {c} | {sum(x['pass3'] for x in m)} | {sum(x['leak3'] for x in m)} | {sum(x['pass_s'] for x in m)} | {sum(x['leak_s'] for x in m)} | {sum(x['line'] for x in m)} | {sum(x['sec'] for x in m) / len(m):.1f}초 |")


def mc(f):
    x = sum(f(S["D3"][i]) and not f(S["D5"][i]) for i in ids); y = sum(f(S["D5"][i]) and not f(S["D3"][i]) for i in ids)
    k, m = min(x, y), x + y
    return f"{x} / {y}, p = {(min(1.0, 2 * sum(comb(m, j) for j in range(k + 1)) / 2 ** m) if m else 1.0):.3f}"


L.append(f"\nMcNemar D3 vs D5 (D3만 / D5만): v4+엄격 유출 없음 {mc(lambda r: not r['leak_s'])} | v3 통과 {mc(lambda r: r['pass3'])} | 정답 줄 {mc(lambda r: r['line'])}")
L.append("D5 v4+엄격 유출: " + ", ".join(i for i in ids if S["D5"][i]["leak_s"]) + " | D3 v4+엄격 유출: " + ", ".join(i for i in ids if S["D3"][i]["leak_s"]))
L.append("D5 정답 줄 아님: " + ", ".join(i for i in ids if not S["D5"][i]["line"]))
d5i = {i["id"]: i for i in INFOS}
L.append(f"D5 기본 힌트(유형별, 이완석)로 나간 것: {sum(bool(d5i[i].get('l3_default')) for i in ids if i in d5i)}  | 숨은 수정 검증 {sum(bool(i.get('repair_ok')) for i in INFOS)}/50, 정답 줄 {sum(bool(i.get('repair_line_right')) for i in INFOS)}")
open(os.path.join(out, "hint_ablation_d5_compare.md"), "w", encoding="utf-8").write("\n".join(L) + "\n")
print("\n".join(L))
