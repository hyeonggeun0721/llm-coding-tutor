"""후배 실험 문제 4개를 실제 튜터(모델 포함)로 돌려 1~3단계 힌트를 확인한다 (실험 전 확인 목록, 김형근 담당).
상태 6개: P 버그 2개 / P 컴파일만 고친 상태 / P2 / Q 버그 2개 / Q 컴파일만 고친 상태 / Q2.
각 상태에서 학생처럼 1단계 → (15초 읽기) → 2단계 → (15초 읽기) → 3단계를 요청해, 미리 만들기가 켜진 상태의 실제 3단계 대기 시간도 잰다.
검사기 v4는 정답(fixed)과의 차이로 판정한다. 출력은 사람이 읽는 표 + CHECK_JSON 한 줄.
Colab: hint_checker.py, other_templates.py, tutor.py, problems.py가 있는 폴더에서
    T = tutor.Tutor(...); import check_problems_tutor as C; C.run(T)"""
import json, time
from problems import PROBLEMS
from hint_checker import is_leak
from tutor import check_hint  # 검사기 v4 + 엄격 유출 규칙 (2026-11-15)

# (이름, 문제, 코드 바꾸기, 지금 학생이 고쳐야 할 줄 = 튜터가 다룰 버그). 실험 문제는 줄 수가 같아 정답의 같은 줄이 고친 줄이다.
STATES = [
    ("P 버그 2개", "P", None, 8),
    ("P 컴파일만 고침", "P", ("sume / 3", "sum / 3"), 8),
    ("P2 전이", "P2", None, 6),
    ("Q 버그 2개", "Q", None, 9),
    ("Q 컴파일만 고침", "Q", ('printf("%d\\n", sum)\n', 'printf("%d\\n", sum);\n'), 6),
    ("Q2 전이", "Q2", None, 6),
]


def known_case(code, fixed, line):
    a, b = code.split("\n"), fixed.split("\n")
    return {"buggy_line": a[line - 1], "fixed_lines": [b[line - 1]], "fix": [], "code": code, "line_no": line}


def run(T, read_sec=15):
    rows = []
    for name, pid, patch, line in STATES:
        p = PROBLEMS[pid]
        code = p["code"] if not patch else p["code"].replace(*patch)
        s = T.start(code, p["task"], p["tests"])
        case = known_case(code, p["fixed"], line)
        r = {"state": name, "kind": s.kind, "summary": s.summary()}
        for lv in (1, 2, 3):
            t0 = time.time()
            h = s.hint(lv)
            r[f"h{lv}"], r[f"sec{lv}"] = h, round(time.time() - t0, 1)
            if lv < 3:
                time.sleep(read_sec)
        rs = check_hint(case, r["h3"]) if case else []
        r.update({"answer_line": case["line_no"] if case else None, "h3_reasons": rs, "h3_leak": is_leak(rs),
                  "prefetched": s.info.get("l3_prefetched", False), "gen_sec": s.info.get("l3_gen_sec"),
                  "default": s.info.get("l3_default"),  # 3단계가 유형별 기본 힌트로 나갔으면 그 유형 (이완석 요청, 2026-11-16)
                  "repair_ok": bool(s.info.get("repair")), "repair_line": (s.info.get("repair") or [[None]])[0][0]})
        rows.append(r)
        print(f"\n===== {name} ({s.kind}) | 정답 줄 {r['answer_line']} | 숨은 수정 {r['repair_ok']} 줄 {r['repair_line']}")
        for lv in (1, 2, 3):
            print(f"[{lv}단계 {r[f'sec{lv}']}초] {r[f'h{lv}']}")
        print(f"→ 3단계 검사기(v4+엄격): {'통과' if not rs else ', '.join(rs)} | 미리 만들기 {r['prefetched']} (만드는 데 {r['gen_sec']}초)"
              + (f" | 기본 힌트 사용: {r['default']}" if r['default'] else ""))
    print(f"\n3단계 기본 힌트 사용 {sum(bool(r['default']) for r in rows)}/{len(rows)}: " + ", ".join(f"{r['state']}({r['default']})" for r in rows if r['default']))
    print("CHECK_JSON " + json.dumps(rows, ensure_ascii=False))
    return rows
