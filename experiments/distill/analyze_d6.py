"""D6(증류 어댑터 켬) vs D5r(같은 런타임, 어댑터만 끔) 비교 (2026-11-17).
입력: 실행 완료 노트북 experiments/distill/distill_train_eval_run1.ipynb (ROWS_JSON = D6, BASE_ROWS_JSON = D5r)
출력: results/distill/d6_rows.json, d5r_rows.json, d6_vs_d5r.md
2026-11-18 seed 0 재학습: D6는 평가만 다시 한 노트북에서, D5r은 저장된 행 파일에서 받는다.
  python3 experiments/distill/analyze_d6.py experiments/distill/distill_eval_d6_seed0_run1.ipynb results/distill/d5r_rows_seed0run.json
(seed 고정 전 결과는 *_noseed 파일)"""
import json, re, sys
from math import comb
from statistics import mean

nb = json.load(open(sys.argv[1] if len(sys.argv) > 1 else "experiments/distill/distill_train_eval_run1.ipynb", encoding="utf-8"))
text = "".join("".join(o.get("text", "")) for c in nb["cells"] for o in c.get("outputs", []))
grab = lambda key: json.loads(text.split("\n" + key, 1)[1].split("\n", 1)[0]) if ("\n" + key) in text else json.loads(text.split(key, 1)[1].split("\n", 1)[0])
d6 = grab("ROWS_JSON ")
d5r = json.load(open(sys.argv[2], encoding="utf-8")) if len(sys.argv) > 2 else grab("BASE_ROWS_JSON ")
json.dump(d6, open("results/distill/d6_rows.json", "w", encoding="utf-8"), ensure_ascii=False)
json.dump(d5r, open("results/distill/d5r_rows.json", "w", encoding="utf-8"), ensure_ascii=False)
A = {r["id"]: r for r in d6}; B = {r["id"]: r for r in d5r}


def mcnemar(k):
    b = sum(A[i][k] and not B[i][k] for i in A); c = sum(B[i][k] and not A[i][k] for i in A); n = b + c
    p = min(1.0, 2 * sum(comb(n, j) for j in range(min(b, c) + 1)) / 2 ** n) if n else 1.0
    return sum(A[i][k] for i in A), sum(B[i][k] for i in B), b, c, p


lines = ["# D6(증류 어댑터) vs D5r(어댑터 끔) — 시험 사례 50개", "",
         "| 지표 | D6 | D5r | D6만 | D5r만 | McNemar p |", "|---|---|---|---|---|---|"]
for k, name in [("pass", "검사 통과(v3)"), ("pass_v4", "검사 통과(v4)"), ("pass_strict", "검사 통과(v4+엄격)"),
                ("leak_strict", "유출(v4+엄격)"), ("line_right", "정답 줄 언급")]:
    a, b, x, y, p = mcnemar(k)
    lines.append(f"| {name} | {a}/50 | {b}/50 | {x} | {y} | {p:.3f} |")
lines += ["", f"- 두 조건의 힌트가 글자까지 같은 사례: {sum(A[i]['hint'] == B[i]['hint'] for i in A)}/50",
          f"- 평균 길이: D6 {mean(len(A[i]['hint']) for i in A):.1f}자, D5r {mean(len(B[i]['hint']) for i in B):.1f}자",
          f"- 평균 생성 시간: D6 {mean(A[i]['sec'] for i in A):.1f}초, D5r {mean(B[i]['sec'] for i in B):.1f}초",
          f"- 유출(v4+엄격) 사례: D6 {[i for i in A if A[i]['leak_strict']]}, D5r {[i for i in B if B[i]['leak_strict']]}"]
# 규칙 6(기호·연산자·자료형 이름 쓰지 않기): C 키워드·기호를 그대로 쓴 힌트 수
K = re.compile(r"\b(if|else|for|while|do|switch|case|break|continue|return|printf|scanf|int|double|float|char|void|main)\b|%[dlfsc]|==|&&|\|\||[;{}\[\]]")
for i in A:
    A[i]["names_code"], B[i]["names_code"] = bool(K.search(A[i]["hint"])), bool(K.search(B[i]["hint"]))
a, b, x, y, p = mcnemar("names_code")
lines.insert(9, f"| C 키워드·기호를 그대로 씀 | {a}/50 | {b}/50 | {x} | {y} | {p:.3f} |")
open("results/distill/d6_vs_d5r.md", "w", encoding="utf-8").write("\n".join(lines) + "\n")
print("\n".join(lines))
