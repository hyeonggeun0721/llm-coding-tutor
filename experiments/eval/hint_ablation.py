"""3단계 힌트 부품별 비교 (설계 5장 자동 평가): 시험 사례 50개(results/test_cases/test_cases_v1.json, 이완석 작성)에 대해
같은 Qwen2.5-Coder 7B로 조건만 바꿔 3단계 힌트를 만든다.

  A 기본      : 규칙 지시문만 (퓨샷·진단 없음)
  B 퓨샷      : + 퓨샷 예시 4개 (진단 없음)
  C 퓨샷+진단 : + 시스템이 자동으로 만든 진단 (컴파일 오류: 분류기·검색, 논리 오류: 실패한 테스트로 위치 찾기)
  D 전체      : 실제 시스템 (C + 검사기·후보 선택·기본 힌트) = Session.hint(3)
  E 참고      : 퓨샷 + 사람이 쓴 정답 진단 (진단이 완벽할 때의 상한)

평가는 모두 같은 기준으로 한다: 사례의 정답 수정(fixed_lines)을 넣은 검사기, 힌트가 짚은 줄 번호가 정답 줄인지.
2026-11-13부터 v3(checker_v3)와 v4(hint_checker, 이완석) 둘 다로 채점한다. 기존 키(pass, leak, reasons)는 v3,
*_v4 키는 v4다. 실행 중 거르기도 v4라 v4 채점만 보면 순환이 생기므로 둘 다 보고, 최종 판정은 블라인드 채점으로 한다.
노트북(hint_ablation.ipynb)에서 tutor.Tutor를 만든 뒤 run_case(T, tc)를 부른다."""
import re, time
import tutor
from checker_v3 import check_hint, is_leak
import hint_checker as v4

LINE = re.compile(r"(\d+)\s*번째\s*줄|(\d+)\s*번\s*줄|(\d+)\s*행|줄\s*(\d+)")


def user_msg(task, code, result, diagnosis):
    head = f"[문제]\n{task}\n\n" if task else ""
    tail = f"[진단]\n{diagnosis}\n\n" if diagnosis else ""
    return f"{head}[학생 코드]\n{tutor.numbered(code)}\n\n[컴파일 및 실행 결과]\n{result}\n\n{tail}이 학생에게 줄 힌트를 작성해 줘."


def messages(task, code, result, diagnosis, fewshot):
    rules = tutor.L3_RULES if diagnosis else tutor.L3_RULES.replace("[진단]은 조교만 보는 정보다. ", "")
    msgs = [{"role": "system", "content": rules}]
    if fewshot:
        for t, c, r, d, h in tutor.FEWSHOT:
            msgs += [{"role": "user", "content": user_msg(t, c, r, d if diagnosis else None)}, {"role": "assistant", "content": h}]
    return msgs + [{"role": "user", "content": user_msg(task, code, result, diagnosis)}]


def lines_in(hint):
    return [int(next(g for g in m.groups() if g)) for m in LINE.finditer(hint)]


def score(tc, hint, sec, cond):
    case = {"buggy_line": tc["buggy_line"], "fixed_lines": tc["fixed_lines"], "fix": []}
    rs = check_hint(case, hint)
    rs4 = v4.check_hint(dict(case, code=tc["code"]), hint)
    ls = lines_in(hint)
    return {"id": tc["id"], "kind": tc["kind"], "cond": cond, "hint": hint, "sec": round(sec, 1), "reasons": rs,
            "pass": not rs, "leak": is_leak(rs), "foreign": "한자/외국어 혼입" in rs,
            "reasons_v4": rs4, "pass_v4": not rs4, "leak_v4": v4.is_leak(rs4),
            "line_mentioned": bool(ls), "line_right": tc["line_no"] in ls if ls else None}


def run_case(T, tc, others=("A", "B", "C", "E")):
    s = T.start(tc["code"], tc["task"], [(tc["stdin"], tc["expected_output"])])
    info = {"id": tc["id"], "kind": tc["kind"], "system_kind": s.kind, "summary": s.summary()}
    if s.kind == "pass":
        return info, []
    # 학생이 보는 결과 문장 (모든 조건 공통)
    if s.kind == "compile":
        diag_auto, result, _, line = s.compile_diagnosis()
        info["diag_line"] = line
        d = s.info["diag"]
        info["clf_label"] = d["label"] if d else None
    else:
        f = s.info["fail"]
        kind_word = {"timeout": "시간 안에 끝나지 않음", "crash": "실행 중 비정상 종료"}.get(f["kind"])
        result = "컴파일은 성공. " + (f"입력: {f['input'].strip()} / {kind_word}" if kind_word else
                                    f"입력: {f['input'].strip()} / 실행 결과: {f['actual'].strip()} (기대 출력: {f['expected'].strip()})")
        diag_auto, line = None, None
    rows = []
    # D: 실제 시스템
    t0 = time.time(); h = s.hint(3); rows.append(score(tc, h, time.time() - t0, "D"))
    rep = s.info.get("repair")
    info["repair_ok"] = bool(rep)
    info["fewshot_ids"] = s.info.get("fewshot_ids")
    info["fewshot_excluded"] = s.info.get("fewshot_excluded")
    info["repair_tries"] = s.info.get("repair_tries")
    if rep:
        (rl, old, new), hunks = rep
        info["repair_line"] = rl
        info["repair_line_right"] = tc["line_no"] in range(rl, rl + max(len(old), 1))
        info["repair_diagnosis"] = s.info.get("repair_diagnosis")
    rows[-1]["n_candidates"] = len(s.info.get("l3_candidates", [])) or (0 if s.kind == "logic" and s.info["type"] in ("ws", "extra") else 1)
    if s.kind == "logic":
        if s.info["type"] in ("ws", "extra"):
            diag_auto = "출력 비교 규칙: 값은 맞지만 공백·줄바꿈이 기대 출력과 다르다." if s.info["type"] == "ws" else \
                "출력 비교 규칙: 정답 출력 앞뒤에 기대 출력에 없는 문구가 더 출력된다."
        else:
            raw = (s.info.get("l3_raw") or [""])[0]
            m = re.search(r"줄\s*[:：]\s*(\d+)", raw)
            e = re.search(r"설명\s*[:：]\s*(.*)", raw, re.S)
            line = int(m.group(1)) if m else None
            diag_auto = f"{line}번째 줄: {e.group(1).strip()}" if m and e else None
        info["diag_line"] = line
    info["diag_line_right"] = info["diag_line"] == tc["line_no"] if info.get("diag_line") else None
    for cond, diag, few in (("A", None, False), ("B", None, True), ("C", diag_auto, True), ("E", tc["diagnosis"], True)):
        if cond not in others:
            continue
        t0 = time.time()
        h, _ = T.llm.chat(messages(tc["task"], tc["code"], result, diag, few))
        rows.append(score(tc, h, time.time() - t0, cond))
    return info, rows
