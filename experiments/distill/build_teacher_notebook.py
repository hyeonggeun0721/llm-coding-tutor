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
json.dump(nb, open("experiments/distill/make_teacher_hints.ipynb", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print(len(items), "개 →", "experiments/distill/make_teacher_hints.ipynb")
