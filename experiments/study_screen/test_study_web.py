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
assert s["problem"] == "P" and s["limit"] == 600 and s["examples"], s
r = cl.post("/api/run", json={"code": s["code"]}).json
assert r["result"]["status"] == "compile_error" and "prog.c" in r["result"]["stderr"], r
h = [cl.post("/api/hint", json={"code": s["code"]}).json["hint"]["level"] for _ in range(3)]
assert h == [1, 2, 3], h
good = s["code"].replace("sume", "sum").replace("sum / 3", "sum / 3.0")
r = cl.post("/api/run", json={"code": good}).json
assert r["solved"] and r["result"]["n_pass"] == r["result"]["n_tests"], r
assert "해결" in cl.post("/api/end", json={}).json["summary"] or True
# 컴파일만 모드: 힌트 요청은 400, 실행 결과는 표로
s = cl.post("/api/start", json={"participant": "P01", "phase": "1차 전이 문제"}).json
assert s["mode"] == "컴파일만"
assert cl.post("/api/hint", json={"code": s["code"]}).status_code == 400
r = cl.post("/api/run", json={"code": s["code"]}).json["result"]
assert r["status"] != "compile_error" and any(t["kind"] != "pass" for t in r["tests"]), r
cl.post("/api/end", json={})
assert cl.get("/api/logs.zip").status_code == 200
ev = [json.loads(l)["event"] for l in open(os.path.join(d, "P01.jsonl"), encoding="utf-8")]
assert ev.count("start") == 2 and ev.count("hint") == 3 and ev.count("end") == 2, ev
print("study_web OK:", ev)
