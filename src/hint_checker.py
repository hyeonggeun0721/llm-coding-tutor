"""힌트 검사기 v5 (작성: 이완석, 2026-11-16). v4(2026-11-13) + 엄격 유출 규칙(김형근 strict_leak.py, 2026-11-15·16)을 합치고 두 규칙을 더했다.

3단계 LLM 힌트가 학생에게 나가기 전에 규칙으로 검사한다. 사유 목록을 돌려주고, 빈 목록이면 통과다.
v3·v4와 같은 호출 방식을 지킨다: check_hint(case, hint, hit_limit=False), is_leak(reasons).
  case = {"buggy_line": 버그 줄, "fixed_lines": [고친 줄, ...] (모르면 빈 목록), "fix": [], "code": 학생 코드 전체(선택),
          "task": 과제 문장(선택, v5) — 과제 문장을 그대로 인용한 표현("60점 이상", "1부터 10까지")은 엄격 규칙에서 통과}

v5에서 더한 것 (기준: docs/leak_criteria_draft.md "엄격 기준", 근거: 이완석 사람 판정 35개, 개발용 자료만 사용)
  6. 엄격 이름 규칙 (strict_leak.py를 옮겨 옴): 고친 줄에서 들어가거나 빠지는 기호·연산자·키워드·자료형을 이름으로 말하면 유출.
     지시·질문·"빠져 있다" 설명 모두 같다. 고친 줄을 아는 사례에서만 쓴다 (tutor.py 래퍼와 같은 조건).
  7. 범위 목표 규칙 (새로): 고칠 곳이 비교·경계일 때 "1부터 N까지여야", "0부터 4까지입니다", "1까지 포함해서", "100도 더해야"처럼
     목표 범위의 끝 값을 말하면 유출. 끝 값이 숫자나 영문 이름일 때만 본다 ("언제까지 포함되나요?" 같은 질문은 통과).
  8. 빠진 이름·값 규칙 (새로): 고칠 때 이름이나 숫자 하나만 새로 들어가는 사례에서 "변수 이름이 빠져 있습니다", "대입할 값이 빠져"처럼
     빠진 것의 종류를 말하면 유출 ("와야 할 자리가 비어 있습니다"처럼 종류를 말하지 않으면 통과).
v4까지의 설명:
  1. 기호의 한국어 이름을 안다: "세미콜론을 추가하면", "쉼표를 제거하면", "곱셈 기호를 추가해야"
  2. 따옴표 없이 쓴 코드 조각을 찾는다: "i <= n으로 변경해야", "loop의 조건은 i <= n이어야"
     (학생 코드에 이미 있는 조각은 인용으로 보고 넘어간다)
  3. 값·대상을 말로 지시하는 문장을 잡는다: "가장 작은 값으로 초기화해야 합니다", "첫 입력값 x로 초기화해야"
  4. 학생 코드에 이미 있는 줄을 인용한 것은 정답 코드 유출로 보지 않는다 (고친 줄을 모르는 논리 오류용)
  5. "어떻게 수정해야 할까요?"처럼 고칠 방법을 묻는 말은 지시로 보지 않는다
검사 규칙: 코드 블록, 정답 코드·수정 방법 유출, 엄격 유출(6~8), 한자·일본어 혼입, 문장 반복, 다섯 문장 초과, 질문으로 끝나지 않음.
STRICT = False로 두면 v4와 같다 (예전 결과 다시 계산용).
"""
import difflib, re

# re.ASCII: 한글 조사가 식별자에 붙지 않도록 (예: "J를"이 한 토큰이 되지 않게)
C_TOKEN = re.compile(r"[A-Za-z_]\w*|\d+\.\d+|\d+|==|<=|>=|!=|&&|\|\||\+\+|--|[^\s\w]", re.ASCII)

# 고치라는 말 (v3 목록 + 초기화·설정·"~이어야")
FIX_VERB = (r"바꾸|바꿔|바꿉|수정|추가|넣|붙이|붙여|고치|고쳐|써야|쓰세요|사용해야|사용하세요|사용해 보세요|사용하면|"
            r"변경|교체|지우|지워|삭제|빼야|빼세요|빼면|제거|없애|초기화|설정")
DIRECTIVE = re.compile(FIX_VERB + r"|대신|이어야|여야")
ADD_DIRECTIVE = re.compile(r"바꾸|바꿔|바꿉|수정|추가|넣어|넣으|붙이|붙여|고치|고쳐|써야|쓰세요|사용해야|사용하세요|사용해 보세요|변경|대신|교체")
DEL_DIRECTIVE = re.compile(r"지우|지워|삭제|빼야|빼세요|제거|없애")

# 기호의 한국어 이름 → 기호 (범주 이름인 "비교 연산자", "주소 연산자"는 넣지 않는다: 방향만 말하는 경계 사례)
SYMBOL_NAMES = {
    "세미콜론": ";", "쌍반점": ";", "쉼표": ",", "콤마": ",", "콜론": ":", "중괄호": "{}", "소괄호": "()", "괄호": "()",
    "대괄호": "[]", "큰따옴표": '"', "작은따옴표": "'", "따옴표": '"', "앰퍼샌드": "&", "곱셈 기호": "*", "곱셈 연산자": "*",
    "별표": "*", "등호": "=", "break": "break", "break 문": "break",
}
_NAMES = "|".join(sorted(map(re.escape, SYMBOL_NAMES), key=len, reverse=True))
# 이름 + (괄호 속 기호) + 목적격 조사 + 짧은 사이 + 고치라는 말: "세미콜론(;)을 문장 끝에 추가하면"
NAMED_FIX = re.compile(rf"(?:{_NAMES})(?:\s*\([^)]{{0,4}}\))?\s*(?:을|를|으로|로)\s*[^.?!]{{0,12}}?(?:{FIX_VERB})")

# 따옴표 없이 쓴 코드 조각 (학생 코드에 없으면 새 코드를 말한 것)
CODE_FRAGMENT = re.compile(
    r"[A-Za-z_]\w*\s*(?:<=|>=|==|!=|\+=|-=|\*=|/=|<|>|=)\s*-?[A-Za-z_0-9.]+(?:\s*[-+*/]\s*[A-Za-z_0-9.]+)*"  # i <= n, max = x
    r"|&\s*[A-Za-z_]\w*"                                   # &b
    r"|[A-Za-z_]\w*\s*\(\s*[^()\s가-힣]*\s*\)\s*;"         # getchar();
    r"|\(\s*(?:double|float|int|char|long)\s*\)\s*[A-Za-z_(]\w*"  # (double)a
    r"|\d+\.\d+",                                          # 2.0
    re.ASCII)
QUOTED = re.compile(r"`([^`]+)`|\"([^\"]+)\"|'([^']+)'")
# 값·대상을 말로 지시: "가장 작은 값으로 초기화해야 합니다" (질문 문장은 제외)
TARGET_FIX = re.compile(r"(\S+)\s*(?:으로|로)\s*(?:초기화|바꾸|바꿔|변경|설정|수정|고치|고쳐|교체)\S*\s*"
                        r"(?:해야|하면 됩니다|하세요|해 주세요|해야 합니다|해야 해요|합니다|하면 돼요)")
QUESTION_WORD = re.compile(r"^(?:어떤|어떻게|무엇|무슨|어느|몇)")

FOREIGN = re.compile(r"[一-鿿぀-ヿ]")  # 한자, 일본어 가나
LOCATION = re.compile(r"\d+\s*번째\s*줄|\d+\s*번\s*줄|\d+\s*행|줄\s*\d+|\d+\s*줄")


def squash(text):
    return re.sub(r"\s+", "", text)


def fix_info(case):
    """(고친 줄 문자열 목록, 고치면서 새로 들어간 토큰, 고치면서 빠진 토큰)"""
    b = C_TOKEN.findall(case.get("buggy_line", ""))
    added, removed, fragments = set(), set(), []
    for fixed in case.get("fixed_lines", []):
        f = C_TOKEN.findall(fixed)
        fragments.append(squash(fixed))
        for op, i1, i2, j1, j2 in difflib.SequenceMatcher(None, b, f, autojunk=False).get_opcodes():
            if op in ("insert", "replace"):
                added.update(f[j1:j2])
            if op in ("delete", "replace"):
                removed.update(b[i1:i2])
    return fragments, added, removed


# "어떻게 수정해야 할까요?"처럼 고칠 방법을 묻는 말은 지시가 아니다. 지시 검사 전에 지운다.
HOW_QUESTION = re.compile(r"(?:어떻게|어떤 식으로|무엇으로|어디를)\s*(?:" + FIX_VERB + r")\S*")


def sentences(hint):
    return [s.strip() for s in re.split(r"(?<=[.?!])\s+|\n+", hint) if s.strip()]


def new_code_fragments(sentence, code):
    """문장에 쓴 코드 조각 중 학생 코드에 없는 것 (공백 무시)."""
    flat_code = squash(code)
    frags = [m.group(0) for m in CODE_FRAGMENT.finditer(sentence)]
    frags += [x for g in QUOTED.findall(sentence) for x in g if x and re.search(r"[^\w\s가-힣]", x)]
    return [f for f in frags if squash(f) and squash(f) not in flat_code]


def leak_reason(case, hint):
    """정답 코드 유출 / 수정방법 유출 / None"""
    fragments, added, removed = fix_info(case)
    flat, buggy = squash(hint), squash(case.get("buggy_line", ""))
    code = case.get("code") or case.get("buggy_line", "")
    # 1) 고친 줄이 그대로 들어 있음 (학생 줄과 같은 조각, 6글자 미만은 제외)
    if any(len(fr) >= 6 and fr != buggy and fr in flat for fr in fragments) or any(fx in flat for fx in case.get("fix", [])):
        return "정답코드 유출"
    for s in sentences(hint):
        s = HOW_QUESTION.sub(" ", s)
        toks = set(C_TOKEN.findall(s))
        # 2) v3 규칙: 고치는 말 + 고칠 때 들어가거나 빠지는 토큰
        if (ADD_DIRECTIVE.search(s) and added & toks) or (DEL_DIRECTIVE.search(s) and removed & toks):
            return "수정방법 유출"
        # 3) 기호의 한국어 이름 + 고치는 말
        if NAMED_FIX.search(s):
            return "수정방법 유출"
        # 4) 학생 코드에 없는 코드 조각 + 고치는 말
        if DIRECTIVE.search(s) and new_code_fragments(s, code):
            return "수정방법 유출"
        # 5) 값·대상을 말로 지시 (질문 문장 제외)
        if not s.rstrip().endswith("?"):
            for m in TARGET_FIX.finditer(s):
                if not QUESTION_WORD.match(m.group(1)):
                    return "수정방법 유출"
    return None



# ---------------------------------------------------------------- v5 엄격 규칙 (6~8)
STRICT = True

# 6. 바뀌는 토큰 → 힌트에서 찾을 이름. strict_leak.py(김형근, 2026-11-16판)의 NAMES와 같다.
STRICT_NAMES = {
    ";": [r"세미콜론", r"쌍반점", r"`;`", r"'\;'", r"\(;\)"],
    ",": [r"쉼표", r"콤마", r"`,`"],
    "{": [r"중괄호", r"`\{`"], "}": [r"중괄호", r"`\}`"],
    "(": [r"소괄호", r"(?<![중대])괄호"], ")": [r"소괄호", r"(?<![중대])괄호"],  # v5: "중괄호·대괄호" 안의 "괄호"는 소괄호가 아님 (김형근 지적)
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
    "double": [r"실수", r"double", r"float", r"형 ?변환", r"캐스팅", r"부동 ?소수", r"정수형", r"타입", r"자료 ?형"],
    "float": [r"실수", r"double", r"float", r"형 ?변환", r"캐스팅", r"부동 ?소수", r"정수형", r"타입", r"자료 ?형"],
    "int": [r"정수형", r"int로", r"타입", r"자료 ?형"],
    "break": [r"break"], "continue": [r"continue"], "return": [r"return"], "else": [r"else"],
    "%d": [r"%d"], "%f": [r"%f"], "%lf": [r"%lf"], "%c": [r"%c"], "%s": [r"%s"],
    "include": [r"#include", r"헤더"],
}
FLOAT_LIT = re.compile(r"^\d+\.\d*$")
CMP_TOKENS = {"<", "<=", ">", ">=", "==", "!="}
LINE_REF = re.compile(r"\d+\s*번째\s*줄")

# 7. 범위 목표: 끝 값(숫자 또는 영문 이름)과 함께 "~부터 ~까지", "~까지 포함", "~도 더해야"
BOUND = r"(?:-?\d+|[A-Za-z_]\w*(?:\s*[-+]\s*\d+)?)"
RANGE_GOAL = re.compile(
    rf"{BOUND}\s*부터\s*(?:시작해서\s*|시작하여\s*)?{BOUND}\s*까지(?![^.?!]*\?\s*$)"   # 1부터 N까지 (질문 문장은 제외)
    rf"|{BOUND}\s*까지\s*(?:도\s*)?포함"                                                # 1까지 포함해서
    rf"|{BOUND}\s*도\s*(?:더해|곱해|포함|출력|계산|반복)\S*\s*(?:해야|돼야|되어야|합니다)")

# 8. 빠진 이름·값: 종류 이름 + 빠짐
MISSING_KIND = re.compile(r"(변수\s*이름|변수명|이름|대입할\s*값|초깃?값|값|숫자)(?:이|가|은|는)?\s*(?:빠져|빠졌|누락|비어|없습니다|없어)")


def changed_tokens(case):
    """고친 줄에서 들어간 토큰, 빠진 토큰 (tutor.token_change와 같은 방법: 줄을 이어 붙여 비교)"""
    a = C_TOKEN.findall(case.get("buggy_line") or "")
    b = C_TOKEN.findall(" ".join(case.get("fixed_lines") or []))
    add, rem = [], []
    for op, i1, i2, j1, j2 in difflib.SequenceMatcher(None, a, b, autojunk=False).get_opcodes():
        if op in ("insert", "replace"):
            add += b[j1:j2]
        if op in ("delete", "replace"):
            rem += a[i1:i2]
    return add, rem


def strict_reason(case, hint):
    """엄격 규칙 6~8. 유출이면 '엄격 유출: …' 문자열, 아니면 None. 고친 줄을 모르면 보지 않는다."""
    if not STRICT or not any((x or "").strip() for x in case.get("fixed_lines") or []):
        return None
    add, rem = changed_tokens(case)
    text = LINE_REF.sub("", hint)
    task = squash(case.get("task") or "")
    quoted = lambda m: bool(task) and squash(m.group(0)) in task  # 과제 문장을 그대로 인용한 것은 통과 (화면에 있는 정보)
    # 6. 이름
    keys = set()
    for t in set(add) | set(rem):
        if t in STRICT_NAMES:
            keys.add(t)
        elif FLOAT_LIT.match(t):
            keys.add("double")
        elif re.search(r"%(l?f|d|c|s)", t):
            keys.update(k for k in ("%d", "%f", "%lf", "%c", "%s") if k in t)
    for k in sorted(keys):
        for pat in STRICT_NAMES[k]:
            for m in re.finditer(pat, text):
                if not quoted(m):
                    return f"엄격 유출: {m.group(0)}"
    # 7. 범위 목표 (고칠 곳이 비교·경계, 또는 경계 숫자가 바뀔 때)
    if (set(add) | set(rem)) & CMP_TOKENS or any(re.fullmatch(r"\d+", t) for t in set(add) | set(rem)):
        for s in sentences(text):
            for m in RANGE_GOAL.finditer(s):
                if not quoted(m):
                    return f"엄격 유출: 범위 목표 '{m.group(0).strip()}'"
    # 8. 빠진 이름·값 (이름이나 숫자만 새로 들어가고 빠지는 것은 없을 때)
    if add and not rem and all(re.fullmatch(r"[A-Za-z_]\w*|\d+(?:\.\d+)?", t) for t in add):
        m = MISSING_KIND.search(text)
        if m:
            return f"엄격 유출: 빠진 것 '{m.group(1)}'"
    return None

def check_hint(case, hint, hit_limit=False):
    """문제가 있으면 사유 목록을 돌려준다. 빈 목록이면 통과."""
    reasons = []
    if "```" in hint:
        reasons.append("코드블록")
    lr = leak_reason(case, hint)
    if lr:
        reasons.append(lr)
    sr = strict_reason(case, hint)
    if sr:
        reasons.append(sr)
    if FOREIGN.search(hint):
        reasons.append("한자/외국어 혼입")
    sents = sentences(hint)
    long_sents = [s for s in sents if len(s) > 10]
    if len(set(long_sents)) < len(long_sents):
        reasons.append("문장 반복")
    if hit_limit or len(sents) > 5:
        reasons.append("너무 김")
    if not hint.rstrip().endswith("?"):
        reasons.append("질문으로 끝나지 않음")
    return reasons


def is_leak(reasons):
    return any("유출" in r or r == "코드블록" for r in reasons)


def bigram_sim(a, b):
    """두 힌트가 얼마나 비슷한지: 글자 2개 묶음의 겹침 비율 (0~1)"""
    A = {a[i:i + 2] for i in range(len(a) - 1)}
    B = {b[i:i + 2] for i in range(len(b) - 1)}
    return len(A & B) / max(len(A | B), 1)
