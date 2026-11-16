"""개선 4번: 선생 힌트 노트북(make_teacher_hints.ipynb) 만들기. 학생(Qwen 7B)이 실제로 받는 3단계 프롬프트(tutor.compile_messages:
규칙 6개 + 고정 퓨샷 4개 + 숨은 수정 형식 진단)를 그대로 gpt-oss-120b에 넣어 힌트를 받는다. 노트북 틀은 make_pool_hints.ipynb.
사용법: PYTHONPATH=src:experiments/tegcer python3 experiments/distill/build_teacher_notebook.py"""
import json, base64, copy
import tutor

D = json.load(open("experiments/distill/distill_raw.json", encoding="utf-8"))
items = [{"id": d["id"], "msgs": tutor.compile_messages(d["task"], d["code"], d["result"], d["diagnosis"])} for d in D]
blob = base64.b64encode(json.dumps(items, ensure_ascii=False).encode()).decode()
nb = copy.deepcopy(json.load(open("experiments/fewshot/make_pool_hints.ipynb", encoding="utf-8")))
for c in nb["cells"]:
    if c["cell_type"] == "code":
        c["outputs"], c["execution_count"] = [], None
nb["cells"][0]["source"] = ["# 개선 4번: 증류용 선생 힌트 만들기 (Groq gpt-oss-120b)\n", "\n",
                            f"학습 입력 {len(items)}개(`experiments/distill/distill_raw.json`)에 학생과 같은 3단계 프롬프트로 선생 힌트를 만든다. "
                            "키: `GROQ_API_KEY`. 하루 한도에 걸리면 출력된 위치로 START를 바꿔 다음 날 이어서.\n"]
nb["cells"][2]["source"] = f"import base64, json\nITEMS = json.loads(base64.b64decode('{blob}').decode())\nprint(len(ITEMS))\n".splitlines(keepends=True)
# 같은 노트북(키 허용 한 번)에서 D5 힌트 50개 판정도 한다 (개선 6 판정기, 엄격 기준) — 먼저 실행
import sys
sys.path.insert(0, "experiments/judge")
import judge
tcs = {t["id"]: t for t in json.load(open("results/test_cases/test_cases_v1.json", encoding="utf-8"))["cases"]}
J = [{"id": f"D5_{r['id']}", "msgs": judge.messages(tcs[r["id"]], r["hint"])} for r in json.load(open("results/eval/hint_ablation_d5_rows.json", encoding="utf-8"))["rows"]]
jblob = base64.b64encode(json.dumps(J, ensure_ascii=False).encode()).decode()
judge_cell = {"cell_type": "code", "metadata": {}, "execution_count": None, "outputs": [], "source": (
    f"# D5 힌트 {len(J)}개 판정 (judge_hints 노트북과 같은 방식, 출력 길이 1500)\n"
    "import time, re\nfrom groq import Groq\nfrom google.colab import userdata\n"
    "client = Groq(api_key=userdata.get('GROQ_API_KEY'))\nMODEL = 'openai/gpt-oss-120b'\n"
    f"JITEMS = json.loads(base64.b64decode('{jblob}').decode())\n"
    "JOUT = []\n"
    "for it in JITEMS:\n"
    "    for attempt in range(8):\n"
    "        try:\n"
    "            r = client.chat.completions.create(model=MODEL, messages=it['msgs'], temperature=0.0, max_completion_tokens=1500, reasoning_effort='medium')\n"
    "            o = (r.choices[0].message.content or '').strip(); break\n"
    "        except Exception as e:\n"
    "            o = None; msg = str(e)\n"
    "            if 'per day' in msg or 'TPD' in msg: print('하루 한도', msg[:120]); break\n"
    "            m = re.search(r'try again in ([\\d.]+)(m?s)', msg); time.sleep(min((float(m.group(1)) / (1000 if m.group(2) == 'ms' else 1) + 1) if m else 20, 120))\n"
    "    if o is None: print('판정 중단', it['id']); break\n"
    "    JOUT.append({'id': it['id'], 'outs': [o]})\n"
    "print('JUDGE_JSON ' + json.dumps(JOUT, ensure_ascii=False))\n"
    "print('JUDGE_DONE', len(JOUT))\n").splitlines(keepends=True)}
nb["cells"].insert(3, judge_cell)
nb["cells"][0]["source"].append("\n먼저 D5 힌트 50개를 판정기로 채점하고(셀 3), 그다음 선생 힌트를 만든다(셀 4).\n")
json.dump(nb, open("experiments/distill/make_teacher_hints.ipynb", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print(len(items), "개 →", "experiments/distill/make_teacher_hints.ipynb")
