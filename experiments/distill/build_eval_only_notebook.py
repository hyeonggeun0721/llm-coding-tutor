"""증류 어댑터 평가만 (2026-11-17). seed 0 재학습 실행에서 학습·D5r은 끝났지만 브라우저 연결이 끊긴 동안 D6 출력이 저장되지 않았고
런타임도 GPU 사용 한도로 끊겼다. 다시 학습하지 않고 드라이브에 저장된 어댑터(models/distill_lora_seed0)를 불러와 D6만 다시 평가한다.
셀은 distill_train_eval.ipynb의 평가 셀을 그대로 쓰고, 튜터의 어댑터 경로만 드라이브로 바꾼다.
사용법: python3 experiments/distill/build_eval_only_notebook.py experiments/distill/distill_eval_d6_seed0.ipynb"""
import copy, json, sys

src = json.load(open("experiments/distill/distill_train_eval.ipynb", encoding="utf-8"))
C = src["cells"]
ADAPTER = "/content/drive/MyDrive/llm-coding-tutor/models/distill_lora_seed0"
s = lambda c: "".join(c["source"])
lines = lambda t: t.splitlines(keepends=True)
pip = copy.deepcopy(C[1])
ev = copy.deepcopy(C[5:16])  # 준비(clang·데이터) + 파일 쓰기 + 튜터 만들기 + D6 평가
init = [c for c in ev if "adapter='distill_lora'" in s(c)]
assert len(init) == 1
init[0]["source"] = lines(s(init[0]).replace("adapter='distill_lora'", f"adapter='{ADAPTER}'"))
for c in [pip] + ev:
    if c["cell_type"] == "code":
        c["outputs"], c["execution_count"] = [], None
md = {"cell_type": "markdown", "metadata": {}, "source": lines(
    "# 개선 4번: 증류 어댑터(seed 0) D6 평가만\n\n"
    "학습은 `distill_train_eval_seed0_run1.ipynb`에서 끝났고(손실 1.170 → 0.768) 어댑터는 드라이브 `models/distill_lora_seed0`에 있다. "
    "그 실행에서 D5r 결과는 저장됐지만 D6 출력은 연결이 끊긴 동안 사라져, 같은 어댑터로 D6만 다시 평가한다. 런타임: T4 GPU, 모두 실행, 약 30분.\n")}
nb = dict(src, cells=[md, pip] + ev)
json.dump(nb, open(sys.argv[1], "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print("셀", len(nb["cells"]), "→", sys.argv[1])
