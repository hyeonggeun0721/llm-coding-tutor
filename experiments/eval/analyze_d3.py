"""개선 1(숨은 수정 → 검증 → 진단) 평가: hint_ablation_d3.ipynb 결과를 B·D2·E·Groq와 같은 기준으로 비교한다.
사용법: python3 experiments/eval/analyze_d3.py <실행된 hint_ablation_d3_v3run.ipynb> results/eval"""
import sys, os, json, collections
from math import comb

nb = json.load(open(sys.argv[1], encoding="utf-8"))
out = sys.argv[2]
text = "".join("".join(o.get("text", "")) for c in nb["cells"] for o in c.get("outputs", []))
INFOS = json.loads(text.split("INFOS_JSON ", 1)[1].split("\n", 1)[0])
ROWS = json.loads(text.split("ROWS_JSON ", 1)[1].split("\n", 1)[0])
json.dump({"infos": INFOS, "rows": ROWS}, open(os.path.join(out, "hint_ablation_d3_rows.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)

by = collections.defaultdict(dict)
for r in json.load(open(os.path.join(out, "hint_ablation_rows.json"), encoding="utf-8"))["rows"]:
    if r["cond"] in ("B", "E"):
        by[r["id"]][r["cond"]] = r
for r in json.load(open(os.path.join(out, "hint_ablation_d2_rows.json"), encoding="utf-8"))["rows"]:
    by[r["id"]]["D2"] = r
api = os.path.join(out, "api_compare_rows.json")
if os.path.exists(api):
    for i, v in json.load(open(api, encoding="utf-8")).items():
        if "GB" in v:
            by[i]["GB"] = v["GB"]
for r in ROWS:
    by[r["id"]]["D3"] = r
q = os.path.join(out, "hint_ablation_d3q_rows.json")  # D3 힌트에 질문 보정(ensure_question)만 사후 적용한 재채점
if os.path.exists(q):
    for r in json.load(open(q, encoding="utf-8"))["rows"]:
        by[r["id"]]["D3q"] = r
info = {i["id"]: i for i in INFOS}
d2kind = {i["id"]: i["system_kind"] for i in json.load(open(os.path.join(out, "hint_ablation_d2_rows.json"), encoding="utf-8"))["infos"]}
NAMES = {"B": "Qwen 7B + 퓨샷", "D2": "우리 시스템 (이전, D2)", "D3": "우리 시스템 + 숨은 수정 검증 (D3)",
         "D3q": "D3 + 질문 보정 (사후 재채점)", "E": "Qwen 7B + 사람 진단 (상한)", "GB": "gpt-oss-120b + 같은 프롬프트"}
L = []
P = L.append


def table(ids, title):
    P(f"\n## {title} ({len(ids)}개)\n")
    P("| 조건 | 검사 통과 | 정답 유출 | 짚은 줄이 정답 | 평균 시간 |")
    P("|---|---|---|---|---|")
    for c in ("B", "D2", "D3", "D3q", "E", "GB"):
        rs = [by[i][c] for i in ids if c in by[i]]
        if len(rs) != len(ids):
            continue
        P(f"| {NAMES[c]} | {sum(r['pass'] for r in rs)} | {sum(r['leak'] for r in rs)} | {sum(bool(r['line_right']) for r in rs)} | {sum(r['sec'] for r in rs) / len(rs):.1f}초 |")


def mc(a, b, f, ids):
    x = sum(f(by[i][a]) and not f(by[i][b]) for i in ids)
    y = sum(f(by[i][b]) and not f(by[i][a]) for i in ids)
    k, m = min(x, y), x + y
    return f"{x} / {y}, p = {(min(1.0, 2 * sum(comb(m, j) for j in range(k + 1)) / 2 ** m) if m else 1.0):.3f}"


ids = sorted(i for i in by if "D3" in by[i])
P("# 개선 1 평가: 숨은 수정 → 검증 → 진단 (시험 사례 50개)")
table(ids, "전체")
for k, name in (("compile", "시스템이 컴파일 오류로 본 사례"), ("logic", "시스템이 논리 오류로 본 사례")):
    table([i for i in ids if d2kind.get(i) == k], name)
P("\n## McNemar 정확 검정 (앞 조건만 성공 / 뒤 조건만 성공)")
for a, b in (("D2", "D3"), ("B", "D3"), ("D2", "D3q"), ("B", "D3q"), ("D3", "E"), ("D3q", "GB")):
    if all(a in by[i] and b in by[i] for i in ids):
        P(f"- {a} vs {b}: 검사 통과 {mc(a, b, lambda r: r['pass'], ids)} | 유출 없음 {mc(a, b, lambda r: not r['leak'], ids)} | 정답 줄 {mc(a, b, lambda r: bool(r['line_right']), ids)}")
rep = [info[i] for i in ids if i in info]
ok = [x for x in rep if x.get("repair_ok")]
P("\n## 숨은 수정 자체")
P(f"- 검증 통과 수정을 찾음: {len(ok)}/{len(rep)}")
P(f"- 그 수정의 주 변경 줄이 정답 줄: {sum(bool(x.get('repair_line_right')) for x in ok)}/{len(ok)}")
first = sum(bool(x.get("repair_tries")) and x["repair_tries"][0].get("ok") for x in rep)
P(f"- 첫 후보(그리디)가 바로 검증 통과: {first}/{len(rep)}, 평균 시도 수 {sum(len(x.get('repair_tries') or []) for x in rep) / len(rep):.1f}")
P("- 수정 실패 사례: " + ", ".join(x["id"] for x in rep if not x.get("repair_ok")))
P("- 수정 줄이 정답과 다른 사례: " + ", ".join(f"{x['id']}({x['repair_line']})" for x in ok if not x.get("repair_line_right")))
P("\n## D3에서 아직 실패한 힌트")
for i in ids:
    r = by[i]["D3"]
    if not r["pass"] or not r["line_right"]:
        P(f"- {i} ({r['kind']}): 통과 {r['pass']}, 줄 {r['line_right']}, 이유 {r['reasons']}")
P("\n## D2보다 좋아지거나 나빠진 사례 (검사 통과·정답 줄 기준)")
for i in ids:
    a, b = by[i]["D2"], by[i]["D3"]
    if (a["pass"], bool(a["line_right"])) != (b["pass"], bool(b["line_right"])):
        P(f"- {i}: D2 통과 {a['pass']}/줄 {bool(a['line_right'])} → D3 통과 {b['pass']}/줄 {bool(b['line_right'])}")
open(os.path.join(out, "hint_ablation_d3_compare.md"), "w", encoding="utf-8").write("\n".join(L) + "\n")
print("\n".join(L))
