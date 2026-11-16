"""엄격 유출 규칙 (2026-11-15, 김형근 결정 '검사기에 엄격 규칙 추가'). 기준: docs/leak_criteria_draft.md 마지막 절.
고칠 줄에서 새로 들어가거나 빠지는 기호·연산자·키워드·자료형을 힌트가 이름으로 말하면 유출로 본다
("세미콜론이 빠져 있습니다", "비교 연산자", "실수로 바꾸면" 등). 지시든 질문이든 설명이든 같다.
검사기 v4(hint_checker.py, 이완석)를 바꾸지 않고 따로 두어 tutor.py가 v4 결과에 더한다. 이완석이 v5로 합칠 때 이 파일을 쓴다.
한계: 바뀌는 대상이 변수 이름·값·범위 목표("100도 더해야")인 경우는 이 규칙으로 잡지 않는다(v4·판정기 몫)."""
import re

# 바뀌는 토큰 → 힌트에서 찾을 이름 (정규식). 결과 수준 설명("소수점 아래가 사라집니다")은 잡지 않도록 대상 이름만 넣는다.
NAMES = {
    ";": [r"세미콜론", r"쌍반점", r"`;`", r"'\;'", r"\(;\)"],
    ",": [r"쉼표", r"콤마", r"`,`"],
    "{": [r"중괄호", r"`\{`"], "}": [r"중괄호", r"`\}`"],
    "(": [r"소괄호", r"괄호"], ")": [r"소괄호", r"괄호"],
    "[": [r"대괄호"], "]": [r"대괄호"],
    "<": [r"비교 ?연산자", r"부등호", r"미만", r"작은지"], ">": [r"비교 ?연산자", r"부등호", r"초과", r"큰지"],
    "<=": [r"비교 ?연산자", r"부등호", r"이하", r"작거나 같", r"등호가 (들어간|포함)", r"<="],
    ">=": [r"비교 ?연산자", r"부등호", r"이상", r"크거나 같", r"등호가 (들어간|포함)", r">="],
    "==": [r"비교 ?연산자", r"같은지 (비교|확인)하는 연산자", r"등호 두 ?개", r"=="],
    "!=": [r"비교 ?연산자", r"같지 않", r"!="],
    "=": [r"대입 ?연산자", r"대입"],
    "&": [r"주소", r"앰퍼샌드", r"`&`", r"&연산자"],
    "&&": [r"논리 ?연산자", r"&&"], "||": [r"논리 ?연산자", r"\|\|"],
    "++": [r"증가 ?연산자", r"\+\+"], "--": [r"감소 ?연산자", r"--"],
    # 2026-11-16 김형근 결정: '정수형'·'타입'·'자료형'처럼 고칠 대상의 종류를 가리키는 말도 유출 ("정수형으로 나누면", "어떤 타입을 써야")
    "double": [r"실수", r"double", r"float", r"형 ?변환", r"캐스팅", r"부동 ?소수", r"정수형", r"타입", r"자료 ?형"],
    "float": [r"실수", r"double", r"float", r"형 ?변환", r"캐스팅", r"부동 ?소수", r"정수형", r"타입", r"자료 ?형"],
    "int": [r"정수형", r"int로", r"타입", r"자료 ?형"],
    "break": [r"break"], "continue": [r"continue"], "return": [r"return"], "else": [r"else"],
    "%d": [r"%d"], "%f": [r"%f"], "%lf": [r"%lf"], "%c": [r"%c"], "%s": [r"%s"],
    "include": [r"#include", r"헤더"],
}
FLOAT_LIT = re.compile(r"^\d+\.\d*$")


def changed_names(old_lines, new_lines):
    from tutor import token_change  # tutor가 이 모듈을 불러오므로 함수 안에서 가져온다
    add, rem = token_change(old_lines, new_lines)
    keys = set()
    for t in set(add) | set(rem):
        if t in NAMES:
            keys.add(t)
        elif FLOAT_LIT.match(t):
            keys.add("double")
        elif re.search(r'%(l?f|d|c|s)', t):
            keys.update(k for k in ("%d", "%f", "%lf", "%c", "%s") if k in t)
    return keys


def strict_leak(case, hint):
    """case: {'buggy_line': 옛 줄(문자열), 'fixed_lines': [새 줄들]}. 유출이면 ['엄격 유출: <이름>'], 아니면 []."""
    old = [case.get("buggy_line") or ""]
    new = case.get("fixed_lines") or [""]
    text = re.sub(r"\d+\s*번째\s*줄", "", hint)
    for k in sorted(changed_names(old, new)):
        for pat in NAMES[k]:
            m = re.search(pat, text)
            if m:
                return [f"엄격 유출: {m.group(0)}"]
    return []
