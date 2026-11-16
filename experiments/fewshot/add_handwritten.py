"""개선 2번: 이완석이 직접 쓴 퓨샷 예시 8개(src/fewshot.py의 FEWSHOT_V2)를 후보 모음에 넣는다 (2026-11-13 이완석 동의).
조건 (docs/logs/2026-11-13_checker_fewshot.md 5절):
  - 진단은 개선 1번(숨은 수정) 형식으로 다시 만든다: 고친 코드를 clang 컴파일 + 테스트로 확인하고, 원래 코드와의 차이로 진단을 쓴다.
    build_pool.py의 diagnosis()와 같은 문장 형식이다.
  - 출처를 "직접 작성"으로 표시한다 (TEGCER·C-Pack-IPAs 후보와 구분, 시험 평가 때 뽑힌 횟수를 따로 센다).
  - 힌트는 이완석이 쓴 문장을 그대로 쓴다 (Groq로 새로 만들지 않는다). F5~F8 힌트는 이완석이 사람 확인.
  - 예외: HINT_OVERRIDE에 있는 것은 이완석이 바꾼 힌트를 쓴다 (원문은 old_hint에 남긴다). src/fewshot.py는 고치지 않는다.
고친 코드는 김형근이 썼다(버그 줄만 최소로). 학생 코드·문제·결과 문장·힌트는 fewshot.py 그대로.
사용법: python3 add_handwritten.py <출력 json>   (clang 필요)"""
import sys, os, json, subprocess, tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [os.path.join(HERE, "..", "..", "src"), os.path.join(HERE, "..", "tegcer")]
import tutor
from fewshot import FEWSHOT_V2

# (예시 번호, 고친 코드에서 바뀐 줄: 원래 줄 → 고친 줄, 테스트 (입력, 기대 출력))
# 줄 바꾸기는 문자열 치환 한 번으로 한다. F3만 빠진 문장을 넣는다.
FIXES = {
    1: ("    int sum;", "    int sum = 0;", ("", "55")),
    2: ('    printf("%d\\n", area);', '    printf("%.2f\\n", area);', ("", "12.56")),
    3: ('        printf("%d\\n", i);\n', '        printf("%d\\n", i);\n        i++;\n', ("", "1\n2\n3\n4\n5")),
    4: ("            cnt++;", "            count++;", ("1 2 3 4 5", "2")),
    5: ("    double f = c * 1.8 + 32\n", "    double f = c * 1.8 + 32;\n", ("100", "212.0")),
    6: ("    a + b = sum;", "    sum = a + b;", ("3 4", "7")),
    7: ("    if (score > 60) {", "    if (score >= 60) {", ("60", "pass")),
    8: ("        sum = i;", "        sum = sum + i;", ("4", "10")),
}

# 이완석 수정 (2026-11-13): F3 힌트가 "5번째 줄의 반복문"만 말해 진단("6번째 줄 다음에 빠진 문장")과 줄이 어긋나서 맞춤 (v4 통과)
HINT_OVERRIDE = {
    3: "5번째 줄의 반복문은 6번째 줄의 출력만 되풀이하고, 조건에 쓰인 변수의 값은 한 번도 바꾸지 않습니다. "
       "그래서 조건이 계속 참이 되어 반복이 끝나지 않습니다. 6번째 줄의 출력 다음에 이 변수가 어떻게 변해야 다섯 번만 출력하고 멈출까요?",
    # 이완석 수정 (2026-11-16): 원문이 "대입 연산자"·"등호의 어느 쪽"을 말해 v5 엄격 규칙에 걸림(사람 판정 1점) → 교체 (v5 통과)
    6: "컴파일러는 6번째 줄을 \"a + b라는 계산 결과에 sum의 값을 저장하라\"는 뜻으로 읽었습니다. "
       "하지만 계산 결과는 이름 붙은 저장 공간이 아니라서 값을 담을 수 없습니다. "
       "과제에서 무엇을 어디에 저장하려고 했는지 떠올려 보면, 이 줄은 그 뜻과 같게 쓰여 있을까요?",
}


def diagnosis(code, fixed):
    """build_pool.py의 diagnosis()와 같은 형식 (tutor.Session.repair_diagnosis와 같은 문장)."""
    hunks = tutor.diff_hunks(code, fixed)
    assert hunks and sum(max(len(o), len(n)) for _, o, n in hunks) <= 3, hunks
    line, old, new = hunks[0]
    add, rem = tutor.token_change(old, new)
    where = f"{line}번째 줄" if old else f"{line}번째 줄 다음"
    parts = [f"{where}({' / '.join(x.strip() for x in old) or '빠진 문장'})을 고쳐야 한다."]
    if add:
        parts.append("고치면서 새로 들어가는 것: " + ", ".join(dict.fromkeys(add)))
    if rem:
        parts.append("고치면서 빠지는 것: " + ", ".join(dict.fromkeys(rem)))
    parts.append("이 수정으로 컴파일과 모든 테스트가 통과함을 확인했다.")
    return {"diagnosis": " ".join(parts), "line": line, "buggy_line": " ".join(old), "fixed_lines": new or [""]}


pool = []
for k, (task, code, result, old_diag, hint) in enumerate(FEWSHOT_V2, 1):
    a, b, test = FIXES[k]
    assert code.count(a) == 1, (k, a)
    fixed = code.replace(a, b)
    bug = tutor.compile_and_run(code, [test])
    ok = tutor.compile_and_run(fixed, [test])
    assert bug["status"] != "pass", (k, bug["status"])
    assert ok["status"] == "pass", (k, ok)
    kind = "compile" if bug["status"] == "compile_error" else "logic"
    dg = diagnosis(code, fixed)
    pool.append({"id": f"H{k}", "source": "직접 작성", "kind": kind, "label": f"직접 작성 F{k}", "task": task, "code": code,
                 "result": result, "message": result.split("): ", 1)[1] if kind == "compile" else "", **dg,
                 "fixed_code": fixed, "hint": HINT_OVERRIDE.get(k, hint), "old_diagnosis": old_diag,
                 **({"old_hint": hint, "hint_changed_by": "이완석 (2026-11-13·16)"} if k in HINT_OVERRIDE else {})})
    print(f"F{k} {kind:7s} 버그 {bug['status']:13s} → 고친 코드 통과 | {dg['diagnosis']}")

json.dump(pool, open(sys.argv[1], "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print(f"직접 작성 후보 {len(pool)}개 → {sys.argv[1]}")
