"""판정기 채점 D6(증류 어댑터, seed 0) vs D5r(어댑터 끔) (2026-11-18).
입력: experiments/judge/judge_d6_d5r_seed0_run1.ipynb (JUDGE_JSON)
출력: results/judge/judge_scores_d6_d5r.json, results/judge/judge_d6_d5r.md"""
import json, sys
from math import comb
sys.path.insert(0, "experiments/judge")
import judge

nb = json.load(open(sys.argv[1] if len(sys.argv) > 1 else "experiments/judge/judge_d6_d5r_seed0_run1.ipynb", encoding="utf-8"))
txt = "".join("".join(o["text"]) if isinstance(o.get("text"), list) else o.get("text", "") for c in nb["cells"] for o in c.get("outputs", []))
out = json.loads([l for l in txt.splitlines() if l.startswith("JUDGE_JSON ")][-1][len("JUDGE_JSON "):])
# 2026-11-18: 빈 응답 1개(D5r_S40)는 출력 한도만 3000으로 늘린 마지막 셀(RETRY_JSON)의 판정으로 바꾼다
for l in txt.splitlines():
    if l.startswith("RETRY_JSON "):
        re_ = {o["id"]: o for o in json.loads(l[len("RETRY_JSON "):])}
        out = [re_.get(o["id"], o) for o in out]
S, bad = {}, []
for o in out:
    p = judge.parse(o["outs"][0])
    (S.__setitem__(o["id"], p) if p else bad.append(o["id"]))
json.dump(S, open("results/judge/judge_scores_d6_d5r.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
K = ("정확성", "유용성", "비유출")
ids = sorted({k.split("_", 1)[1] for k in S if f"D6_{k.split('_', 1)[1]}" in S and f"D5r_{k.split('_', 1)[1]}" in S})
g = {c: {i: S[f"{c}_{i}"] for i in ids} for c in ("D6", "D5r")}
all2 = lambda v: all(v[k] == 2 for k in K)


def mcnemar(f):
    x = sum(f(g["D6"][i]) and not f(g["D5r"][i]) for i in ids); y = sum(f(g["D5r"][i]) and not f(g["D6"][i]) for i in ids); n = x + y
    return x, y, (min(1.0, 2 * sum(comb(n, j) for j in range(min(x, y) + 1)) / 2 ** n) if n else 1.0)


L = ["# 판정기(Groq gpt-oss-120b, 엄격 기준) D6(증류 어댑터 seed 0) vs D5r(어댑터 끔)", "",
     f"짝이 맞는 사례 {len(ids)}개 (파싱 실패: {bad or '없음'}; D5r_S40은 처음 빈 응답이라 출력 한도 3000으로 한 번 다시 판정)", "",
     "| 조건 | 정확성 평균 | 유용성 평균 | 비유출 평균 | 유출(비유출 0) | 세 칸 모두 2점 |", "|---|---|---|---|---|---|"]
for c in ("D6", "D5r"):
    v = g[c].values(); n = len(ids)
    L.append(f"| {c} | " + " | ".join(f"{sum(x[k] for x in v) / n:.2f}" for k in K) +
             f" | {sum(x['비유출'] == 0 for x in v)} | {sum(all2(x) for x in v)} |")
L += ["", "| 짝 비교 (McNemar 정확 검정) | D6만 | D5r만 | p |", "|---|---|---|---|"]
for name, f in (("세 칸 모두 2점", all2), ("유출(비유출 0)", lambda v: v["비유출"] == 0),
                ("정확성 2점", lambda v: v["정확성"] == 2), ("유용성 2점", lambda v: v["유용성"] == 2)):
    x, y, p = mcnemar(f)
    L.append(f"| {name} | {x} | {y} | {p:.3f} |")
L += ["", "판정기가 유출이라 본 사례: D6 " + str([i for i in ids if g["D6"][i]["비유출"] == 0]) + ", D5r " + str([i for i in ids if g["D5r"][i]["비유출"] == 0])]
open("results/judge/judge_d6_d5r.md", "w", encoding="utf-8").write("\n".join(L) + "\n")
print("\n".join(L))
