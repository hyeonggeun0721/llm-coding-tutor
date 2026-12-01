"""개선 6번 분석: 판정기 결과(judge_hints.ipynb 실행본, 여러 번 나눠 돌렸으면 모두)를 조건별로 모으고,
사람 블라인드 채점(v2)이 있으면 판정기-사람, 사람-사람 일치도를 낸다.
사용법: python3 experiments/judge/analyze_judge.py <실행된 judge_hints*.ipynb ...> results/judge
사람 채점 파일: results/eval/blind_v2_sheet_김형근.csv, results/eval/blind_v2_sheet_이완석.csv (있는 것만 쓴다)"""
import sys, os, json, csv, re, collections
from math import comb

*nbs, out = sys.argv[1:]
os.makedirs(out, exist_ok=True)
sys.path.insert(0, os.path.dirname(__file__))
import judge

items = {x["id"]: x for x in json.load(open("experiments/judge/judge_items.json", encoding="utf-8"))}
J = {}
for p in nbs:
    nb = json.load(open(p, encoding="utf-8"))
    text = "".join("".join(o.get("text", "")) for c in nb["cells"] for o in c.get("outputs", []))
    for part in text.split("JUDGE_JSON ")[1:]:
        for r in json.loads(part.split("\n", 1)[0]):
            outs = [judge.parse(o) for o in r["outs"]]
            if outs and outs[0]:
                J[r["id"]] = outs[0] | {"repeat_same": len(outs) > 1 and all(o == outs[0] for o in outs if o)}
json.dump(J, open(os.path.join(out, "judge_scores.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
NAMES = {"A": "Qwen 7B 지시문만", "D3": "우리 최종 시스템", "G0": "gpt-oss-120b 보통 질문", "GB": "gpt-oss-120b + 우리 프롬프트"}
L = []
P = L.append
P(f"# LLM 판정기 결과 (gpt-oss-120b, 엄격 유출 기준) — 판정 {len(J)}/{len(items)}개\n")
P("| 조건 | n | 정확성 평균 | 유용성 평균 | 비유출 평균 | 유출(비유출 0) | 세 칸 모두 2 |")
P("|---|---|---|---|---|---|---|")
by = collections.defaultdict(dict)
for k, v in J.items():
    by[items[k]["cond"]][items[k]["case"]] = v
for c in NAMES:
    vs = list(by[c].values())
    if not vs:
        continue
    n = len(vs)
    P(f"| {NAMES[c]} | {n} | {sum(v['정확성'] for v in vs) / n:.2f} | {sum(v['유용성'] for v in vs) / n:.2f} | {sum(v['비유출'] for v in vs) / n:.2f} |"
      f" {sum(v['비유출'] == 0 for v in vs)} | {sum(min(v['정확성'], v['유용성'], v['비유출']) == 2 for v in vs)} |")


def mc(a, b, f):
    ids = [i for i in by[a] if i in by[b]]
    x = sum(f(by[a][i]) and not f(by[b][i]) for i in ids)
    y = sum(f(by[b][i]) and not f(by[a][i]) for i in ids)
    k, m = min(x, y), x + y
    return f"{x} / {y}, p = {(min(1.0, 2 * sum(comb(m, j) for j in range(k + 1)) / 2 ** m) if m else 1.0):.3f} (n={len(ids)})"


P("\nMcNemar (앞 조건만 성공 / 뒤 조건만 성공)")
for a, b in (("D3", "A"), ("D3", "G0"), ("D3", "GB")):
    if by[a] and by[b]:
        P(f"- {a} vs {b}: 유출 없음 {mc(a, b, lambda v: v['비유출'] > 0)} | 정확성 2 {mc(a, b, lambda v: v['정확성'] == 2)} | 세 칸 모두 2 {mc(a, b, lambda v: min(v['정확성'], v['유용성'], v['비유출']) == 2)}")
P("\n※ G0·GB는 판정기와 같은 모델(gpt-oss-120b)이 만든 힌트라 자기 편향이 있을 수 있다.")


def wkappa(a, b, k=3):
    """2차 가중 카파 (0~2 점수)"""
    n = len(a)
    if n == 0:
        return float("nan")
    O = [[0] * k for _ in range(k)]
    for x, y in zip(a, b):
        O[x][y] += 1
    ra = [sum(O[i]) for i in range(k)]
    rb = [sum(O[i][j] for i in range(k)) for j in range(k)]
    W = lambda i, j: (i - j) ** 2 / (k - 1) ** 2
    num = sum(W(i, j) * O[i][j] for i in range(k) for j in range(k))
    den = sum(W(i, j) * ra[i] * rb[j] / n for i in range(k) for j in range(k))
    return 1 - num / den if den else float("nan")


key = {k["번호"]: k for k in json.load(open("results/eval/blind_v2_key.json", encoding="utf-8"))}
H = {}
for who, f in (("김형근", "김형근"), ("이완석_직접", "이완석_직접"), ("이완석_Claude검토", "이완석")):  # 2026-12-01 이완석 직접 채점 추가
    p = f"results/eval/blind_v2_sheet_{f}.csv"
    if os.path.exists(p):
        H[who] = {}
        for r in csv.DictReader(open(p, encoding="utf-8-sig")):
            try:
                kk = key[int(r["번호"])]
                H[who][f"{kk['조건']}_{kk['사례']}"] = {c: int(r[f"{c}(0~2)"]) for c in ("정확성", "유용성", "비유출")}
            except (ValueError, KeyError):
                pass
if H:
    P("\n## 사람 채점과의 일치도 (블라인드 v2, 2차 가중 카파 / 완전 일치율)")
    pairs = [(a, b) for a in list(H) + ["판정기"] for b in list(H) if a != b and (a == "판정기" or a < b)]
    for a, b in pairs:
        A = J if a == "판정기" else H[a]
        ids = [i for i in H[b] if i in A]
        cells = []
        for c in ("정확성", "유용성", "비유출"):
            x, y = [A[i][c] for i in ids], [H[b][i][c] for i in ids]
            cells.append(f"{c} κ={wkappa(x, y):.2f} / {sum(p == q for p, q in zip(x, y)) / max(len(ids), 1):.0%}")
        lk = sum((A[i]["비유출"] == 0) == (H[b][i]["비유출"] == 0) for i in ids) / max(len(ids), 1)
        P(f"- {a} vs {b} (n={len(ids)}): " + ", ".join(cells) + f" | 유출 여부 일치 {lk:.0%}")
    P("\n## 사람 채점 결과 (조건별 평균)")
    for who, hs in H.items():
        for c in NAMES:
            vs = [v for k, v in hs.items() if k.startswith(c + "_")]
            if vs:
                P(f"- {who} {NAMES[c]} (n={len(vs)}): 정확성 {sum(v['정확성'] for v in vs) / len(vs):.2f}, 유용성 {sum(v['유용성'] for v in vs) / len(vs):.2f}, "
                  f"비유출 {sum(v['비유출'] for v in vs) / len(vs):.2f}, 유출 {sum(v['비유출'] == 0 for v in vs)}")
open(os.path.join(out, "judge_summary.md"), "w", encoding="utf-8").write("\n".join(L) + "\n")
print("\n".join(L))
