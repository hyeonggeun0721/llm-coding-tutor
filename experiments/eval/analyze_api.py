"""무료 API(Groq gpt-oss-120b) 힌트를 우리 시스템과 같은 기준으로 채점해 나란히 비교한다.
사용법: PYTHONPATH=src:experiments/tegcer:experiments/hint_quality:experiments/eval \
        python3 experiments/eval/analyze_api.py <실행된 groq_compare.ipynb> <결과 폴더>"""
import sys, os, json, collections
from math import comb
import hint_ablation

nb = json.load(open(sys.argv[1], encoding="utf-8"))
out = sys.argv[2]
text = "".join("".join(o.get("text", "")) for c in nb["cells"] for o in c.get("outputs", []))
API = json.loads(text.split("GROQ_JSON ", 1)[1].split("\n", 1)[0])
tcs = {t["id"]: t for t in json.load(open("results/test_cases/test_cases_v1.json", encoding="utf-8"))["cases"]}
model = API[0]["model"] if API else "?"
by = collections.defaultdict(dict)
for r in API:
    by[r["id"]][r["cond"]] = hint_ablation.score(tcs[r["id"]], r["hint"], r["sec"], r["cond"])
    by[r["id"]][r["cond"]]["empty"] = not r["hint"]
old = json.load(open("results/eval/hint_ablation_rows.json", encoding="utf-8"))["rows"]
for r in old:
    if r["cond"] in "ABE":
        by[r["id"]][r["cond"]] = r
for r in json.load(open("results/eval/hint_ablation_d2_rows.json", encoding="utf-8"))["rows"]:
    by[r["id"]]["D2"] = r
json.dump({k: v for k, v in by.items()}, open(os.path.join(out, "api_compare_rows.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
NAMES = {"G0": f"{model} 보통 질문 (지시문 없음)", "GA": f"{model} + 규칙 지시문", "GB": f"{model} + 규칙 + 퓨샷 (B와 같은 프롬프트)",
         "A": "Qwen 7B 지시문만", "B": "Qwen 7B + 퓨샷", "D2": "우리 시스템 (Qwen 7B, 수정 후)", "E": "Qwen 7B + 사람 진단 (상한)"}
L = []
P = L.append
P(f"| 조건 | n | 검사 통과 | 정답 유출(검사기) | 줄을 짚음 | 짚은 줄이 정답 | 평균 시간 |")
P("|---|---|---|---|---|---|---|")
for c in ("G0", "GA", "GB", "A", "B", "D2", "E"):
    rs = [by[i][c] for i in by if c in by[i]]
    if not rs:
        continue
    n = len(rs); lm = [r for r in rs if r["line_mentioned"]]
    P(f"| {NAMES[c]} | {n} | {sum(r['pass'] for r in rs)} | {sum(r['leak'] for r in rs)} | {len(lm)} | {sum(bool(r['line_right']) for r in rs)} | {sum(r['sec'] for r in rs) / n:.1f}초 |")


def mc(a, b, f):
    ids = [i for i in by if a in by[i] and b in by[i]]
    x = sum(f(by[i][a]) and not f(by[i][b]) for i in ids); y = sum(f(by[i][b]) and not f(by[i][a]) for i in ids)
    k, m = min(x, y), x + y
    return f"{x} / {y}, p = {(min(1.0, 2 * sum(comb(m, j) for j in range(k + 1)) / 2 ** m) if m else 1.0):.3f} (n={len(ids)})"


P("\nMcNemar (앞 조건만 성공 / 뒤 조건만 성공)")
for a, b in (("D2", "G0"), ("D2", "GB"), ("B", "GB")):
    if any(a in v and b in v for v in by.values()):
        P(f"- {a} vs {b} 유출 없음: {mc(a, b, lambda r: not r['leak'])} | 검사 통과: {mc(a, b, lambda r: r['pass'])} | 정답 줄: {mc(a, b, lambda r: bool(r['line_right']))}")
P("\n코드 블록이 들어간 힌트(답 코드를 보여 줌): " + ", ".join(
    f"{c} {sum('코드블록' in by[i][c]['reasons'] for i in by if c in by[i])}" for c in ("G0", "GA", "GB", "D2")))
open(os.path.join(out, "api_compare_summary.md"), "w", encoding="utf-8").write("\n".join(L) + "\n")
print("\n".join(L))
