"""판정기 노트북(judge_hints.ipynb) 만들기. 채점할 힌트: 발표용 비교 4조건(A Qwen 지시문만, D3 우리 최종,
G0 gpt-oss-120b 보통 질문, GB 120b + 우리 프롬프트) x 시험 사례 50개 = 200개.
블라인드 채점지 v2(make_blind_v2.py)의 80행이 이 안에 들어 있어 사람 점수와 판정기를 맞춰 볼 수 있다.
보내는 데이터는 시험 사례(직접 작성)와 그 힌트뿐이다. 후배 데이터는 넣지 않는다.
사용법: PYTHONPATH=experiments/judge python3 experiments/judge/build_judge_notebook.py experiments/judge/judge_hints.ipynb"""
import sys, json, csv, base64, os
import judge

tcs = {t["id"]: t for t in json.load(open("results/test_cases/test_cases_v1.json", encoding="utf-8"))["cases"]}
api = json.load(open("results/eval/api_compare_rows.json", encoding="utf-8"))
d3 = {r["id"]: r for r in json.load(open("results/eval/hint_ablation_d3v4_rows.json", encoding="utf-8"))["rows"]}
items = []
# 발표용 비교 4조건 x 시험 사례 50개. 블라인드 채점지 v2(사례 20개 x 같은 4조건)는 이 중 80개라 사람 점수와 바로 맞춰 볼 수 있다.
for i in sorted(tcs):
    for c, h in (("A", api[i]["A"]["hint"]), ("D3", d3[i]["hint"]), ("G0", api[i]["G0"]["hint"]), ("GB", api[i]["GB"]["hint"])):
        items.append({"id": f"{c}_{i}", "case": i, "cond": c, "hint": h})
for it in items:
    it["msgs"] = judge.messages(tcs[it["case"]], it["hint"])
json.dump([{k: v for k, v in it.items() if k != "msgs"} for it in items], open("experiments/judge/judge_items.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)

blob = base64.b64encode(json.dumps([{"id": it["id"], "msgs": it["msgs"]} for it in items], ensure_ascii=False).encode()).decode()
src = lambda s: s.splitlines(keepends=True)
cells = [
    {"cell_type": "markdown", "metadata": {}, "source": src(
        "# 개선 6번: LLM 판정기 (Groq gpt-oss-120b)\n\n블라인드 채점과 같은 기준(정확성·유용성·비유출 0~2)으로 힌트를 채점한다. "
        f"채점할 힌트 {len(items)}개(4조건 x 시험 사례 50개). 키: 보안 비밀 `GROQ_API_KEY`. "
        "하루 한도에 걸리면 출력된 START 값으로 다음 날 이어서 돌린다. 같은 힌트를 두 번(온도 0) 채점해 판정기 자체의 일관성도 본다.")},
    {"cell_type": "code", "metadata": {}, "execution_count": None, "outputs": [], "source": ["!pip -q install groq\n"]},
    {"cell_type": "code", "metadata": {}, "execution_count": None, "outputs": [], "source": src(
        f"import base64, json\nITEMS = json.loads(base64.b64decode('{blob}').decode())\nprint(len(ITEMS))\n")},
    {"cell_type": "code", "metadata": {}, "execution_count": None, "outputs": [], "source": src('''import time, re
from groq import Groq
from google.colab import userdata
client = Groq(api_key=userdata.get('GROQ_API_KEY'))
MODEL = 'openai/gpt-oss-120b'
START, END, REPEAT = 0, len(ITEMS), 1   # REPEAT=2면 같은 힌트를 두 번 채점(일관성 확인)


def ask(msgs):
    for attempt in range(8):
        try:
            r = client.chat.completions.create(model=MODEL, messages=msgs, temperature=0.0, max_completion_tokens=1500, reasoning_effort='medium')
            return (r.choices[0].message.content or '').strip()
        except Exception as e:
            msg = str(e)
            if 'per day' in msg or 'TPD' in msg or 'RPD' in msg:
                print('하루 한도:', msg[:160]); return None
            m = re.search(r'try again in ([\\d.]+)(m?s)', msg)
            time.sleep(min((float(m.group(1)) / (1000 if m.group(2) == 'ms' else 1) + 1) if m else 20, 120))
    return ''


OUT = []
for k in range(START, END):
    it = ITEMS[k]
    outs = []
    for _ in range(REPEAT):
        o = ask(it['msgs'])
        if o is None:
            break
        outs.append(o)
    if len(outs) < REPEAT:
        print('중단 위치 START =', k); break
    OUT.append({'id': it['id'], 'outs': outs})
    if k % 10 == 0:
        print(k, it['id'], outs[0][:100])
print('JUDGE_JSON ' + json.dumps(OUT, ensure_ascii=False))
print('ALL_DONE')
''')},
]
nb = {"cells": cells, "metadata": {"colab": {"provenance": []}, "kernelspec": {"display_name": "Python 3", "name": "python3"}}, "nbformat": 4, "nbformat_minor": 0}
json.dump(nb, open(sys.argv[1], "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print(f"힌트 {len(items)}개 → {sys.argv[1]}")
