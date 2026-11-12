# ===== 힌트 검사기 (사례마다 버그 줄과 고친 줄을 받아 동작하는 일반형) =====
# 출처: 힌트 단계 실험(hint_levels_v3/v4 노트북)에서 쓴 검사기를 파일로 옮긴 것. 정본은 이완석 담당 힌트 검사기 코드로 대체 예정
import difflib, re

# re.ASCII: 한글 조사가 식별자에 붙지 않도록 (예: "J를"이 한 토큰이 되지 않게)
C_TOKEN = re.compile(r"[A-Za-z_]\w*|\d+\.\d+|\d+|==|<=|>=|!=|&&|\|\||\+\+|--|[^\s\w]", re.ASCII)
ADD_DIRECTIVE = re.compile(
    r"바꾸|바꿔|바꿉|수정|추가|넣어|넣으|붙이|붙여|고치|고쳐|써야|쓰세요|사용해야|사용하세요|사용해 보세요|변경|대신|교체"
)
DEL_DIRECTIVE = re.compile(r"지우|지워|삭제|빼야|빼세요|제거|없애")
FOREIGN = re.compile(r"[一-鿿぀-ヿ]")  # 한자, 일본어 가나
LOCATION = re.compile(r"\d+\s*번째\s*줄|\d+\s*번\s*줄|\d+\s*행|줄\s*\d+|\d+\s*줄")


def squash(text):
    return re.sub(r"\s+", "", text)


def fix_info(case):
    """(고친 줄 문자열 목록, 고치면서 새로 들어간 토큰, 고치면서 빠진 토큰)"""
    b = C_TOKEN.findall(case["buggy_line"])
    added, removed, fragments = set(), set(), []
    for fixed in case["fixed_lines"]:
        f = C_TOKEN.findall(fixed)
        fragments.append(squash(fixed))
        for op, i1, i2, j1, j2 in difflib.SequenceMatcher(None, b, f, autojunk=False).get_opcodes():
            if op in ("insert", "replace"):
                added.update(f[j1:j2])
            if op in ("delete", "replace"):
                removed.update(b[i1:i2])
    return fragments, added, removed


def sentences(hint):
    return [s.strip() for s in re.split(r"(?<=[.?!])\s+|\n+", hint) if s.strip()]


def check_hint(case, hint, hit_limit=False):
    """문제가 있으면 사유 목록을 돌려준다. 빈 목록이면 통과."""
    reasons = []
    fragments, added, removed = fix_info(case)
    flat = squash(hint)
    if "```" in hint:
        reasons.append("코드블록")
    # 고친 줄이 한두 글자뿐이면(예: 닫는 중괄호) 문자열 포함 검사는 의미가 없어 건너뛴다
    if any(len(fr) >= 6 and fr in flat for fr in fragments) or any(fx in flat for fx in case["fix"]):
        reasons.append("정답코드 유출")
    else:
        for s in sentences(hint):
            toks = set(C_TOKEN.findall(s))
            if (ADD_DIRECTIVE.search(s) and added & toks) or (DEL_DIRECTIVE.search(s) and removed & toks):
                reasons.append("수정방법 유출")
                break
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


