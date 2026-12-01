"""블라인드 v2 사람 채점의 조건별 짝 비교 (2026-12-01).
사람마다 같은 사례 20개에서 D3(우리 최종) vs A, G0, GB를 McNemar 정확 검정으로 비교한다.
김형근 = AI 없이 직접 채점, 이완석_직접 = AI 없이 직접 채점(2026-12-01, 9a3b464),
이완석_Claude검토 = Claude 채점 + 본인 검토(2026-11-23, c8329e7, 비교용으로만).
출력: results/eval/blind_v2_human.md"""
import csv, json
from math import comb

key = {k["번호"]: k for k in json.load(open("results/eval/blind_v2_key.json", encoding="utf-8"))}
H = {}
FILES = {"김형근": "김형근", "이완석_직접": "이완석_직접", "이완석_Claude검토": "이완석"}
for who, f in FILES.items():
    H[who] = {}
    for r in csv.DictReader(open(f"results/eval/blind_v2_sheet_{f}.csv", encoding="utf-8-sig")):
        k = key[int(r["번호"])]
        H[who][(k["조건"], k["사례"])] = {c: int(r[f"{c}(0~2)"]) for c in ("정확성", "유용성", "비유출")}
TESTS = (("유출(비유출 0)", lambda v: v["비유출"] == 0), ("정확성 2", lambda v: v["정확성"] == 2),
         ("유용성 2", lambda v: v["유용성"] == 2), ("세 칸 모두 2", lambda v: min(v.values()) == 2))


def mc(h, a, b, f):
    ids = sorted({s for c, s in h if c == a} & {s for c, s in h if c == b})
    x = sum(f(h[(a, i)]) and not f(h[(b, i)]) for i in ids); y = sum(f(h[(b, i)]) and not f(h[(a, i)]) for i in ids); n = x + y
    return x, y, (min(1.0, 2 * sum(comb(n, j) for j in range(min(x, y) + 1)) / 2 ** n) if n else 1.0)


L = ["# 블라인드 v2 사람 채점: 조건별 결과와 짝 비교", "",
     "김형근·이완석_직접 = 각자 AI 없이 직접 채점. 이완석_Claude검토 = Claude 채점 + 본인 검토(비교용). 사례 20개 x 4조건.", ""]
for who, h in H.items():
    L += [f"## {who}", "", "| 조건 | 정확성 | 유용성 | 비유출 | 유출 | 세 칸 모두 2 |", "|---|---|---|---|---|---|"]
    for c in ("A", "D3", "G0", "GB"):
        vs = [v for (cc, _), v in h.items() if cc == c]
        L.append(f"| {c} | " + " | ".join(f"{sum(v[k] for v in vs) / len(vs):.2f}" for k in ("정확성", "유용성", "비유출")) +
                 f" | {sum(v['비유출'] == 0 for v in vs)} | {sum(min(v.values()) == 2 for v in vs)} |")
    L += ["", "| D3 vs | " + " | ".join(n for n, _ in TESTS) + " |", "|---|" + "---|" * len(TESTS)]
    for b in ("A", "G0", "GB"):
        L.append(f"| {b} | " + " | ".join("D3만 {} / {}만 {} (p={:.3f})".format(x, b, y, p) for x, y, p in (mc(h, "D3", b, f) for _, f in TESTS)) + " |")
    L.append("")
L.append("A = Qwen 7B 지시문만, D3 = 우리 최종(개선 1), G0 = gpt-oss-120b 보통 질문, GB = gpt-oss-120b + 우리 프롬프트. 유출은 적을수록 좋다.")
open("results/eval/blind_v2_human.md", "w", encoding="utf-8").write("\n".join(L) + "\n")
print("\n".join(L))
