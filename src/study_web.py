"""후배 실험용 웹 화면 (2026-11-16, 김형근 요청: 백준 같은 웹사이트 형식).

이완석의 study_ui.py(ipywidgets 화면)는 그대로 두고, 같은 StudyController(실행·힌트 단계·기록)를 Flask 웹 페이지로 보여 준다.
기록 파일(study_logs/P01.jsonl)과 실험 절차는 study_ui.py와 같다.

Colab에서:
    import study_web
    study_web.launch(ctrl, ASSIGN)     # 새 탭으로 여는 링크가 나온다
화면: 위쪽 바(문제 제목·남은 시간), 접을 수 있는 진행자 칸, 왼쪽 문제(설명·예제 입출력), 오른쪽 코드 편집기·실행·힌트, 아래 채점 결과.
"""
import io, json, os, re, threading, zipfile
from datetime import datetime

import study_ui

LOCK = threading.Lock()  # 실행·힌트 요청은 한 번에 하나씩 (StudyController는 한 참가자용)
# 코드 편집기(CodeMirror 5.65.16, MIT). src/study_static/에 파일이 있으면 그것을, 없으면(Colab) CDN 주소로 보낸다.
STATIC = os.path.join(os.path.dirname(os.path.abspath(__file__)), "study_static")
CDN = "https://cdnjs.cloudflare.com/ajax/libs/codemirror/5.65.16/"
STATIC_CDN = {"codemirror.js": "codemirror.min.js", "codemirror.css": "codemirror.min.css",
              "clike.js": "mode/clike/clike.min.js", "matchbrackets.js": "addon/edit/matchbrackets.min.js"}


def run_payload(ctrl, run):
    """StudyController의 실행 결과를 화면용 구조로 바꾼다 (study_ui.format_run과 같은 정보)."""
    if run["status"] == "compile_error":
        return {"status": "compile_error", "stderr": study_ui.clean_stderr(run["stderr"]), "tests": [], "n_pass": 0, "n_tests": 0}
    tests = [{"kind": r["kind"], "input": r["input"], "expected": r["expected"], "actual": r.get("actual", "")} for r in run["tests"]]
    return {"status": run["status"], "stderr": "", "tests": tests, "n_pass": sum(t["kind"] == "pass" for t in tests), "n_tests": len(tests)}


def next_phase(phase):
    i = study_ui.PHASES.index(phase)
    return study_ui.PHASES[i + 1] if i + 1 < len(study_ui.PHASES) else None


MAX_TRIES = 5  # 비밀번호를 이만큼 틀리면 잠근다 (터널을 다시 켜면 풀림)


# 설문 항목 (docs/user_study/survey.md와 같은 문항, 2026-12-01 웹 화면으로 옮김)
SURVEY_FIELDS = {
    "pre": {"C 공부 기간(개월)": "months", "AI 도구 사용 빈도(1~5)": "likert"},
    "round1": {"이해 쉬움": "likert", "스스로 고친 느낌": "likert", "혼자 고칠 자신감": "likert"},
    "round2": {"이해 쉬움": "likert", "스스로 고친 느낌": "likert", "혼자 고칠 자신감": "likert"},
    "final": {"다음에 쓰고 싶은 도구": "choice", "이유": "text", "튜터에서 불편했던 점": "text", "하고 싶은 말": "text"},
}


def round_tool(assign_row, phase):
    """그 차수에 쓴 도구(튜터 / ChatGPT). 전이 문제는 같은 차수 본 문제의 도구."""
    return assign_row["1차 도구" if phase.startswith("1차") else "2차 도구"]


def create_app(ctrl, assignment, password=None):
    """password가 있으면 첫 화면에서 비밀번호를 받는다. 맞히면 그 브라우저에 무작위 로그인 쿠키를 준다(비밀번호 자체는 저장 안 함).
    5번 틀리면 이 서버는 더 이상 로그인을 받지 않는다."""
    import hashlib, hmac, secrets
    from flask import Flask, jsonify, request, send_file, Response, redirect
    app = Flask(__name__, static_folder=None)

    if password:
        pw_hash = hashlib.sha256(password.encode()).digest()
        tokens, state = set(), {"fails": 0}

        def login_page(msg=""):
            return Response(LOGIN.replace("__MSG__", msg), mimetype="text/html", status=401 if msg else 200)

        @app.before_request
        def check_login():
            if request.cookies.get("study_session") in tokens:
                return None
            if request.path == "/login" and request.method == "POST":
                return None
            if request.path.startswith("/api/"):
                return jsonify(error="로그인이 필요합니다. 새로고침 후 비밀번호를 넣으세요."), 401
            return login_page()

        @app.post("/login")
        def login():
            if state["fails"] >= MAX_TRIES:
                return login_page("비밀번호를 여러 번 틀려 잠겼습니다. 노트북에서 터널을 다시 켜세요.")
            given = hashlib.sha256(request.form.get("pw", "").encode()).digest()
            if not hmac.compare_digest(given, pw_hash):
                state["fails"] += 1
                left = MAX_TRIES - state["fails"]
                return login_page(f"비밀번호가 틀렸습니다. 남은 기회 {left}번." if left else "비밀번호를 여러 번 틀려 잠겼습니다. 노트북에서 터널을 다시 켜세요.")
            tok = secrets.token_urlsafe(32)
            tokens.add(tok)
            resp = redirect("/")
            resp.set_cookie("study_session", tok, httponly=True, secure=request.is_secure or request.headers.get("X-Forwarded-Proto") == "https",
                            samesite="Lax")
            return resp

    def elapsed():
        return round(ctrl.clock() - ctrl.t0, 1) if ctrl.t0 else 0

    @app.get("/")
    def index():
        return Response(PAGE.replace("__PARTICIPANTS__", json.dumps(sorted(assignment), ensure_ascii=False))
                        .replace("__PHASES__", json.dumps(study_ui.PHASES, ensure_ascii=False)), mimetype="text/html")

    @app.get("/static/<name>")
    def static_file(name):
        if name not in STATIC_CDN:
            return "", 404
        path = os.path.join(STATIC, name)
        return send_file(path) if os.path.exists(path) else redirect(CDN + STATIC_CDN[name])

    def bad(msg, code=400):
        return jsonify(error=msg), code

    def check_plan(who, phase):  # 2026-12-01 이완석 점검: 잘못된 참가자·단계는 500 대신 안내
        if who not in assignment:
            return "배정표에 없는 참가자입니다."
        if phase not in study_ui.PHASES:
            return "알 수 없는 단계입니다."
        return None

    def active():  # 지금 진행 중인 문제가 있는가 (시작 전·종료 뒤에는 실행·힌트를 받지 않는다)
        return ctrl.t0 is not None and not getattr(ctrl, "_ended", True)

    def problem_payload(who, phase, prob, mode, code):
        p = ctrl.problems[prob]
        limit = study_ui.LIMIT_SEC["전이 문제" if "전이" in phase else "본 문제"]
        return dict(code=code, title=p["title"], task=p["task"], mode=mode, limit=limit, problem=prob, participant=who, phase=phase,
                    next_phase=next_phase(phase), examples=[{"input": i, "output": o} for i, o in p["tests"]],
                    tool=round_tool(assignment[who], phase))

    @app.get("/api/state")
    def api_state():  # (이름을 state로 하면 로그인 잠금 state와 겹친다)
        """새로고침해도 진행 중인 문제를 이어서 보여 주기 위한 현재 상태 (2026-12-01)."""
        if not active():
            return jsonify(active=False)
        d = problem_payload(ctrl.participant, ctrl.phase, ctrl.problem_id, ctrl.mode, ctrl.last_code or ctrl.problems[ctrl.problem_id]["code"])
        return jsonify(active=True, elapsed=elapsed(), **d)

    @app.get("/api/plan")
    def plan():
        err = check_plan(request.args.get("participant"), request.args.get("phase"))
        if err:
            return bad(err)
        prob, mode = study_ui.phase_plan(assignment[request.args["participant"]], request.args["phase"])
        return jsonify(problem=prob, title=ctrl.problems[prob]["title"], mode=mode, repair=bool(getattr(ctrl.t, "use_repair", False)))

    @app.post("/api/start")
    def start():
        j = request.get_json(silent=True) or {}
        err = check_plan(j.get("participant"), j.get("phase"))
        if err:
            return bad(err)
        prob, mode = study_ui.phase_plan(assignment[j["participant"]], j["phase"])
        with LOCK:
            if ctrl.t0 is not None and not getattr(ctrl, "_ended", True):  # 끝내지 않고 다음 문제로 가면 먼저 기록
                ctrl.end(reason="다음 문제로")
            code = ctrl.begin(j["participant"], j["phase"], prob, mode)
            ctrl._ended = False
        return jsonify(**problem_payload(j["participant"], j["phase"], prob, mode, code))

    @app.post("/api/run")
    def run():
        code = (request.get_json(silent=True) or {}).get("code")
        with LOCK:
            if not active():
                return bad("지금 진행 중인 문제가 없습니다. 진행자를 불러 주세요.", 409)
            if not isinstance(code, str):
                return bad("코드가 비어 있습니다.")
            before = ctrl.sig
            r = ctrl.run(code)
            payload = run_payload(ctrl, ctrl.session.run)
            changed = ctrl.sig != before  # 고쳐서 오류가 바뀌면 화면의 예전 힌트를 지운다
        return jsonify(result=payload, solved=r["solved"], elapsed=r["elapsed"], changed=changed)

    @app.post("/api/hint")
    def hint():
        code = (request.get_json(silent=True) or {}).get("code")
        with LOCK:
            if not active():
                return bad("지금 진행 중인 문제가 없습니다. 진행자를 불러 주세요.", 409)
            if ctrl.mode != "튜터":
                return bad("이 단계에서는 힌트를 쓸 수 없습니다.")
            if not isinstance(code, str):
                return bad("코드가 비어 있습니다.")
            before, runs = ctrl.sig, ctrl.n_runs
            h = ctrl.hint(code)
            payload = run_payload(ctrl, ctrl.session.run)
            changed = ctrl.sig != before
            auto_ran = ctrl.n_runs != runs  # 실행을 누르지 않고 고친 코드로 힌트를 눌러 자동 실행됨
        return jsonify(hint=h, result=payload, elapsed=elapsed(), changed=changed, auto_ran=auto_ran)

    @app.post("/api/end")
    def end():
        j = request.get_json(silent=True) or {}
        with LOCK:
            if ctrl.t0 is None:  # 시작 전 종료는 기록하지 않는다(빈 기록 파일이 생기지 않게)
                return jsonify(summary="")
            if not getattr(ctrl, "_ended", False):  # 같은 문제를 두 번 기록하지 않는다
                ctrl.end(reason=j.get("reason", "진행자 종료"))
            ctrl._ended = True
        return jsonify(summary=ctrl.summary_line())

    @app.post("/api/survey")
    def survey():
        """설문(2026-12-01 김형근 요청: 웹 화면에서 설문). 참가자 기록 파일에 event=survey 한 줄로 남긴다.
        kind: pre(사전 질문, 1차 시작 전) / round1·round2(각 차 전이 문제 뒤 1~3번) / final(4~6번)"""
        j = request.get_json(silent=True) or {}
        who, kind, ans = j.get("participant"), j.get("kind"), j.get("answers") or {}
        if who not in assignment or kind not in SURVEY_FIELDS:
            return jsonify(error="참가자나 설문 종류가 올바르지 않습니다."), 400
        clean = {}
        for k, typ in SURVEY_FIELDS[kind].items():
            v = ans.get(k)
            if typ == "likert" and v not in (1, 2, 3, 4, 5):
                return jsonify(error=f"'{k}' 항목을 골라 주세요."), 400
            if typ == "months" and not (isinstance(v, (int, float)) and 0 <= v <= 240):
                return jsonify(error="C 공부 기간을 개월 수로 적어 주세요."), 400
            if typ == "choice" and v not in ("튜터", "ChatGPT", "상관없음"):
                return jsonify(error="다음에 쓸 도구를 골라 주세요."), 400
            clean[k] = str(v or "")[:500] if typ == "text" else v
        phase = {"round1": "1차 전이 문제", "round2": "2차 전이 문제"}.get(kind)
        rec = {"participant": who, "event": "survey", "kind": kind, "tool": round_tool(assignment[who], phase) if phase else None,
               "time": datetime.now().isoformat(timespec="seconds"), "answers": clean}
        with LOCK:
            os.makedirs(ctrl.log_dir, exist_ok=True)
            with open(os.path.join(ctrl.log_dir, f"{who}.jsonl"), "a", encoding="utf-8") as f:
                f.write(json.dumps(rec, ensure_ascii=False) + "\n")
        return jsonify(ok=True)

    @app.post("/api/repair")
    def repair():
        ctrl.t.use_repair = bool(request.get_json()["on"])
        return jsonify(repair=ctrl.t.use_repair)

    @app.get("/api/logs.zip")
    def logs():
        buf = io.BytesIO()
        with zipfile.ZipFile(buf, "w") as z:
            for f in sorted(os.listdir(ctrl.log_dir)):
                z.write(os.path.join(ctrl.log_dir, f), f)
        buf.seek(0)
        return send_file(buf, mimetype="application/zip", as_attachment=True, download_name="study_logs.zip")

    return app


def launch(ctrl, assignment, port=8000, show=True, password=None):
    """Colab: 백그라운드로 서버를 띄우고 새 탭 링크를 보여 준다.
    다시 실행하면(파일을 고친 뒤 importlib.reload 포함) 서버는 그대로 두고 화면 코드만 새것으로 바꾼다."""
    import builtins, logging
    logging.getLogger("werkzeug").setLevel(logging.ERROR)
    app = create_app(ctrl, assignment, password=password)
    servers = builtins.__dict__.setdefault("_study_web_servers", {})  # reload해도 남도록 모듈 밖에 둔다
    if port in servers:
        servers[port]["app"] = app
        servers[port]["password"] = password
    else:
        holder = servers[port] = {"app": app, "password": password}
        from werkzeug.serving import run_simple
        wsgi = lambda env, start: holder["app"](env, start)
        threading.Thread(target=lambda: run_simple("0.0.0.0", port, wsgi, threaded=True, use_reloader=False), daemon=True).start()
    if not show:
        return app
    try:
        from google.colab.output import serve_kernel_port_as_window
        serve_kernel_port_as_window(port, path="/", anchor_text="▶ 실험 화면 열기 (새 탭)")
    except ImportError:
        print(f"http://localhost:{port}/")
    return app


import builtins as _b
TUNNEL = _b.__dict__.setdefault("_study_web_tunnel", {})  # reload해도 켜 둔 터널을 끌 수 있게 모듈 밖에 둔다


def refresh(ctrl, assignment, port=8000):
    """study_web.py를 고친 뒤 터널 주소·비밀번호는 그대로 두고 화면만 새 코드로 바꾼다 (importlib.reload 다음에 부른다).
    진행자는 다시 로그인해야 한다."""
    import builtins
    holder = builtins.__dict__.get("_study_web_servers", {}).get(port)
    if not holder:
        raise RuntimeError("켜진 서버가 없습니다. tunnel()로 먼저 켜세요.")
    launch(ctrl, assignment, port=port, show=False, password=holder.get("password") or get_password())
    print("화면을 새 코드로 바꿨습니다. 주소는 그대로, 비밀번호를 다시 넣으세요:", TUNNEL.get("url", "(주소는 앞 출력 참고)"))


def get_password():
    """비밀번호를 읽는 곳 (먼저 찾은 것 사용). 노트북·GitHub에는 절대 적지 않는다.
    1) Colab 왼쪽 열쇠(🔑 보안 비밀)의 STUDY_PASSWORD  2) 환경 변수 STUDY_PASSWORD  3) 현재 폴더 .env 파일의 STUDY_PASSWORD=...
    4) 모두 없으면 입력 칸(getpass, 화면에 안 보임)."""
    try:
        from google.colab import userdata
        pw = userdata.get("STUDY_PASSWORD")
        if pw:
            return pw
    except Exception:
        pass
    if os.environ.get("STUDY_PASSWORD"):
        return os.environ["STUDY_PASSWORD"]
    if os.path.exists(".env"):
        for line in open(".env", encoding="utf-8"):
            k, _, v = line.strip().partition("=")
            if k.strip() == "STUDY_PASSWORD" and v.strip():
                return v.strip().strip('"').strip("'")
    import getpass
    return getpass.getpass("실험 화면 비밀번호: ")


def tunnel(ctrl, assignment, port=8000, password=None, sandbox_on=True):
    """공개 주소로 실험 화면을 연다 (Colab 프록시 주소는 새 탭에서 404가 나서, 2026-11-16 김형근 결정).
    Cloudflare 무료 임시 터널(가입 없음)로 https 주소를 만들고, 비밀번호를 맞힌 브라우저만 쓰게 한다(5번 틀리면 잠김).
    학생 코드는 sandbox.py로 격리해 실행한다. 실험할 때만 켜고, 끝나면 stop_tunnel()로 끈다."""
    import re as _re, subprocess, time, urllib.request
    password = password or get_password()
    if len(password) < 8:
        raise ValueError("비밀번호는 8자 이상으로 정하세요.")
    if sandbox_on:
        import sandbox
        sandbox.setup(protect=(ctrl.log_dir,))
    launch(ctrl, assignment, port=port, show=False, password=password)
    stop_tunnel()
    exe = "/usr/local/bin/cloudflared"
    if not os.path.exists(exe):
        url = "https://github.com/cloudflare/cloudflared/releases/latest/download/cloudflared-linux-amd64"
        urllib.request.urlretrieve(url, exe)
        os.chmod(exe, 0o755)
    proc = subprocess.Popen([exe, "tunnel", "--no-autoupdate", "--url", f"http://localhost:{port}"],
                            stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
    TUNNEL["proc"] = proc
    found, t0 = None, time.time()
    while time.time() - t0 < 60 and not found:
        line = proc.stdout.readline()
        m = _re.search(r"https://[a-z0-9-]+\.trycloudflare\.com", line or "")
        found = m.group(0) if m else None
    if not found:
        raise RuntimeError("터널 주소를 받지 못했습니다. 셀을 다시 실행해 보세요.")
    threading.Thread(target=lambda: [None for _ in proc.stdout], daemon=True).start()  # 출력이 막히지 않게 계속 읽음
    TUNNEL["url"] = found
    print("실험 화면 주소 (진행자 노트북 크롬에서 열고 비밀번호 입력, 1분쯤 지나야 열릴 수 있음):\n" + found)
    print("실험이 끝나면: study_web.stop_tunnel()")
    return found


def stop_tunnel():
    p = TUNNEL.pop("proc", None)
    if p and p.poll() is None:
        p.terminate()
        print("터널을 껐습니다.")


LOGIN = r"""<!doctype html><html lang="ko"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>C 연습 · 진행자 로그인</title>
<style>body{margin:0;min-height:100vh;display:flex;align-items:center;justify-content:center;background:#f5f6f8;font-family:system-ui,"Noto Sans KR",sans-serif}
form{background:#fff;border:1px solid #e5e7eb;border-radius:12px;padding:28px;width:min(360px,calc(100% - 32px));box-shadow:0 10px 30px rgba(0,0,0,.06)}
h1{font-size:20px;margin:0 0 4px;color:#0076c0}p{color:#6b7280;font-size:14px;margin:0 0 16px}
input{width:100%;box-sizing:border-box;font:inherit;padding:10px 12px;border:1px solid #d1d5db;border-radius:8px;margin-bottom:12px}
button{width:100%;font:inherit;font-weight:600;padding:10px;border:0;border-radius:8px;background:#0076c0;color:#fff;cursor:pointer}
.err{color:#dd4124;font-size:14px;margin:0 0 12px}</style></head>
<body><form method="post" action="login"><h1>C 연습</h1><p>진행자 비밀번호를 입력하세요.</p><div class="err">__MSG__</div>
<input type="password" name="pw" autofocus autocomplete="current-password" placeholder="비밀번호"><button>들어가기</button></form></body></html>"""


PAGE = r"""<!doctype html>
<html lang="ko">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>C 연습</title>
<link href="https://fonts.googleapis.com/css2?family=Noto+Sans+KR:wght@400;500;700&family=JetBrains+Mono:wght@400;600&display=swap" rel="stylesheet">
<link rel="stylesheet" href="static/codemirror.css">
<script src="static/codemirror.js"></script>
<script src="static/clike.js"></script>
<script src="static/matchbrackets.js"></script>
<style>
:root{--blue:#0076c0;--blue-d:#005a94;--line:#e5e7eb;--muted:#6b7280;--bg:#f5f6f8;--ok:#009874;--ok-bg:#e8f7f2;--bad:#dd4124;--bad-bg:#fdecea;--warn:#e67700;--card:#fff}
*{box-sizing:border-box}
body{margin:0;font-family:"Noto Sans KR",system-ui,sans-serif;background:var(--bg);color:#1f2937;font-size:15px}
header{background:var(--blue);color:#fff;height:52px;display:flex;align-items:center;padding:0 20px;gap:16px}
header .logo{font-weight:700;font-size:18px;letter-spacing:-.3px}
header .crumb{opacity:.85;font-size:14px}
header .spacer{flex:1}
#timer{font-family:"JetBrains Mono",monospace;font-size:18px;font-weight:600;background:rgba(255,255,255,.15);padding:4px 12px;border-radius:6px}
#timer.over{background:var(--bad)}
#facToggle{background:transparent;border:1px solid rgba(255,255,255,.5);color:#fff;border-radius:6px;padding:5px 10px;cursor:pointer;font:inherit;font-size:13px}
#fac{background:#fff8e6;border-bottom:1px solid #f3d38a;padding:12px 20px;display:flex;flex-wrap:wrap;gap:10px;align-items:center;font-size:14px}
#fac.hidden{display:none}
#fac select,#fac button{font:inherit;padding:6px 10px;border:1px solid #d1d5db;border-radius:6px;background:#fff}
#fac button.primary{background:var(--blue);color:#fff;border-color:var(--blue)}
#fac .plan{color:#7c5800}
#fac .summary{flex-basis:100%;font-family:"JetBrains Mono",monospace;font-size:13px;color:#374151}
main{display:grid;grid-template-columns:minmax(320px,5fr) 7fr;gap:16px;padding:16px 20px;max-width:1500px;margin:0 auto}
.panel{background:var(--card);border:1px solid var(--line);border-radius:8px}
.problem{padding:20px 24px;overflow:auto;max-height:calc(100vh - 120px)}
.problem h1{font-size:24px;margin:0 0 4px}
.problem .meta{color:var(--muted);font-size:13px;margin-bottom:16px}
.problem h2{font-size:17px;color:var(--blue);border-bottom:2px solid var(--blue);padding-bottom:6px;margin:22px 0 10px;display:inline-block}
.problem p{line-height:1.75;margin:0}
.ex{display:grid;grid-template-columns:1fr 1fr;gap:12px;margin-top:6px}
.ex h3{font-size:14px;margin:0 0 6px;color:#374151}
pre.io{margin:0;background:#f8f9fa;border:1px solid var(--line);border-radius:6px;padding:10px 12px;font-family:"JetBrains Mono",monospace;font-size:14px;white-space:pre-wrap;min-height:40px}
.right{display:flex;flex-direction:column;gap:12px;min-width:0}
.editor{overflow:hidden}
.editor .bar{display:flex;align-items:center;justify-content:space-between;padding:8px 12px;border-bottom:1px solid var(--line);font-size:13px;color:var(--muted)}
.CodeMirror{height:340px;font-family:"JetBrains Mono",monospace;font-size:14.5px}
.actions{display:flex;gap:10px;padding:10px 12px;border-top:1px solid var(--line);align-items:center}
.btn{font:inherit;font-weight:500;border:0;border-radius:6px;padding:9px 22px;cursor:pointer}
.btn:disabled{opacity:.5;cursor:default}
.btn.run{background:var(--blue);color:#fff}.btn.run:hover:not(:disabled){background:var(--blue-d)}
.btn.hint{background:#fff;color:var(--blue);border:1px solid var(--blue)}.btn.hint:hover:not(:disabled){background:#eef6fc}
.actions .kbd{margin-left:auto;color:var(--muted);font-size:12px}
.notice{font-size:13.5px;color:#7c5800;background:#fff8e6;border:1px solid #f3d38a;border-radius:6px;padding:6px 12px}
.notice:empty{display:none}
.notice .gpt{display:inline-block;margin:0 2px;padding:2px 10px;border-radius:5px;background:#10a37f;color:#fff;font-weight:600;text-decoration:none}
.notice .gpt:hover{background:#0d8a6b}
.hints{display:flex;flex-direction:column;gap:8px}
.hcard{background:#fff;border:1px solid var(--line);border-left:4px solid var(--blue);border-radius:8px;padding:12px 14px;line-height:1.7}
.hcard .lv{display:inline-block;font-size:12px;font-weight:700;color:#fff;background:var(--blue);border-radius:999px;padding:1px 10px;margin-bottom:6px}
.hcard.l2{border-left-color:#7c3aed}.hcard.l2 .lv{background:#7c3aed}
.hcard.l3{border-left-color:#db2777}.hcard.l3 .lv{background:#db2777}
.hcard .note{color:var(--muted);font-size:12px;margin-left:6px}
.loading{display:flex;gap:10px;align-items:center;color:var(--muted)}
.spin{width:16px;height:16px;border:2px solid #cbd5e1;border-top-color:var(--blue);border-radius:50%;animation:s 1s linear infinite}
@keyframes s{to{transform:rotate(360deg)}}
.result{padding:14px 16px}
.result h2{font-size:15px;margin:0 0 10px}
.verdict{font-weight:700;font-size:16px;padding:10px 14px;border-radius:6px;margin-bottom:10px}
.verdict.ok{background:var(--ok-bg);color:var(--ok)}
.verdict.bad{background:var(--bad-bg);color:var(--bad)}
.verdict.ce{background:#fff4e5;color:var(--warn)}
pre.ce{margin:0;background:#1f2937;color:#f9fafb;border-radius:6px;padding:12px;font-family:"JetBrains Mono",monospace;font-size:13px;white-space:pre-wrap;overflow:auto}
table{width:100%;border-collapse:collapse;font-size:14px}
th,td{border-bottom:1px solid var(--line);padding:8px;text-align:left;vertical-align:top}
th{color:var(--muted);font-weight:500;font-size:13px}
td pre{margin:0;font-family:"JetBrains Mono",monospace;font-size:13px;white-space:pre-wrap}
.tag{font-size:12px;font-weight:700;padding:2px 8px;border-radius:999px;white-space:nowrap}
.tag.pass{background:var(--ok-bg);color:var(--ok)}.tag.fail{background:var(--bad-bg);color:var(--bad)}
.empty{color:var(--muted);font-size:14px}
.autonote{font-size:12.5px;color:var(--muted);background:#f3f4f6;border-radius:6px;padding:6px 10px;margin-bottom:8px}
.wait{padding:60px 24px;text-align:center;color:var(--muted)}
#done{position:fixed;inset:0;background:rgba(17,24,39,.45);display:flex;align-items:center;justify-content:center;z-index:50}
#done.hidden{display:none}
#done .box{background:#fff;border-radius:12px;padding:28px 32px;max-width:440px;width:calc(100% - 32px);text-align:center;box-shadow:0 20px 50px rgba(0,0,0,.25)}
#done h2{margin:0 0 8px;font-size:22px}#done h2.ok{color:var(--ok)}#done h2.time{color:var(--bad)}
#done p{color:var(--muted);margin:0 0 20px;line-height:1.6}
#done .row{display:flex;gap:10px;justify-content:center;flex-wrap:wrap}
#survey{position:fixed;inset:0;background:rgba(17,24,39,.45);display:flex;align-items:center;justify-content:center;z-index:60}
#survey.hidden{display:none}
#survey .box{background:#fff;border-radius:12px;padding:24px 28px;max-width:580px;width:calc(100% - 32px);max-height:calc(100vh - 40px);overflow:auto;box-shadow:0 20px 50px rgba(0,0,0,.25)}
#survey h2{margin:0 0 6px;font-size:20px}#survey .sub{color:var(--muted);margin:0 0 16px;font-size:14px;line-height:1.6}
#survey .q{margin:0 0 16px}#survey .q>div:first-child{font-weight:500;margin-bottom:8px}
#survey .opts{display:flex;gap:6px;flex-wrap:wrap}
#survey .opts label{border:1px solid var(--line);border-radius:8px;padding:6px 10px;cursor:pointer;font-size:13.5px;display:flex;gap:6px;align-items:center}
#survey .opts label:has(input:checked){border-color:var(--blue);background:#e8f2fa}
#survey input[type=number],#survey textarea{font:inherit;border:1px solid #d1d5db;border-radius:6px;padding:6px 10px}
#survey textarea{width:100%;min-height:54px;resize:vertical}
#survey .err{color:var(--bad);font-size:14px;min-height:20px;margin:4px 0 10px}
#survey .row{display:flex;gap:10px;justify-content:flex-end;align-items:center}
#survey .skip{background:none;border:0;color:var(--muted);font:inherit;font-size:12.5px;cursor:pointer;text-decoration:underline;margin-right:auto}
@media (max-width:900px){main{grid-template-columns:1fr}.problem{max-height:none}}
</style>
</head>
<body>
<header>
  <span class="logo">C 연습</span><span class="crumb" id="crumb">시작 전</span>
  <span class="spacer"></span>
  <span id="timer">--:--</span>
  <button id="facToggle">진행자</button>
</header>
<div id="fac">
  <b>진행자</b>
  <select id="who"></select><select id="phase"></select>
  <span class="plan" id="plan"></span>
  <label><input type="checkbox" id="repair"> 숨은 수정</label>
  <button class="primary" id="startBtn">시작</button>
  <button id="endBtn" disabled>종료·기록</button>
  <a href="api/logs.zip"><button>기록 내려받기</button></a>
  <span class="summary" id="summary"></span>
</div>
<div id="survey" class="hidden"><div class="box"><h2 id="svTitle"></h2><p class="sub" id="svSub"></p><div id="svForm"></div>
  <div class="err" id="svErr"></div><div class="row"><button class="skip" id="svSkip">건너뛰기 (진행자용)</button><button class="btn run" id="svOk">제출</button></div></div></div>
<div id="done" class="hidden"><div class="box"><h2 id="doneTitle"></h2><p id="doneMsg"></p><div class="row" id="doneBtns"></div></div></div>
<main>
  <section class="panel problem" id="problem"><div class="wait">진행자가 시작하면 문제가 나타납니다.</div></section>
  <section class="right">
    <div class="panel editor">
      <div class="bar"><span>C · main.c</span><span id="mode"></span></div>
      <textarea id="code"></textarea>
      <div class="actions">
        <button class="btn run" id="runBtn" disabled>실행</button>
        <button class="btn hint" id="hintBtn" disabled>힌트</button>
        <span class="notice" id="notice"></span>
        <span class="kbd">Ctrl + Enter: 실행</span>
      </div>
    </div>
    <div class="hints" id="hints"></div>
    <div class="panel result"><h2>실행 결과</h2><div id="result"><div class="empty">코드를 실행하면 결과가 여기에 나옵니다.</div></div></div>
  </section>
</main>
<script>
function plainEditor(t){t.style.cssText='width:100%;height:340px;border:0;padding:10px;font:14px monospace';  // 편집기 파일을 못 받으면 기본 입력창
  return {getValue:()=>t.value,setValue:v=>t.value=v,focus:()=>t.focus(),setOption:(k,v)=>{if(k==='readOnly')t.readOnly=!!v}}}
const P=__PARTICIPANTS__, PH=__PHASES__;
const $=id=>document.getElementById(id);
const esc=s=>String(s??'').replace(/[&<>]/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;'}[c]));
const LOST='서버 연결이 끊겼어요. 진행자를 불러 주세요.';  // 2026-12-01: 터널이 끊기면 HTML 오류 페이지가 와서 JSON 오류가 그대로 보이던 것
const api=async(u,b)=>{let r;try{r=await fetch(u,b===undefined?{}:{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(b)})}catch(e){throw new Error(LOST)}
  let j;try{j=await r.json()}catch(e){throw new Error(r.status===401?'로그인이 풀렸어요. 진행자를 불러 주세요.':LOST)}
  if(!r.ok)throw new Error(j.error||LOST);return j};
const cm=window.CodeMirror?CodeMirror.fromTextArea($('code'),{mode:'text/x-csrc',lineNumbers:true,indentUnit:4,tabSize:4,matchBrackets:true,readOnly:'nocursor',
  extraKeys:{'Ctrl-Enter':()=>run(),'Cmd-Enter':()=>run(),Tab:c=>c.replaceSelection('    ')}}):plainEditor($('code'));
P.forEach(p=>$('who').add(new Option(p,p)));PH.forEach(p=>$('phase').add(new Option(p,p)));
let mode=null,limit=0,t0=0,tick=null,busy=false,ended=true,nextPhase=null,curPhase=null,curTool=null;
// ---- 설문 (2026-12-01): 1차 시작 전 사전 질문, 각 차 전이 문제 뒤 1~3번, 마지막에 4~6번. 답은 참가자 기록 파일에 남는다
const AGREE=['전혀 아니다','아니다','보통이다','그렇다','매우 그렇다'],FREQ=['전혀 안 씀','가끔','보통','자주','거의 매번'];
const radios=(n,labels)=>'<div class="opts">'+labels.map((l,i)=>`<label><input type="radio" name="${n}" value="${i+1}">${i+1} ${l}</label>`).join('')+'</div>';
const SV={
  pre:{title:'시작하기 전에',sub:'두 가지만 답해 주세요. 이름은 적지 않아요.',
    html:()=>`<div class="q"><div>C를 공부한 기간</div>약 <input type="number" id="sv_m" min="0" max="240" style="width:80px"> 개월</div>
      <div class="q"><div>평소 ChatGPT 같은 AI 도구로 코딩 도움을 받는 빈도</div>${radios('sv_f',FREQ)}</div>`,
    get:()=>({'C 공부 기간(개월)':$('sv_m').value===''?null:Number($('sv_m').value),'AI 도구 사용 빈도(1~5)':Number((document.querySelector('[name=sv_f]:checked')||{}).value)||null})},
  round:{title:'방금 쓴 도구에 대해',sub:'',
    html:()=>['도구의 도움(힌트나 답변)이 이해하기 쉬웠다','버그를 내가 스스로 찾아 고쳤다고 느낀다','비슷한 오류가 다시 나오면 혼자 고칠 수 있을 것 같다']
      .map((q,i)=>`<div class="q"><div>${i+1}. ${q}</div>${radios('sv_r'+i,AGREE)}</div>`).join(''),
    get:()=>Object.fromEntries(['이해 쉬움','스스로 고친 느낌','혼자 고칠 자신감'].map((k,i)=>[k,Number((document.querySelector(`[name=sv_r${i}]:checked`)||{}).value)||null]))},
  final:{title:'마지막 질문',sub:'모든 문제가 끝났어요. 수고했어요!',
    html:()=>`<div class="q"><div>4. 다음 과제에서 하나만 쓸 수 있다면 어느 쪽을 쓰겠어요?</div><div class="opts">${['튜터','ChatGPT','상관없음'].map(v=>`<label><input type="radio" name="sv_p" value="${v}">${v}</label>`).join('')}</div>
      <textarea id="sv_why" placeholder="이유를 한 줄로 적어 주세요"></textarea></div>
      <div class="q"><div>5. 튜터의 힌트에서 불편했거나 헷갈렸던 점이 있었나요?</div><textarea id="sv_bad"></textarea></div>
      <div class="q"><div>6. 그 밖에 하고 싶은 말이 있으면 적어 주세요.</div><textarea id="sv_etc"></textarea></div>`,
    get:()=>({'다음에 쓰고 싶은 도구':(document.querySelector('[name=sv_p]:checked')||{}).value||null,'이유':$('sv_why').value,'튜터에서 불편했던 점':$('sv_bad').value,'하고 싶은 말':$('sv_etc').value})}};
function askSurvey(kind,tool){const d=SV[kind.startsWith('round')?'round':kind];
  $('svTitle').textContent=d.title;
  $('svSub').textContent=kind.startsWith('round')?`방금 본 문제에서 쓴 도구(${tool==='튜터'?'튜터 — 힌트 버튼':'ChatGPT'})를 떠올리며 답해 주세요. 1 전혀 아니다 ~ 5 매우 그렇다`:d.sub;
  $('svForm').innerHTML=d.html();$('svErr').textContent='';$('survey').classList.remove('hidden');
  return new Promise(res=>{
    $('svOk').onclick=async()=>{try{await api('api/survey',{participant:$('who').value,kind,answers:d.get()});$('survey').classList.add('hidden');res(true)}
      catch(e){$('svErr').textContent=e.message}};
    $('svSkip').onclick=()=>{if(confirm('설문을 건너뛸까요? (진행자만 누르세요)')){$('survey').classList.add('hidden');res(false)}}})}
async function showPlan(){try{const j=await api(`api/plan?participant=${encodeURIComponent($('who').value)}&phase=${encodeURIComponent($('phase').value)}`);
  $('plan').textContent=`문제 ${j.problem} (${j.title}) · ${j.mode} 모드`;$('repair').checked=j.repair}catch(e){$('plan').textContent='⚠ '+e.message}}
$('who').onchange=$('phase').onchange=showPlan;showPlan();
$('repair').onchange=()=>api('api/repair',{on:$('repair').checked});
$('facToggle').onclick=()=>$('fac').classList.toggle('hidden');
function timer(){const left=limit-(Date.now()-t0)/1000,a=Math.abs(left),m=Math.floor(a/60),s=Math.floor(a%60);
  $('timer').textContent=(left<0?'+':'')+String(m).padStart(2,'0')+':'+String(s).padStart(2,'0');$('timer').classList.toggle('over',left<0);
  if(left<0&&!ended&&!busy)finish('시간 종료')}  // 제한 시간이 끝나면 그 문제를 닫고 기록한다
$('startBtn').onclick=async()=>{if($('phase').value==='1차 본 문제'){$('fac').classList.add('hidden');await askSurvey('pre')}begin($('phase').value)};
async function begin(phase){$('phase').value=phase;showPlan();$('done').classList.add('hidden');
  let j;try{j=await api('api/start',{participant:$('who').value,phase})}
  catch(e){$('fac').classList.remove('hidden');$('summary').textContent='⚠ 시작하지 못했어요: '+e.message;return}  // 2026-12-01: 시작 실패를 진행자 칸에 표시
  render(j,0)}
function render(j,elapsedSec){const phase=j.phase;$('who').value=j.participant;$('phase').value=phase;showPlan();
  mode=j.mode;limit=j.limit;nextPhase=j.next_phase;curPhase=phase;curTool=j.tool;ended=false;t0=Date.now()-elapsedSec*1000;clearInterval(tick);tick=setInterval(timer,500);timer();
  $('crumb').textContent=`${$('phase').value}`;
  // 컴파일만 모드: 전이 문제는 도구 없이, 본 문제는 ChatGPT 조건(옆 탭에서 ChatGPT 사용, 이 화면은 실행만)
  const transfer=phase.includes('전이'), how=mode==='튜터'?'튜터 사용':transfer?'도구 없이':'ChatGPT 사용';
  $('notice').innerHTML=mode==='튜터'?'':transfer?'이 문제는 힌트 없이 혼자 풀어요. 실행해서 확인하는 것은 괜찮아요.'
    :'궁금한 건 <a class="gpt" href="https://chatgpt.com/" target="_blank" rel="noopener noreferrer">ChatGPT 열기</a> 버튼을 눌러 새 탭에서 물어보세요.';
  $('problem').innerHTML=`<h1>${esc(j.title)}</h1><div class="meta">제한 시간 ${Math.round(j.limit/60)}분 · ${how}</div>
   <h2>문제</h2><p>${esc(j.task)}</p>`+j.examples.map((e,i)=>`<h2>예제 ${i+1}</h2><div class="ex"><div><h3>입력</h3><pre class="io">${esc(e.input)}</pre></div><div><h3>출력</h3><pre class="io">${esc(e.output)}</pre></div></div>`).join('');
  cm.setOption('readOnly',false);cm.setValue(j.code);cm.focus();
  $('mode').textContent=mode==='튜터'?'튜터 모드':'';$('runBtn').disabled=false;$('endBtn').disabled=false;
  $('hintBtn').style.display=mode==='튜터'?'':'none';$('hintBtn').disabled=mode!=='튜터';
  $('hints').innerHTML='';$('result').innerHTML='<div class="empty">코드를 실행하면 결과가 여기에 나옵니다.</div>';$('summary').textContent='';
  $('fac').classList.add('hidden')};
$('endBtn').onclick=()=>finish('진행자 종료');
let endRetryAt=0;
async function finish(reason){if(ended||(reason==='시간 종료'&&Date.now()<endRetryAt))return;ended=true;
  cm.setOption('readOnly','nocursor');$('runBtn').disabled=$('hintBtn').disabled=true;$('endBtn').disabled=true;
  let j;try{j=await api('api/end',{reason})}
  catch(e){ended=false;endRetryAt=Date.now()+5000;  // 2026-12-01: 종료 기록이 실패하면 되돌려 다시 보낼 수 있게(시간 종료는 5초 뒤 자동 재시도)
    cm.setOption('readOnly',false);$('runBtn').disabled=false;$('hintBtn').disabled=mode!=='튜터';$('endBtn').disabled=false;
    $('notice').textContent='⚠ 기록하지 못했어요: '+e.message;return}
  clearInterval(tick);$('summary').textContent='기록됨: '+j.summary;
  if(curPhase&&curPhase.includes('전이')){await askSurvey(curPhase.startsWith('1차')?'round1':'round2',curTool);  // 각 차가 끝나면 설문 1~3번
    if(curPhase.startsWith('2차'))await askSurvey('final')}  // 모든 문제가 끝나면 4~6번
  if(reason==='진행자 종료')return;
  const ok=reason==='해결';$('doneTitle').className=ok?'ok':'time';
  $('doneTitle').textContent=ok?'맞았습니다!!':'시간이 끝났습니다';
  $('doneMsg').textContent=nextPhase?(ok?'잘했어요. ':'괜찮아요. ')+'준비되면 다음 문제로 넘어가세요.':'모든 문제가 끝났습니다. 수고했어요!';
  $('doneBtns').innerHTML='';
  const b=(t,cls,f)=>{const e=document.createElement('button');e.className='btn '+cls;e.textContent=t;e.onclick=f;$('doneBtns').append(e)};
  if(nextPhase)b(`다음 문제로 (${nextPhase})`,'run',()=>begin(nextPhase));
  b(nextPhase?'여기서 멈추기':'닫기','hint',()=>$('done').classList.add('hidden'));
  $('done').classList.remove('hidden')}
function showResult(r,solved){
  if(r.status==='compile_error'){$('result').innerHTML=`<div class="verdict ce">컴파일 에러</div><pre class="ce">${esc(r.stderr)}</pre>`;return}
  const head=solved?`<div class="verdict ok">맞았습니다!! (${r.n_tests}개 테스트 모두 통과)</div>`:`<div class="verdict bad">틀렸습니다 (${r.n_tests}개 중 ${r.n_pass}개 통과)</div>`;
  const label={pass:'통과',wrong:'출력이 다름',timeout:'시간 초과',crash:'실행 중 오류'};
  const rows=r.tests.map((t,i)=>`<tr><td>${i+1}</td><td><pre>${esc(t.input)||'(없음)'}</pre></td><td><pre>${esc(t.expected)}</pre></td><td><pre>${t.kind==='timeout'?'(시간 안에 끝나지 않음)':esc(t.actual)||'(출력 없음)'}</pre></td><td><span class="tag ${t.kind==='pass'?'pass':'fail'}">${label[t.kind]||'출력이 다름'}</span></td></tr>`).join('');
  $('result').innerHTML=head+`<table><tr><th>#</th><th>입력</th><th>기대 출력</th><th>내 출력</th><th>결과</th></tr>${rows}</table>`}
async function run(){if(busy||$('runBtn').disabled)return;busy=true;$('runBtn').disabled=true;$('runBtn').textContent='실행 중…';
  let solved=false;
  try{const j=await api('api/run',{code:cm.getValue()});if(j.changed)$('hints').innerHTML='';showResult(j.result,j.solved);solved=j.solved}catch(e){alert(e.message)}
  finally{busy=false;$('runBtn').textContent='실행';if(!ended)$('runBtn').disabled=false}
  if(solved)finish('해결')}
$('runBtn').onclick=run;
// 2026-12-01: 새로고침해도 진행 중인 문제를 이어서 보여 주고, 문제 도중 닫거나 새로고침하려 하면 경고
window.addEventListener('beforeunload',e=>{if(!ended){e.preventDefault();e.returnValue=''}});
api('api/state').then(s=>{if(s.active){render(s,s.elapsed);$('notice').textContent='ⓘ 새로고침 전 상태를 이어서 보여 줘요. 받은 힌트는 다시 누르면 이어서 나와요.'}}).catch(()=>{});
$('hintBtn').onclick=async()=>{if(busy)return;busy=true;$('hintBtn').disabled=true;$('runBtn').disabled=true;
  const wait=document.createElement('div');wait.className='hcard';wait.innerHTML='<div class="loading"><span class="spin"></span>힌트를 준비하고 있어요…</div>';$('hints').prepend(wait);
  try{const j=await api('api/hint',{code:cm.getValue()});wait.remove();const h=j.hint;
    if(j.changed)$('hints').innerHTML='';  // 앞 오류를 고쳐 새 오류가 되면 그 오류의 힌트는 지운다
    if(j.auto_ran){showResult(j.result,j.result.status==='pass');  // 힌트가 가리키는 결과와 같도록 보여 주되, 자동 실행임을 알린다
      $('result').insertAdjacentHTML('afterbegin','<div class="autonote">ⓘ 힌트를 만들기 위해 지금 코드로 실행한 결과예요.</div>')}
    if(j.result.status==='pass'){finish('해결');return}
    const c=document.createElement('div');c.className='hcard l'+(h.level||1);
    c.innerHTML=(h.level?`<span class="lv">${h.level}단계 힌트</span>`+(h.level===3?'<span class="note">가장 자세한 힌트입니다</span>':''):'')+`<div>${esc(h.text).replace(/\n/g,'<br>')}</div>`;
    $('hints').prepend(c)}catch(e){wait.remove();alert(e.message)}
  finally{busy=false;if(!ended){$('hintBtn').disabled=false;$('runBtn').disabled=false}}};
</script>
</body>
</html>"""
