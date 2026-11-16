"""후배 실험용 화면 (필수 1, 작성: 이완석, 2026-11-13).

docs/user_study/protocol.md의 준비물을 구현한다.
- 튜터 모드: 코드 입력, 실행, "힌트" 버튼(누를 때마다 1→2→3단계)
- 컴파일만 모드: 실행 결과만 보여 주고 힌트는 없다 (ChatGPT 조건, 전이 문제)
- 기록: 참가자별 JSONL(study_logs/P01.jsonl). 실행·힌트·해결마다 시각과 시작 후 경과 초를 남긴다.
  힌트 기록에는 단계, 걸린 시간, 경로(템플릿 / 숨은 수정 / 자동 진단 / 위치 찾기 / 기본 힌트)를 같이 남긴다.
- 숨은 수정(개선 1번)은 진행자 칸에서 켜고 끌 수 있다 (Tutor.use_repair).

구조: StudyController는 화면 없이 동작하는 기록·단계 관리 부분이고(로컬에서 시험), build_ui()는 Colab용 ipywidgets 화면이다.
개인정보: 이름·학번은 받지 않고 참가자 번호(P01 등)만 쓴다. 학생이 입력한 코드는 기록에 남는다.
"""
import hashlib, json, os, re, time
from datetime import datetime

import tutor as tutor_mod

PHASES = ["1차 본 문제", "1차 전이 문제", "2차 본 문제", "2차 전이 문제"]
LIMIT_SEC = {"본 문제": 600, "전이 문제": 240}
TEMPLATE_PATH = "템플릿"


def clean_stderr(stderr):
    """학생에게 보일 clang 메시지: 임시 폴더 경로를 prog.c로 줄인다."""
    return re.sub(r"[^\s:]*/prog\.c", "prog.c", stderr).strip()


def _block(text):
    """출력 값을 들여 써서 보여 준다. 여러 줄이면 줄마다 들여 쓴다. 공백 표시(␣)는 하지 않는다(1학년에게 혼란)."""
    t = text.rstrip("\n")
    if not t:
        return "(출력 없음)"
    lines = t.split("\n")
    return lines[0] if len(lines) == 1 else "\n" + "\n".join("      " + l for l in lines)


def format_run(run):
    """실행 결과를 학생 화면용 문장으로 만든다."""
    if run["status"] == "compile_error":
        return "컴파일 오류\n" + clean_stderr(run["stderr"])
    out = []
    for i, r in enumerate(run["tests"], 1):
        if r["kind"] == "pass":
            out.append(f"테스트 {i}: 통과")
            continue
        head = {"timeout": "시간 안에 끝나지 않음", "crash": "실행 중 비정상 종료"}.get(r["kind"], "출력이 다름")
        out.append(f"테스트 {i}: {head}\n  입력: {r['input'].strip() or '(없음)'}\n"
                   f"  기대 출력: {_block(r['expected'])}\n  실제 출력: {_block(r['actual'])}")
    n_pass = sum(r["kind"] == "pass" for r in run["tests"])
    out.append(f"\n{len(run['tests'])}개 중 {n_pass}개 통과" + (" — 모든 테스트를 통과했습니다!" if run["status"] == "pass" else ""))
    return "\n".join(out)


def signature(session):
    """지금 다루는 오류가 바뀌었는지 판단하는 열쇠. 바뀌면 힌트 단계를 1로 되돌린다."""
    if session.kind == "compile":
        tp = session.info["template"] or {}
        return ("compile", tp.get("line"), tp.get("template"))
    if session.kind == "logic":
        f = session.info["fail"]
        return ("logic", f["kind"], f["input"])
    return ("pass",)


def hint_path(session, level, hint):
    """힌트가 어떤 경로로 나왔는지 (tutor.py를 고치지 않고 Session.info와 문장으로 판단)."""
    if session.kind == "pass":
        return "통과"
    if level < 3:
        return TEMPLATE_PATH
    if session.kind == "logic" and session.info["type"] in ("ws", "extra"):
        return TEMPLATE_PATH
    if session.info.get("l3_default"):  # 필수 3 유형별 기본 힌트 (tutor.Session._default가 남김)
        return "기본 힌트(" + session.info["l3_default"] + ")"
    if session.info.get("repair"):
        return "숨은 수정"
    if session.kind == "logic" and session.info.get("loc_line"):
        return "위치 찾기"
    return "자동 진단"


class StudyController:
    def __init__(self, tutor, problems, log_dir="study_logs", clock=time.time):
        self.t, self.problems, self.log_dir, self.clock = tutor, problems, log_dir, clock
        os.makedirs(log_dir, exist_ok=True)
        self.participant = self.phase = self.problem_id = self.mode = None
        self.t0 = None
        self.last_code = self.session = self.sig = None
        self.level = 0
        self.solved_at = None
        self.n_hints = self.max_level = self.n_runs = self.n_auto = 0

    # ---- 기록
    def _log(self, event, **kw):
        rec = {"participant": self.participant, "phase": self.phase, "problem": self.problem_id, "mode": self.mode,
               "event": event, "time": datetime.now().isoformat(timespec="seconds"),
               "elapsed": round(self.clock() - self.t0, 1) if self.t0 else None, **kw}
        with open(os.path.join(self.log_dir, f"{self.participant}.jsonl"), "a", encoding="utf-8") as f:
            f.write(json.dumps(rec, ensure_ascii=False) + "\n")
        return rec

    # ---- 진행
    def begin(self, participant, phase, problem_id, mode):
        assert mode in ("튜터", "컴파일만")
        self.participant, self.phase, self.problem_id, self.mode = participant, phase, problem_id, mode
        self.t0 = self.clock()
        self.last_code = self.session = self.sig = None
        self.level, self.solved_at = 0, None
        self.n_hints = self.max_level = self.n_runs = self.n_auto = 0
        p = self.problems[problem_id]
        self._log("start", use_repair=getattr(self.t, "use_repair", None), llm=bool(getattr(self.t, "llm", None)))
        return p["code"]

    def _ensure_run(self, code, auto=False):
        if code == self.last_code and self.session:
            return self.session.run, False
        p = self.problems[self.problem_id]
        s = self.t.start(code, p["task"], p["tests"])
        self.last_code, self.session = code, s
        self.n_runs += 1
        self.n_auto += bool(auto)  # 2026-11-16 김형근: 힌트 때 자동 실행은 따로 센다 (실행 횟수 = 학생이 직접 누른 것)
        sig = signature(s)
        if sig != self.sig:
            self.sig, self.level = sig, 0
        run = s.run
        n_pass = sum(r["kind"] == "pass" for r in run["tests"])
        self._log("run", auto=auto, status=run["status"], n_pass=n_pass, n_tests=len(run["tests"]),
                  code_sha=hashlib.sha1(code.encode()).hexdigest()[:10], code=code)
        if run["status"] == "pass" and self.solved_at is None:
            self.solved_at = round(self.clock() - self.t0, 1)
            self._log("solved", solved_sec=self.solved_at, n_hints=self.n_hints, max_level=self.max_level)
        return run, True

    def run(self, code):
        run, _ = self._ensure_run(code)
        return {"text": format_run(run), "solved": run["status"] == "pass", "elapsed": round(self.clock() - self.t0, 1)}

    def hint(self, code):
        if self.mode != "튜터":
            raise RuntimeError("컴파일만 모드에서는 힌트가 없다")
        run, _ = self._ensure_run(code, auto=True)
        s = self.session
        if s.kind == "pass":
            return {"level": None, "text": "모든 테스트를 통과했습니다. 잘했어요!", "path": "통과", "sec": 0.0}
        self.level = min(self.level + 1, 3)
        repeated = self.level in s.cache
        t0 = time.time()
        h = s.hint(self.level)
        sec = round(time.time() - t0, 1)
        path = hint_path(s, self.level, h)
        self.n_hints += 1
        self.max_level = max(self.max_level, self.level)
        self._log("hint", level=self.level, sec=sec, path=path, repeated=repeated, hint=h,
                  error=list(self.sig), n_hint=self.n_hints)
        return {"level": self.level, "text": h, "path": path, "sec": sec}

    def end(self, reason="진행자 종료"):
        rec = self._log("end", reason=reason, solved_sec=self.solved_at, n_hints=self.n_hints, max_level=self.max_level,
                        n_runs=self.n_runs - self.n_auto, n_auto_runs=self.n_auto)
        return rec

    def summary_line(self):
        """기록지(record_sheet.csv)에 옮겨 적을 값."""
        lim = LIMIT_SEC["전이 문제" if "전이" in (self.phase or "") else "본 문제"]
        solved = self.solved_at is not None and self.solved_at <= lim
        return (f"{self.participant} {self.phase} {self.problem_id}({self.mode}) | 해결 {'Y' if solved else 'N'} | "
                f"시간 {self.solved_at if solved else lim}초 | 힌트 {self.n_hints}회, 최고 {self.max_level or '-'}단계 | 실행 {self.n_runs - self.n_auto}회 (힌트 때 자동 실행 {self.n_auto}회 따로)")


def read_assignment(path):
    import csv
    rows = list(csv.DictReader(open(path, encoding="utf-8-sig")))
    return {r["참가자"]: r for r in rows}


def phase_plan(assign_row, phase):
    """배정표 한 줄과 단계에서 (문제, 모드)를 정한다. 전이 문제는 항상 컴파일만 모드."""
    k = "1차" if phase.startswith("1차") else "2차"
    if "전이" in phase:
        return assign_row[f"{k} 전이 문제"], "컴파일만"
    tool = assign_row[f"{k} 도구"]
    return assign_row[f"{k} 본 문제"], ("튜터" if tool == "튜터" else "컴파일만")


def build_ui(ctrl, assignment):
    """Colab 화면. 위: 진행자 칸(참가자·단계·시작·숨은 수정), 아래: 학생 칸(문제, 코드, 실행·힌트, 결과)."""
    import ipywidgets as W
    from IPython.display import display

    mono = W.Layout(width="100%")
    who = W.Dropdown(options=sorted(assignment), description="참가자")
    phase = W.Dropdown(options=PHASES, description="단계")
    plan = W.HTML()
    repair = W.Checkbox(value=bool(getattr(ctrl.t, "use_repair", False)), description="숨은 수정(개선 1번) 사용", indent=False)
    start_btn = W.Button(description="시작", button_style="primary")
    end_btn = W.Button(description="종료·기록")
    status = W.HTML()

    task = W.HTML()
    code = W.Textarea(layout=W.Layout(width="100%", height="320px"))
    code.add_class("study-code")
    run_btn = W.Button(description="실행", button_style="success", disabled=True)
    hint_btn = W.Button(description="힌트", button_style="info", disabled=True)
    out = W.Textarea(layout=W.Layout(width="100%", height="200px"), disabled=True)
    hint_box = W.HTML()
    style = W.HTML("<style>.study-code textarea{font-family:monospace;font-size:14px}</style>")

    def show_plan(*_):
        prob, mode = phase_plan(assignment[who.value], phase.value)
        plan.value = f"문제 <b>{prob}</b> ({ctrl.problems[prob]['title']}) · 모드 <b>{mode}</b>"
    who.observe(show_plan, "value"); phase.observe(show_plan, "value"); show_plan()

    def on_repair(ch):
        ctrl.t.use_repair = ch["new"]
    repair.observe(on_repair, "value")

    def on_start(_):
        prob, mode = phase_plan(assignment[who.value], phase.value)
        code.value = ctrl.begin(who.value, phase.value, prob, mode)
        task.value = f"<h3>{ctrl.problems[prob]['title']}</h3><p>{ctrl.problems[prob]['task']}</p>"
        run_btn.disabled = False
        hint_btn.disabled = mode != "튜터"
        hint_btn.layout.display = None if mode == "튜터" else "none"
        out.value, hint_box.value = "", ""
        status.value = f"시작: {who.value} {phase.value} — 제한 {LIMIT_SEC['전이 문제' if '전이' in phase.value else '본 문제'] // 60}분"

    def on_run(_):
        run_btn.disabled = True
        try:
            r = ctrl.run(code.value)
            out.value = r["text"]
            status.value = f"경과 {r['elapsed']:.0f}초" + (" · <b>해결</b>" if r["solved"] else "")
        finally:
            run_btn.disabled = False

    def on_hint(_):
        hint_btn.disabled = True
        hint_box.value = "<i>힌트를 만드는 중입니다…</i>"
        try:
            r = ctrl.hint(code.value)
            out.value = format_run(ctrl.session.run)
            lv = f"{r['level']}단계 힌트" if r["level"] else "힌트"
            more = " (마지막 단계입니다)" if r["level"] == 3 else ""
            hint_box.value = f"<div style='padding:8px;border-left:4px solid #3b82f6'><b>{lv}{more}</b><br>{r['text']}</div>".replace("\n", "<br>")
            status.value = f"경과 {ctrl.clock() - ctrl.t0:.0f}초"
        finally:
            hint_btn.disabled = False

    def on_end(_):
        ctrl.end()
        status.value = "기록됨: " + ctrl.summary_line()
        run_btn.disabled = hint_btn.disabled = True

    start_btn.on_click(on_start); run_btn.on_click(on_run); hint_btn.on_click(on_hint); end_btn.on_click(on_end)
    facil = W.VBox([W.HTML("<b>진행자</b>"), W.HBox([who, phase]), plan, W.HBox([repair, start_btn, end_btn]), status],
                   layout=W.Layout(border="1px solid #ccc", padding="8px"))
    student = W.VBox([task, code, W.HBox([run_btn, hint_btn]), hint_box, W.HTML("<b>실행 결과</b>"), out])
    ui = W.VBox([style, facil, student])
    display(ui)
    return ui
