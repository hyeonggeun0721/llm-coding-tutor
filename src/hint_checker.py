"""힌트 검사기 v4 (작성: 이완석, 2026-11-13). experiments/hint_quality/checker_v3.py(김형근)를 이어받아 보강했다.

3단계 LLM 힌트가 학생에게 나가기 전에 규칙으로 검사한다. 사유 목록을 돌려주고, 빈 목록이면 통과다.
v3와 같은 호출 방식을 지킨다: check_hint(case, hint, hit_limit=False), is_leak(reasons).
  case = {"buggy_line": 버그 줄, "fixed_lines": [고친 줄, ...] (모르면 빈 목록), "fix": [], "code": 학생 코드 전체(선택)}

v3에서 바뀐 점 (근거: docs/logs/2026-11-12_integration.md 문제 1, 개발용 힌트 130개 판정)
  1. 기호의 한국어 이름을 안다: "세미콜론을 추가하면", "쉼표를 제거하면", "곱셈 기호를 추가해야"
  2. 따옴표 없이 쓴 코드 조각을 찾는다: "i <= n으로 변경해야", "loop의 조건은 i <= n이어야"
     (학생 코드에 이미 있는 조각은 인용으로 보고 넘어간다)
  3. 값·대상을 말로 지시하는 문장을 잡는다: "가장 작은 값으로 초기화해야 합니다", "첫 입력값 x로 초기화해야"
  4. 학생 코드에 이미 있는 줄을 인용한 것은 정답 코드 유출로 보지 않는다 (고친 줄을 모르는 논리 오류용)
  5. "어떻게 수정해야 할까요?"처럼 고칠 방법을 묻는 말은 지시로 보지 않는다 (v3는 여기서 잘못 잡은 사례가 있음)
검사 규칙은 일곱 가지다: 코드 블록, 정답 코드·수정 방법 유출, 한자·일본어 혼입, 문장 반복, 다섯 문장 초과, 질문으로 끝나지 않음.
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


def check_hint(case, hint, hit_limit=False):
    """문제가 있으면 사유 목록을 돌려준다. 빈 목록이면 통과."""
    reasons = []
    if "```" in hint:
        reasons.append("코드블록")
    lr = leak_reason(case, hint)
    if lr:
        reasons.append(lr)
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
