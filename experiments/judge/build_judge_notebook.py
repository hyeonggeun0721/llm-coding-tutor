"""판정기 노트북(judge_hints.ipynb) 만들기. 채점할 힌트:
  1) 블라인드 채점지 80행 (사람 점수와 비교해 판정기를 검증)
  2) 개선 1 최종(D3, 검사기 v4로 거름) 50개
  3) (있으면) 개선 2(D4) 50개
보내는 데이터는 시험 사례(직접 작성)와 그 힌트뿐이다. 후배 데이터는 넣지 않는다.
사용법: PYTHONPATH=experiments/judge python3 experiments/judge/build_judge_notebook.py experiments/judge/judge_hints.ipynb"""
import sys, json, csv, base64, os
import judge

tcs = {t["id"]: t for t in json.load(open("results/test_cases/test_cases_v1.json", encoding="utf-8"))["cases"]}
key = {k["번호"]: k for k in json.load(open("results/eval/blind_scoring_key.json", encoding="utf-8"))}
items = []
with open("results/eval/blind_scoring_sheet.csv", encoding="utf-8-sig") as f:
    for r in csv.DictReader(f):
        n = int(r["번호"])
        items.append({"id": f"blind{n:02d}", "case": r["사례"], "cond": key[n]["조건"], "set": "blind", "hint": r["힌트"]})
for name, path in (("D3", "results/eval/hint_ablation_d3v4_rows.json"), ("D4", "results/eval/hint_ablation_d4_rows.json")):
    if os.path.exists(path):
        for r in json.load(open(path, encoding="utf-8"))["rows"]:
            items.append({"id": f"{name}_{r['id']}", "case": r["id"], "cond": name, "set": name, "hint": r["hint"]})
for it in items:
    it["msgs"] = judge.messages(tcs[it["case"]], it["hint"])
json.dump([{k: v for k, v in it.items() if k != "msgs"} for it in items], open("experiments/judge/judge_items.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)

blob = base64.b64encode(json.dumps([{"id": it["id"], "msgs": it["msgs"]} for it in items], ensure_ascii=False).encode()).decode()
src = lambda s: s.splitlines(keepends=True)
cells = [
    {"cell_type": "markdown", "metadata": {}, "source": src(
        "# 개선 6번: LLM 판정기 (Groq gpt-oss-120b)\n\n블라인드 채점과 같은 기준(정확성·유용성·비유출 0~2)으로 힌트를 채점한다. "
        f"채점할 힌트 {len(items)}개(블라인드 80행 + 시스템 힌트). 키: 보안 비밀 `GROQ_API_KEY`. "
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
            r = client.chat.completions.create(model=MODEL, messages=msgs, temperature=0.0, max_completion_tokens=800, reasoning_effort='medium')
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
