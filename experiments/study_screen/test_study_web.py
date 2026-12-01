# 웹 실험 화면(study_web.py)의 API를 모델 없이 시험한다 (작성: 김형근, 2026-11-16)
# 사용: python3 experiments/study_screen/test_study_web.py  (clang·flask 필요, GPU 불필요)
# --serve 를 붙이면 가짜 LLM으로 http://localhost:8000/ 화면을 띄운다 (모양 확인용).
import json, os, sys, tempfile
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
sys.path[:0] = [os.path.dirname(__file__), os.path.join(ROOT, "src"), os.path.join(ROOT, "experiments", "tegcer"),
                os.path.join(ROOT, "experiments", "user_study")]
import tutor, study_ui, study_web  # noqa: E402
from problems import PROBLEMS  # noqa: E402
from test_study_ui import FakeLLM  # noqa: E402  (test_study_ui 전체가 한 번 돌아 함께 확인된다)

T = tutor.Tutor(load_models=False, use_repair=True)
T.llm = FakeLLM()
d = tempfile.mkdtemp()
c = study_ui.StudyController(T, PROBLEMS, log_dir=d)
assign = study_ui.read_assignment(os.path.join(ROOT, "experiments/user_study/assignment.csv"))
app = study_web.create_app(c, assign)

if "--serve" in sys.argv:
    app.run(port=8000)
    sys.exit()

cl = app.test_client()
html = cl.get("/").get_data(as_text=True)
assert "P01" in html and "1차 본 문제" in html and "__PARTICIPANTS__" not in html
assert cl.get("/api/plan?participant=P01&phase=1차 본 문제").json["mode"] == "튜터"
s = cl.post("/api/start", json={"participant": "P01", "phase": "1차 본 문제"}).json
assert s["problem"] == "P" and s["limit"] == 600 and s["examples"] and s["next_phase"] == "1차 전이 문제", s
r = cl.post("/api/run", json={"code": s["code"]}).json
assert r["result"]["status"] == "compile_error" and "prog.c" in r["result"]["stderr"], r
h = [cl.post("/api/hint", json={"code": s["code"]}).json["hint"]["level"] for _ in range(3)]
assert h == [1, 2, 3], h
# 컴파일 오류를 고치고 힌트를 누르면 오류가 바뀌었다고 알려 준다(화면은 앞 힌트를 지움) → 다시 1단계
j = cl.post("/api/hint", json={"code": s["code"].replace("sume", "sum")}).json
assert j["changed"] and j["auto_ran"] and j["hint"]["level"] == 1, j
j = cl.post("/api/hint", json={"code": s["code"].replace("sume", "sum")}).json
assert not j["changed"] and not j["auto_ran"], j
good = s["code"].replace("sume", "sum").replace("sum / 3", "sum / 3.0")
r = cl.post("/api/run", json={"code": good}).json
assert r["solved"] and r["result"]["n_pass"] == r["result"]["n_tests"], r
cl.post("/api/end", json={"reason": "해결"}); cl.post("/api/end", json={"reason": "해결"})  # 두 번 눌러도 기록은 한 번
# 컴파일만 모드: 힌트 요청은 400, 실행 결과는 표로
s = cl.post("/api/start", json={"participant": "P01", "phase": "1차 전이 문제"}).json
assert s["mode"] == "컴파일만"
assert cl.post("/api/hint", json={"code": s["code"]}).status_code == 400
r = cl.post("/api/run", json={"code": s["code"]}).json["result"]
assert r["status"] != "compile_error" and any(t["kind"] != "pass" for t in r["tests"]), r
# 끝내지 않고 다음 문제를 시작하면 앞 문제가 '다음 문제로'로 기록된다
s = cl.post("/api/start", json={"participant": "P01", "phase": "2차 전이 문제"}).json
assert s["next_phase"] is None
cl.post("/api/end", json={"reason": "시간 종료"})
assert cl.get("/api/logs.zip").status_code == 200
ev = [json.loads(l)["event"] for l in open(os.path.join(d, "P01.jsonl"), encoding="utf-8")]
recs = [json.loads(l) for l in open(os.path.join(d, "P01.jsonl"), encoding="utf-8")]
assert ev.count("start") == 3 and ev.count("hint") == 5 and ev.count("end") == 3, ev
assert [r["reason"] for r in recs if r["event"] == "end"] == ["해결", "다음 문제로", "시간 종료"], recs
# 설문(2026-12-01): 올바른 답은 기록 파일에 event=survey로, 빠진 항목·없는 참가자는 400
assert cl.post("/api/survey", json={"participant": "P01", "kind": "pre", "answers": {"C 공부 기간(개월)": 9, "AI 도구 사용 빈도(1~5)": 3}}).status_code == 200
assert cl.post("/api/survey", json={"participant": "P01", "kind": "round1", "answers": {"이해 쉬움": 4, "스스로 고친 느낌": 5}}).status_code == 400
assert cl.post("/api/survey", json={"participant": "P01", "kind": "round1", "answers": {"이해 쉬움": 4, "스스로 고친 느낌": 5, "혼자 고칠 자신감": 3}}).status_code == 200
assert cl.post("/api/survey", json={"participant": "P01", "kind": "final", "answers": {"다음에 쓰고 싶은 도구": "튜터", "이유": "힌트가 단계별이라"}}).status_code == 200
assert cl.post("/api/survey", json={"participant": "P99", "kind": "pre", "answers": {}}).status_code == 400
sv = [json.loads(l) for l in open(os.path.join(d, "P01.jsonl"), encoding="utf-8") if '"survey"' in l]
assert [(r["kind"], r["tool"]) for r in sv] == [("pre", None), ("round1", "튜터"), ("final", None)], sv
assert cl.post("/api/start", json={"participant": "P02", "phase": "1차 전이 문제"}).json["tool"] == "ChatGPT"
cl.post("/api/end", json={"reason": "시간 종료"})
# 2026-12-01 이완석 점검 반영: 시작 전·종료 뒤 요청, 잘못된 참가자·단계, 진행 중 상태 불러오기
d2 = tempfile.mkdtemp()
c2 = study_ui.StudyController(T, PROBLEMS, log_dir=d2)
e2 = study_web.create_app(c2, assign).test_client()
assert e2.get("/api/plan?participant=P99&phase=1차 본 문제").status_code == 400
assert e2.get("/api/plan?participant=P01&phase=3차").status_code == 400
assert e2.post("/api/start", json={"participant": "P99", "phase": "1차 본 문제"}).status_code == 400
assert e2.post("/api/run", json={"code": "int main(){}"}).status_code == 409          # 시작 전 실행
assert e2.post("/api/hint", json={"code": "int main(){}"}).status_code == 409         # 시작 전 힌트
assert e2.post("/api/end", json={"reason": "해결"}).json["summary"] == "" and os.listdir(d2) == []  # 시작 전 종료는 기록 안 함
assert e2.get("/api/state").json == {"active": False}
s2 = e2.post("/api/start", json={"participant": "P03", "phase": "1차 본 문제"}).json
assert e2.post("/api/run", json={}).status_code == 400                                   # 코드 없음
e2.post("/api/run", json={"code": s2["code"]})
st = e2.get("/api/state").json
assert st["active"] and st["participant"] == "P03" and st["phase"] == "1차 본 문제" and st["code"] == s2["code"] and st["elapsed"] >= 0, st
e2.post("/api/end", json={"reason": "시간 종료"})
n_lines = len(open(os.path.join(d2, "P03.jsonl"), encoding="utf-8").readlines())
assert e2.post("/api/run", json={"code": s2["code"]}).status_code == 409                # 종료 뒤 실행(예전 탭)
assert e2.post("/api/hint", json={"code": s2["code"]}).status_code == 409
assert len(open(os.path.join(d2, "P03.jsonl"), encoding="utf-8").readlines()) == n_lines  # 기록에 더해지지 않음
assert e2.get("/api/state").json == {"active": False}
# 비밀번호: 로그인 전에는 화면 대신 로그인 창, API는 401. 맞히면 쿠키로 통과. 5번 틀리면 맞는 비밀번호도 거절
kc = study_web.create_app(c, assign, password="correct-horse").test_client()
assert "비밀번호" in kc.get("/").get_data(as_text=True) and "C 연습" in kc.get("/").get_data(as_text=True)
assert kc.get("/api/plan?participant=P01&phase=1차 본 문제").status_code == 401
assert kc.post("/login", data={"pw": "wrong"}).status_code == 401
assert kc.post("/login", data={"pw": "correct-horse"}).status_code == 302
assert kc.get("/api/plan?participant=P01&phase=1차 본 문제").status_code == 200
lc = study_web.create_app(c, assign, password="correct-horse").test_client()
for _ in range(5):
    lc.post("/login", data={"pw": "nope"})
r = lc.post("/login", data={"pw": "correct-horse"}); assert r.status_code == 401 and "잠겼" in r.get_data(as_text=True)
print("study_web OK:", ev)
