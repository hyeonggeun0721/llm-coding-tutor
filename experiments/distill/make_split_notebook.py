"""선생 힌트 만들기를 둘이 나눠 하기 위한 노트북 (2026-11-16, 김형근 결정: Groq 하루 한도 때문에 각자 자기 계정으로 절반씩 → 약 2일).
make_teacher_hints.ipynb에서 D5 판정 셀(셀 3)을 빼고 START·END를 정해 둔 사본을 만든다.
사용법: python3 experiments/distill/make_split_notebook.py <이름> <START> <END> [TEMP] [다시 만들 id 목록 json] [line]
  line: 선생 프롬프트에만 '첫 문장을 [진단]의 줄 번호로 시작' 규칙을 더한다 (2026-11-16 김형근 결정, 학생 학습 입력은 그대로)
  예) python3 experiments/distill/make_split_notebook.py ws 126 225  → experiments/distill/make_teacher_hints_ws.ipynb"""
import sys, json, copy

name, start, end = sys.argv[1], int(sys.argv[2]), int(sys.argv[3])
temp = float(sys.argv[4]) if len(sys.argv) > 4 else 0.0
only = json.load(open(sys.argv[5], encoding="utf-8")) if len(sys.argv) > 5 else None
line_rule = len(sys.argv) > 6 and sys.argv[6] == "line"
LINE_RULE = "\n7. 첫 문장은 [진단]에 나온 줄 번호로 시작한다. 'N번째 줄에서 …'처럼 쓴다."
nb = json.load(open("experiments/distill/make_teacher_hints.ipynb", encoding="utf-8"))
nb = copy.deepcopy(nb)
cells = [c for c in nb["cells"] if not "".join(c["source"]).startswith("# D5 힌트")]
for c in cells:
    if c["cell_type"] == "code":
        c["outputs"], c["execution_count"] = [], None
gen = next(c for c in cells if "START, END, TEMP" in "".join(c["source"]))
src = "".join(gen["source"]).replace("START, END, TEMP = 0, len(ITEMS), 0.0", f"START, END, TEMP = {start}, {end}, {temp}   # 담당 범위 ({name})")
if only is not None:
    src = src.replace("ONLY = None", f"ONLY_ORDER = {json.dumps(only)}  # 검사에서 떨어져 다시 만드는 {len(only)}개 (논리 오류 먼저)\nONLY = set(ONLY_ORDER)")
    # 다시 만들기는 목록 순서대로 (한도에 걸려도 논리 오류부터 확보). 중단되면 남은 개수를 알려 준다
    src = src.replace("for k in range(START, END):", "IDX = {it['id']: n for n, it in enumerate(ITEMS)}\nfor k in [IDX[i] for i in ONLY_ORDER]:")
    src = src.replace("print('중단 위치 START =', k); break", "print('중단: 남은', len(ONLY_ORDER) - ONLY_ORDER.index(it['id']), '개 — 다음 날 ONLY_ORDER에서 앞의 완료분을 지우고 다시'); break")
if line_rule:
    src = src.replace("OUT = []", "# 선생에게만 더하는 규칙 (학생 학습 입력에는 넣지 않는다)\nLINE_RULE = " + json.dumps(LINE_RULE, ensure_ascii=False)
                      + "\nfor it in ITEMS:\n    it['msgs'] = [dict(m, content=m['content'] + LINE_RULE) if m['role'] == 'system' else m for m in it['msgs']]\n\nOUT = []", 1)
    assert "LINE_RULE" in src
gen["source"] = src.splitlines(keepends=True)
cells[0]["source"] = [
    (f"# 증류용 선생 힌트 다시 만들기 — 검사에서 떨어진 {len(only)}개, TEMP {temp} ({name})\n" if only else f"# 증류용 선생 힌트 만들기 — 담당 범위 {start}~{end - 1}번 ({name})\n"), "\n",
    "Groq gpt-oss-120b로 학습 입력의 3단계 힌트를 만든다. 안내: `docs/handoff_distill_teacher.md`\n", "\n",
    "1. 왼쪽 🔑(보안 비밀)에 **자기 Groq 계정**의 키를 `GROQ_API_KEY`로 넣고 노트북 액세스를 켠다 (GPU 필요 없음, 기본 런타임).\n",
    "2. 셀을 위에서부터 실행한다. 마지막 셀이 하루 한도에 걸리면 `중단 위치 START = …`가 나온다.\n",
    "3. **파일 → 다운로드 → .ipynb**로 저장해 GitHub `experiments/distill/teacher_" + name + "_day1.ipynb`(다음 날은 day2)로 올린다.\n",
    "4. 다음 날 마지막 셀의 START를 그 중단 위치로 바꾸고(END는 그대로) 다시 실행한다.\n"]
nb["cells"] = cells
out = f"experiments/distill/make_teacher_hints_{name}.ipynb"
json.dump(nb, open(out, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print(out, "범위", start, end, "셀", len(cells))
