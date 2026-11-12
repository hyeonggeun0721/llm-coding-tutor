import json, re
raw = json.load(open("tegcer_cases_raw.json"))
keep = [1, 2, 3, 4, 5, 6, 8, 9, 10, 11, 12, 13, 14, 17, 18]
diag = {
 1: "{n}번째 줄 printf 문장 끝에 세미콜론이 빠져 있다.",
 2: "{n}번째 줄 for 문에서 변수 j를 대문자 J로 잘못 적었다. C는 대소문자를 구분한다.",
 3: "{n}번째 줄 뒤에 main 함수를 닫는 중괄호가 하나 모자란다.",
 4: "{n}번째 줄 printf 호출에서 닫는 괄호가 빠져 있다.",
 5: "{n}번째 줄 배열 선언 끝에 세미콜론이 빠져 있다.",
 6: "{n}번째 줄 if 조건에서 비교해야 할 곳에 대입 연산자를 썼다.",
 8: "{n}번째 줄 for 문 괄호 안의 구분 기호 하나가 세미콜론이 아니라 쉼표로 되어 있다.",
 9: "{n}번째 줄에서 배열 이름 array를 a로 잘못 적었다. a는 선언되지 않은 이름이다.",
 10: "{n}번째 줄 scanf에서 두 변수의 주소 사이에 쉼표가 빠져 있다.",
 11: "{n}번째 줄 scanf에서 주소 연산자 뒤에 변수 이름이 빠져 있다.",
 12: "{n}번째 줄 for 문의 초기식에서 대입할 값이 빠져 있다.",
 13: "{n}번째 줄 변수 선언 목록의 마지막에 불필요한 쉼표가 있다.",
 14: "{n}번째 줄 return 문 끝에 세미콜론이 빠져 있다.",
 17: "{n}번째 줄 수식에서 P와 괄호 사이에 곱셈 연산자가 빠져 있다. C에서는 곱셈 기호를 생략할 수 없다.",
 18: "{n}번째 줄에 닫는 중괄호가 하나 더 많다.",
}
cases = []
for i in keep:
    p = raw[i - 1]
    cases.append({
        "id": f"T{i:02d}", "source": "TEGCER", "task": "",
        "code": p["code"].rstrip("\n"),
        "result": f"컴파일 오류 ({p['line_no']}번째 줄): {p['msg']}",
        "line_no": p["line_no"], "diagnosis": diag[i].format(n=p["line_no"]),
        "buggy_line": p["buggy_tok"], "fixed_lines": [p["fixed_tok"]], "fix": [],
    })
g = {}
exec(open("cell_cases.py", encoding="utf-8").read(), g)
exec(open("v2_check.py", encoding="utf-8").read(), g)
mine = {
 "C1": (5, "5번째 줄 문장 끝에 세미콜론이 빠져 있다."),
 "C2": (5, "5번째 줄 scanf에 변수의 주소가 아니라 변수의 값을 넘겼다."),
 "C3": (6, "6번째 줄 for 문의 조건 때문에 배열의 범위를 벗어난 인덱스 5까지 접근한다."),
 "C4": (6, "6번째 줄 if 조건에서 비교 대신 대입을 썼다. 그래서 조건이 항상 참이 된다."),
 "C5": (5, "5번째 줄에서 정수끼리 나누어 소수 부분이 버려진다."),
}
for c in g["CASES"]:
    k = c["id"][:2]
    buggy, fixed = g["FIXED_LINES"][k]
    assert c["code"].split("\n")[mine[k][0] - 1] == buggy, k
    cases.append({"id": k, "source": "직접 작성", "task": c["task"], "code": c["code"], "result": c["result"],
                  "line_no": mine[k][0], "diagnosis": mine[k][1],
                  "buggy_line": buggy.strip(), "fixed_lines": [f.strip() for f in fixed], "fix": c["fix"]})
for c in cases:
    if c["source"] == "TEGCER":
        import re as _r
        sq = lambda s: _r.sub(r"\s+", "", s)
        assert sq(c["buggy_line"]) in sq(c["code"]), c["id"]
        print(c["id"], c["line_no"], "|", c["code"].split("\n")[c["line_no"] - 1].strip()[:70])
blob = json.dumps(cases, ensure_ascii=False)
assert "'''" not in blob
open("level_cases_cell.py", "w", encoding="utf-8").write(
    "# 시험 사례 20개: TEGCER 실제 학생 오류 15개(Ahmed 외, ASE 2019, GPL-3.0) + 직접 작성 5개\n"
    "import json\nCASES = json.loads(r'''" + blob + "''')\nprint(len(CASES), '개 사례 준비 완료')\n")
print(len(cases), len(blob))
