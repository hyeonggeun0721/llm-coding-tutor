"""증류 비교용 판정기 노트북 (2026-11-17, 김형근 결정 "1번 먼저").
채점할 힌트: D6(증류 어댑터 켬) x 시험 사례 50 + D5r(같은 실행에서 어댑터 끔) x 50 = 100개.
판정 기준·프롬프트·노트북 셀은 build_judge_notebook.py(judge.py, 엄격 기준)와 똑같고 채점 대상만 다르다.
보내는 데이터는 시험 사례(직접 작성)와 그 힌트뿐이다. 후배 데이터는 넣지 않는다.
사용법: PYTHONPATH=experiments/judge python3 experiments/judge/build_judge_d6.py experiments/judge/judge_d6_d5r.ipynb"""
import sys, json, base64
import judge

tcs = {t["id"]: t for t in json.load(open("results/test_cases/test_cases_v1.json", encoding="utf-8"))["cases"]}
rows = {"D6": json.load(open("results/distill/d6_rows.json", encoding="utf-8")),
        "D5r": json.load(open("results/distill/d5r_rows.json", encoding="utf-8"))}
items = []
for c, rs in rows.items():
    for r in sorted(rs, key=lambda r: r["id"]):
        items.append({"id": f"{c}_{r['id']}", "case": r["id"], "cond": c, "hint": r["hint"]})
assert len(items) == 100 and all(it["case"] in tcs for it in items)
json.dump(items, open("experiments/judge/judge_items_d6.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
blob = base64.b64encode(json.dumps([{"id": it["id"], "msgs": judge.messages(tcs[it["case"]], it["hint"])} for it in items],
                                   ensure_ascii=False).encode()).decode()

src = lambda s: s.splitlines(keepends=True)
# 판정 셀은 기존 판정기 노트북과 같은 코드를 그대로 쓴다(출력 길이 1500).
base = json.load(open("experiments/judge/judge_hints.ipynb", encoding="utf-8"))
judge_cell = dict(base["cells"][3])
judge_cell["source"] = src("".join(judge_cell["source"]).replace("max_completion_tokens=800", "max_completion_tokens=1500")
                         .replace("print('하루 한도:', msg[:160])", "print('하루 한도:', msg)"))  # 2026-11-17: 다시 쓸 수 있는 시간이 잘리지 않게 전체 출력
cells = [
    {"cell_type": "markdown", "metadata": {}, "source": src(
        "# 개선 4번(증류) 판정기 채점: D6 vs D5r (Groq gpt-oss-120b)\n\n"
        "기존 판정기(`judge.py`, 엄격 기준)로 D6·D5r 힌트 각 50개, 모두 100개를 채점한다. 키: 보안 비밀 `GROQ_API_KEY`. "
        "하루 한도에 걸리면 출력된 START 값으로 다음 날 이어서 돌린다.")},
    base["cells"][1],
    {"cell_type": "code", "metadata": {}, "execution_count": None, "outputs": [], "source": src(
        f"import base64, json\nITEMS = json.loads(base64.b64decode('{blob}').decode())\nprint(len(ITEMS))\n")},
    {**judge_cell, "outputs": [], "execution_count": None},
]
nb = {"cells": cells, "metadata": {"colab": {"provenance": []}, "kernelspec": {"display_name": "Python 3", "name": "python3"}}, "nbformat": 4, "nbformat_minor": 0}
json.dump(nb, open(sys.argv[1], "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print(f"힌트 {len(items)}개 → {sys.argv[1]}")
