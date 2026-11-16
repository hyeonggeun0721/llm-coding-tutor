"""선생 힌트 만들기를 둘이 나눠 하기 위한 노트북 (2026-11-16, 김형근 결정: Groq 하루 한도 때문에 각자 자기 계정으로 절반씩 → 약 2일).
make_teacher_hints.ipynb에서 D5 판정 셀(셀 3)을 빼고 START·END를 정해 둔 사본을 만든다.
사용법: python3 experiments/distill/make_split_notebook.py <이름> <START> <END>
  예) python3 experiments/distill/make_split_notebook.py ws 126 225  → experiments/distill/make_teacher_hints_ws.ipynb"""
import sys, json, copy

name, start, end = sys.argv[1], int(sys.argv[2]), int(sys.argv[3])
nb = json.load(open("experiments/distill/make_teacher_hints.ipynb", encoding="utf-8"))
nb = copy.deepcopy(nb)
cells = [c for c in nb["cells"] if not "".join(c["source"]).startswith("# D5 힌트")]
for c in cells:
    if c["cell_type"] == "code":
        c["outputs"], c["execution_count"] = [], None
gen = next(c for c in cells if "START, END, TEMP" in "".join(c["source"]))
src = "".join(gen["source"]).replace("START, END, TEMP = 0, len(ITEMS), 0.0", f"START, END, TEMP = {start}, {end}, 0.0   # 담당 범위 ({name})")
gen["source"] = src.splitlines(keepends=True)
cells[0]["source"] = [
    f"# 증류용 선생 힌트 만들기 — 담당 범위 {start}~{end - 1}번 ({name})\n", "\n",
    "Groq gpt-oss-120b로 학습 입력의 3단계 힌트를 만든다. 안내: `docs/handoff_distill_teacher.md`\n", "\n",
    "1. 왼쪽 🔑(보안 비밀)에 **자기 Groq 계정**의 키를 `GROQ_API_KEY`로 넣고 노트북 액세스를 켠다 (GPU 필요 없음, 기본 런타임).\n",
    "2. 셀을 위에서부터 실행한다. 마지막 셀이 하루 한도에 걸리면 `중단 위치 START = …`가 나온다.\n",
    "3. **파일 → 다운로드 → .ipynb**로 저장해 GitHub `experiments/distill/teacher_" + name + "_day1.ipynb`(다음 날은 day2)로 올린다.\n",
    "4. 다음 날 마지막 셀의 START를 그 중단 위치로 바꾸고(END는 그대로) 다시 실행한다.\n"]
nb["cells"] = cells
out = f"experiments/distill/make_teacher_hints_{name}.ipynb"
json.dump(nb, open(out, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print(out, "범위", start, end, "셀", len(cells))
