"""D5 평가 노트북 만들기: 지금 튜터 전체(숨은 수정 검증 + 컴파일 단계는 컴파일 오류만 + 검사기 v4 + 엄격 유출 규칙 + 3단계 규칙 6번
+ 유형별 기본 힌트(이완석) + clang 18 분류기)를 시험 사례 50개로 평가한다. D3 노트북을 바탕으로 파일 셀만 지금 src로 바꾼다.
사용법: python3 experiments/eval/build_d5_notebook.py"""
import json, copy

base = json.load(open("experiments/eval/hint_ablation_d3.ipynb", encoding="utf-8"))
nb = copy.deepcopy(base)
src = lambda t: t.splitlines(keepends=True)
wf = lambda name, path: src(f"%%writefile {name}\n" + open(path, encoding="utf-8").read())
for c in nb["cells"]:
    if c["cell_type"] == "code":
        c["outputs"], c["execution_count"] = [], None
cells = nb["cells"]
cells[0]["source"] = src("# D5 평가: 지금 튜터 전체 (데이터마이닝 텀프로젝트, 2026-11-16)\n\n"
                         "D3(개선 1 최종) 이후 바뀐 것: 컴파일 단계 숨은 수정은 컴파일 오류만 고침, 엄격 유출 규칙(`strict_leak.py`), 3단계 규칙 6번, "
                         "유형별 기본 힌트(`default_hints.py`, 이완석), 분류기 clang 18 재학습 모델. 시험 사례 50개, 채점은 v3·v4·v4+엄격.\n")
cells[1]["source"] = src(''.join(cells[1]["source"]).replace("!apt-get -qq install", "!apt-get -qq update > /dev/null; apt-get -qq install")
                         .replace("1g7RHLNSF2OOnlfrVnmUsaZxquIsumVzM", "1sFf5vKVqLazeNmdxtbACi3b7csBclQV8"))
cells[2]["source"] = wf("other_templates.py", "experiments/tegcer/other_templates.py")  # 2026-11-17: 1·2단계 템플릿 수정 반영
cells[4]["source"] = wf("hint_checker.py", "src/hint_checker.py")
cells[5]["source"] = wf("tutor.py", "src/tutor.py")
cells[6]["source"] = wf("hint_ablation.py", "experiments/eval/hint_ablation.py")
extra = [copy.deepcopy(cells[4]), copy.deepcopy(cells[4])]
extra[0]["source"] = wf("strict_leak.py", "src/strict_leak.py")
extra[1]["source"] = wf("default_hints.py", "src/default_hints.py")
cells[5:5] = extra
run = ''.join(cells[-1]["source"])
run = run.replace("print('SUMMARY_START')", """# v4 + 엄격 유출 규칙 채점 (2026-11-15 확정 기준을 규칙으로 옮긴 것)
TCD = {t['id']: t for t in TCS}
for r in ROWS:
    t = TCD[r['id']]
    rs = tutor.check_hint({'buggy_line': t['buggy_line'], 'fixed_lines': t['fixed_lines'], 'fix': [], 'code': t['code'], 'task': t['task']}, r['hint'])  # v5부터 과제 인용 예외(튜터 실행과 같은 조건)
    r['reasons_strict'], r['pass_strict'], r['leak_strict'] = rs, not rs, tutor.is_leak(rs)
print('SUMMARY_START')""")
run = run.replace("""    print(f"{c} 유출(v4) 사례: \"""", """    print(f"{c} (v4+엄격 채점) | 검사 통과 {sum(r['pass_strict'] for r in rs)}/{n} | 유출 {sum(r['leak_strict'] for r in rs)}/{n}")
    print(f"{c} 유출(v4) 사례: \"""")
cells[-1]["source"] = src(run)
json.dump(nb, open("experiments/eval/hint_ablation_d5.ipynb", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print([''.join(c["source"])[:30].replace("\n", " ") for c in cells])
