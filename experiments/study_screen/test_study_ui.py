# 실험용 화면의 기록·단계 관리(StudyController)를 모델 없이 시험한다 (작성: 이완석, 2026-11-13)
# 사용: python3 experiments/study_screen/test_study_ui.py  (clang 필요, GPU·모델 불필요)
# 가짜 LLM으로 흐름만 확인한다. 힌트 내용의 품질은 확인하지 않는다.
import json, os, sys, tempfile
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
sys.path[:0] = [os.path.join(ROOT, "src"), os.path.join(ROOT, "experiments", "tegcer"), os.path.join(ROOT, "experiments", "user_study")]
import tutor, study_ui  # noqa: E402
from problems import PROBLEMS  # noqa: E402


class FakeLLM:
    def chat(self, msgs, max_new=200, sample=False, seed=0):
        if "버그가 있는 줄을 하나 찾아라" in msgs[0]["content"]:
            return "줄: 8\n설명: 시험", False
        if max_new == 900:  # 숨은 수정: 코드를 주지 않아 수정 실패 → 다른 경로로 넘어가야 함
            return "고친 코드 없음", False
        return "8번째 줄의 나눗셈을 다시 보세요. 두 수가 모두 정수이면 결과는 어떻게 될까요?", False


class Clock:
    def __init__(self): self.t = 1000.0
    def __call__(self): self.t += 7; return self.t


T = tutor.Tutor(load_models=False, use_repair=True)
T.llm = FakeLLM()
d = tempfile.mkdtemp()
c = study_ui.StudyController(T, PROBLEMS, log_dir=d, clock=Clock())
assign = study_ui.read_assignment(os.path.join(ROOT, "experiments/user_study/assignment.csv"))
assert study_ui.phase_plan(assign["P01"], "1차 본 문제") == ("P", "튜터")
assert study_ui.phase_plan(assign["P01"], "1차 전이 문제") == ("P2", "컴파일만")
assert study_ui.phase_plan(assign["P02"], "1차 본 문제") == ("P", "컴파일만")

# 1) 튜터 모드, 문제 P: 컴파일 오류(sume) → 힌트 1·2·3 → 다시 누르면 3에 머묾
code = c.begin("P01", "1차 본 문제", "P", "튜터")
r = c.run(code); assert "컴파일 오류" in r["text"] and "prog.c" in r["text"] and "/tmp" not in r["text"], r["text"]
levels = [c.hint(code)["level"] for _ in range(4)]
assert levels == [1, 2, 3, 3], levels
# 2) 이름 오타를 고치면 오류가 바뀌어(정수 나눗셈) 단계가 1로 돌아감. 실행 없이 힌트를 눌러도 먼저 실행된다
code2 = code.replace("sume", "sum")
h = c.hint(code2); assert h["level"] == 1 and h["path"] == "템플릿", h
h2 = c.hint(code2); h3 = c.hint(code2)
assert h3["level"] == 3 and h3["path"] in ("위치 찾기", "자동 진단", "기본 힌트"), h3
# 3) 정답 → 해결 기록
r = c.run(code2.replace("sum / 3", "sum / 3.0")); assert r["solved"], r["text"]
assert c.hint(code2.replace("sum / 3", "sum / 3.0"))["path"] == "통과"
c.end()
print(c.summary_line())
# 4) 컴파일만 모드: 힌트 불가
code = c.begin("P01", "1차 전이 문제", "P2", "컴파일만")
r = c.run(code); assert "출력이 다름" in r["text"], r["text"]
try:
    c.hint(code); raise AssertionError("컴파일만 모드에서 힌트가 나옴")
except RuntimeError:
    pass
c.end()
print(c.summary_line())
# 5) 기록 확인
recs = [json.loads(l) for l in open(os.path.join(d, "P01.jsonl"), encoding="utf-8")]
ev = [r["event"] for r in recs]
hints = [r for r in recs if r["event"] == "hint"]
assert ev[0] == "start" and ev.count("end") == 2 and "solved" in ev
assert all({"level", "sec", "path", "time", "elapsed"} <= set(h) for h in hints)
print("기록", len(recs), "줄 | 사건:", {e: ev.count(e) for e in dict.fromkeys(ev)})
print("힌트 경로:", [(h["level"], h["path"]) for h in hints])
print("통과")
