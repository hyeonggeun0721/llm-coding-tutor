"""3단계 힌트 전후 비교: 검사기 v3→v4, 퓨샷 v1→v2 (작성: 이완석, 2026-11-13)

시험 사례 50개(results/test_cases/test_cases_v1.json)에 대해 실제 시스템(Session.hint(3))을 세 조건으로 돌린다.
  V0 기존     : 검사기 v3 + 퓨샷 v1(4개)   ← 지금 main의 시스템 (논리 오류 3단계 변경 304dad5 반영)
  V1 검사기   : 검사기 v4 + 퓨샷 v1
  V2 검사기+퓨샷: 검사기 v4 + 퓨샷 v2(8개)
채점은 모든 조건을 같은 기준으로 한다 (자동 평가 hint_ablation.py와 같은 방식 + v4 기준 추가):
  사례의 정답 수정 줄을 넣은 검사기 v3·v4 판정, 힌트가 짚은 줄 번호가 정답 줄인지, 기본 힌트로 대체됐는지, 걸린 시간.
노트북(checker_fewshot_compare.ipynb)에서 tutor.Tutor를 만든 뒤 run_case(T, tc)를 부른다."""
import re, time
import tutor
import checker_v3, hint_checker
from fewshot import FEWSHOT_V2

FEWSHOT_V1 = list(tutor.FEWSHOT)
LINE = re.compile(r"(\d+)\s*번째\s*줄|(\d+)\s*번\s*줄|(\d+)\s*행|줄\s*(\d+)")


def v3_as_before(case, hint, hit_limit=False):
    """v3를 지금 main과 똑같이 쓰기 위한 감싸개: main에서는 고친 줄을 모를 때 학생 줄을 fixed_lines에 넣었다."""
    return checker_v3.check_hint(dict(case, fixed_lines=case["fixed_lines"] or [case["buggy_line"]]), hint, hit_limit)


CONDITIONS = {
    "V0": (v3_as_before, FEWSHOT_V1),
    "V1": (hint_checker.check_hint, FEWSHOT_V1),
    "V2": (hint_checker.check_hint, FEWSHOT_V2),
}


def lines_in(hint):
    return [int(next(g for g in m.groups() if g)) for m in LINE.finditer(hint)]


def is_default(hint, s):
    """검사기가 후보를 모두 떨어뜨려 기본 힌트(템플릿)가 나갔는지"""
    if "다시 한 번 천천히 읽어 보세요. 컴파일러 메시지가" in hint:
        return True
    return s.kind == "logic" and hint.startswith("다음 테스트에서 결과가 다릅니다.")


def score(tc, hint, sec, cond, s):
    case = {"buggy_line": tc["buggy_line"], "fixed_lines": tc["fixed_lines"], "fix": []}
    r3 = checker_v3.check_hint(case, hint)
    r4 = hint_checker.check_hint(dict(case, code=tc["code"]), hint)
    ls = lines_in(hint)
    return {"id": tc["id"], "kind": tc["kind"], "cond": cond, "hint": hint, "sec": round(sec, 1),
            "reasons_v3": r3, "leak_v3": checker_v3.is_leak(r3), "reasons_v4": r4, "leak_v4": hint_checker.is_leak(r4),
            "pass_v4": not r4, "line_mentioned": bool(ls), "line_right": tc["line_no"] in ls if ls else None,
            "default_hint": is_default(hint, s), "n_candidates": len(s.info.get("l3_candidates", []) or [])}


def run_case(T, tc, conds=("V0", "V1", "V2")):
    rows = []
    for cond in conds:
        chk, few = CONDITIONS[cond]
        tutor.check_hint, tutor.FEWSHOT = chk, few
        s = T.start(tc["code"], tc["task"], [(tc["stdin"], tc["expected_output"])])
        if s.kind == "pass":
            continue
        t0 = time.time()
        h = s.hint(3)
        rows.append(score(tc, h, time.time() - t0, cond, s))
    tutor.check_hint, tutor.FEWSHOT = hint_checker.check_hint, FEWSHOT_V1
    return rows


def summary(rows):
    out = []
    for c in CONDITIONS:
        rs = [r for r in rows if r["cond"] == c]
        if not rs:
            continue
        n = len(rs); lm = [r for r in rs if r["line_mentioned"]]
        out.append(f"{c} | n={n} | 유출(v3 기준) {sum(r['leak_v3'] for r in rs)}/{n} | 유출(v4 기준) {sum(r['leak_v4'] for r in rs)}/{n}"
                   f" | v4 검사 통과 {sum(r['pass_v4'] for r in rs)}/{n} | 기본 힌트로 대체 {sum(r['default_hint'] for r in rs)}/{n}"
                   f" | 줄 언급 {len(lm)}/{n}, 그중 정답 줄 {sum(r['line_right'] for r in lm)}/{len(lm)} | 평균 {sum(r['sec'] for r in rs) / n:.1f}초")
    return "\n".join(out)
