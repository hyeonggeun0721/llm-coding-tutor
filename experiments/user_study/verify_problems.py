"""실험 문제 검증: 버그판은 실패하고(clang·gcc 모두), 정답판은 모든 테스트를 통과하는지, 튜터가 어떻게 진단하는지(모델 없이 1·2단계).
본 문제는 버그 2개를 차례로 고치는 과정도 확인한다(첫 번째 버그만 고친 중간판이 논리 오류로 판정되는지).
사용법: PYTHONPATH=src:experiments/tegcer:experiments/hint_quality python3 experiments/user_study/verify_problems.py"""
import os, sys, subprocess, tempfile
sys.path.insert(0, os.path.dirname(__file__))
from problems import PROBLEMS
import tutor


def run(cc, code, tests):
    d = tempfile.mkdtemp(); src, exe = os.path.join(d, "p.c"), os.path.join(d, "p")
    open(src, "w").write(code)
    cp = subprocess.run([cc, "-w", "-o", exe, src, "-lm"], capture_output=True, text=True)
    if cp.returncode:
        return "컴파일 실패"
    res = [subprocess.run([exe], input=i, capture_output=True, text=True, timeout=2).stdout == e for i, e in tests]
    return f"테스트 {sum(res)}/{len(res)}"


T = tutor.Tutor(load_models=False)
MID = {"P": ("sume", "sum"), "Q": ('printf("%d\\n", sum)\n', 'printf("%d\\n", sum);\n')}
ok = True
for k, p in PROBLEMS.items():
    print("=" * 60, k, p["title"])
    for cc in ("clang", "gcc"):
        b, f = run(cc, p["code"], p["tests"]), run(cc, p["fixed"], p["tests"])
        print(f"  {cc}: 버그판 {b} | 정답판 {f}")
        ok &= f == f"테스트 {len(p['tests'])}/{len(p['tests'])}" and b != f
    stages = [("버그판", p["code"])]
    if k in MID:
        stages.append(("첫 버그만 고침", p["code"].replace(*MID[k])))
    for name, code in stages:
        s = T.start(code, p["task"], p["tests"])
        print(f"  [{name}] {s.summary()}")
        for lv in (1, 2):
            print(f"    {lv}단계: {s.hint(lv)[:150]}".replace("\n", " / "))
print("\n검증", "통과" if ok else "실패")
