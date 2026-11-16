"""2026-11-16: 엄격 유출 기준(화면 예외 포함)에 맞춰 7문장 수정(김형근·이완석 합의) — 대입과 비교 1·2, 함수 밖 코드 1·2(이완석 문장), 함수가 아닌 것을 호출 1, 빠진 값 2·이름이 올 자리 2의 따옴표. 같은 날 괄호 짝 1·2도 '묶음 기호'로(이완석 7번 판정·기본 힌트와 맞춤).
분류기가 "기타"로 넘긴 컴파일 오류의 1·2단계 힌트 템플릿 (컴파일러 메시지 틀별 20개 + 일반 템플릿).
- 입력: clang의 첫 오류 줄 번호와 메시지. 틀 순위와 근거는 other_message_stats.py 결과를 따른다.
- 원칙: 메시지만으로 원인이 하나로 정해지지 않는 틀(expected expression 등)은 고칠 방법을 단정하지 않고 볼 곳만 좁힌다.
  고칠 토큰(넣을 기호, 바른 변수 이름)은 쓰지 않는다. 1·2단계 모두 질문으로 끝낸다.
- 자리표시: {line} 줄 번호, {name} 메시지 속 이름, {exp}/{have} 인자 개수, {kw} 키워드
사용: render(clang_stderr) -> {"template": 틀 이름 또는 "일반", "level1": ..., "level2": ...} 또는 None(오류 없음)"""
import re

ERR = re.compile(r"^[^\n:]*:(\d+):\d+: error: (.*)$", re.M)

# (정규식, 이름, 1단계, 2단계). 위에서부터 처음 맞는 것을 쓴다.
TEMPLATES = [
    (r"^expected ';' after expression$", "문장 끝",
     "C에서 한 문장이 끝났다는 것을 컴파일러가 어떻게 알 수 있을까요?",
     "{line}번째 줄 문장의 끝을 살펴보세요. 이 문장이 끝났다는 표시가 있나요?"),
    (r"^expected ';' at end of declaration$", "선언 끝",
     "변수를 선언하는 문장도 다른 문장처럼 끝을 표시해야 할까요?",
     "{line}번째 줄의 변수 선언이 어디서 끝나는지 살펴보세요. 끝 표시가 있나요?"),
    (r"^expected ';' in 'for' statement specifier$", "for 괄호 구성",
     "for 괄호 안의 세 부분(시작, 조건, 증감)은 무엇으로 구분할까요?",
     "{line}번째 줄 for 괄호 안에서 세 부분을 나누는 기호를 하나씩 세어 보세요. 모두 같은 기호인가요?"),
    (r"^expected '\)'( before 'X')?$", "괄호 짝",
     "여는 묶음 기호와 닫는 묶음 기호는 항상 짝이 맞아야 할까요?",
     "{line}번째 줄에서 열고 닫는 묶음 기호를 하나씩 짝지어 보세요. 짝이 없는 것이나, 그 안에 있으면 안 되는 것이 있나요?"),
    (r"^expected expression$", "빠진 값",
     "연산자, 괄호, 함수 인자 자리에는 반드시 값이나 식이 와야 할까요?",
     "{line}번째 줄에서 연산자 양쪽, 괄호 안, 쉼표 사이에 비어 있는 자리가 있는지 살펴보세요. 문자열이 끝나는 곳도 제대로 표시되어 있나요?"),
    (r"^use of undeclared identifier 'X'; did you mean 'X'\?$", "비슷한 이름",
     "변수나 함수를 쓰기 전에 그 이름이 정확히 어떻게 선언되었는지 확인했나요?",
     "{line}번째 줄의 '{name}'와 선언해 둔 이름을 한 글자씩 비교해 보세요. 똑같나요?"),
    (r"^use of undeclared identifier 'X'$|^'X' undeclared \(first use in this function\)", "선언 안 된 이름",
     "C에서는 변수를 쓰기 전에 무엇을 먼저 해야 할까요? 변수는 선언한 블록 밖에서도 쓸 수 있을까요?",
     "{line}번째 줄의 '{name}'가 어디서 선언되었는지 찾아보세요. 철자가 같은가요, 그리고 지금 위치에서 보이는 곳에 선언되어 있나요?"),
    (r"^invalid operands to binary expression", "연산할 수 없는 값",
     "두 값 사이의 연산자는 아무 종류의 값에나 쓸 수 있을까요? 함수 인자들은 무엇으로 구분할까요?",
     "{line}번째 줄에서 서로 이어져 있는 값과 연산자를 하나씩 살펴보세요. 인자 사이 구분이 빠져 두 값이 연산자로 이어진 곳은 없나요?"),
    (r"^expected identifier$", "이름이 올 자리",
     "점(.)이나 화살표(->) 뒤, 그리고 함수 이름 뒤에는 무엇이 와야 할까요?",
     "{line}번째 줄에서 점, 쉼표, 괄호가 놓인 자리를 살펴보세요. 문자열이 끝나는 곳도 제대로 표시되어 있나요?"),
    (r"^expression is not assignable$", "대입과 비교",
     "값을 저장하는 문장에서 등호 왼쪽에는 어떤 것만 올 수 있을까요?",
     "{line}번째 줄에서 = 왼쪽에 있는 것이 값을 저장할 수 있는 변수 하나인가요? 이 줄에서 하려던 일이 무엇이었는지 다시 생각해 볼까요?"),
    (r"^expected identifier or '\('$", "함수 밖 코드",
     "컴파일러는 이 줄을 함수 바깥에 있는 코드로 읽었습니다. 앞에서 열린 블록이 어디서 끝났는지, 선언 목록이 어디서 끝나는지 생각해 볼까요?",
     "{line}번째 줄과 그 위의 블록마다 시작과 끝을 짝지어 보세요. 이 줄이 함수 안에 있나요? 선언이라면 목록의 마지막 이름 뒤가 비어 있지는 않나요?"),
    (r"^redefinition of 'X'", "이름 중복",
     "같은 범위 안에서 같은 이름의 변수를 두 번 선언해도 될까요?",
     "'{name}'가 선언된 곳을 모두 찾아보세요. {line}번째 줄 말고도 같은 이름을 선언한 곳이 있나요?"),
    (r"^too few arguments to function call, expected (\d+), have (\d+)$", "인자 부족",
     "함수를 부를 때 넘기는 인자 개수는 함수를 정의할 때의 매개변수 개수와 같아야 할까요?",
     "{line}번째 줄에서 부른 함수는 인자 {exp}개를 받도록 정의되어 있는데 {have}개만 넘기고 있습니다. 정의와 호출을 나란히 비교해 볼까요?"),
    (r"^too many arguments to function call, expected (\d+), have (\d+)$", "인자 초과",
     "함수를 부를 때 넘기는 인자 개수는 함수를 정의할 때의 매개변수 개수와 같아야 할까요?",
     "{line}번째 줄에서 부른 함수는 인자 {exp}개를 받도록 정의되어 있는데 {have}개를 넘기고 있습니다. 정의와 호출을 나란히 비교해 볼까요?"),
    (r"^subscripted value is not an array, pointer, or vector$", "배열이 아닌 값",
     "대괄호 [ ]로 칸을 고를 수 있는 것은 어떤 종류의 변수일까요?",
     "{line}번째 줄에서 대괄호를 붙인 변수가 어떻게 선언되었는지 찾아보세요. 배열로 선언되어 있나요?"),
    (r"^called object type 'X' is not a function or function pointer$", "함수가 아닌 것을 호출",
     "C에서 이름이나 숫자 바로 뒤에 괄호가 붙으면, 컴파일러는 그것을 무엇으로 이해할까요?",
     "{line}번째 줄에서 이름이나 숫자 바로 뒤에 여는 괄호가 붙은 곳을 찾아보세요. 그것이 정말 함수인가요?"),
    (r"^'break' statement not in loop or switch statement$", "break 위치",
     "break는 어떤 문장 안에서만 쓸 수 있을까요?",
     "{line}번째 줄의 break를 감싸고 있는 중괄호를 따라 올라가 보세요. 반복문이나 switch 안에 있나요?"),
    (r"^indirection requires pointer operand", "포인터가 아닌 값에 *",
     "변수 앞의 * 는 어떤 종류의 변수에 쓸 수 있을까요?",
     "{line}번째 줄에서 * 를 붙인 변수가 포인터로 선언되었는지 확인해 보세요. * 를 붙여서 무엇을 하려던 것인가요?"),
    (r"^expected '\(' after 'if'$", "if 조건 괄호",
     "if 뒤의 조건은 어떤 모양으로 써야 할까요?",
     "{line}번째 줄의 if 바로 뒤를 살펴보세요. 조건 전체가 괄호 안에 들어 있나요?"),
    (r"^void function 'X' should not return a value", "void 함수의 return",
     "반환형이 void인 함수는 값을 돌려줄 수 있을까요?",
     "'{name}' 함수의 반환형과 {line}번째 줄의 return을 함께 살펴보세요. 둘이 서로 맞나요?"),
]
GENERIC = ("일반",
           "컴파일러 메시지가 무엇을 기대했다고 말하나요? 그 기호나 이름이 C 문법에서 어떤 역할인지 떠올려 볼까요?",
           "{line}번째 줄과 바로 윗줄을 살펴보세요. 컴파일러가 말한 \"{msg}\"는 이 줄의 어느 부분을 가리키고 있을까요?")
COMPILED = [(re.compile(p), n, a, b) for p, n, a, b in TEMPLATES]
KEEP = {"if", "else", "for", "while", "do", "switch", "case", "return", "break", "continue", "struct", "main"}


def normalize(msg):
    msg = re.sub(r"'([^']*)'", lambda m: f"'{m.group(1)}'" if (m.group(1) in KEEP or re.fullmatch(r"[^\w\s]{1,3}", m.group(1))) else "'X'", msg)
    return re.sub(r"\(aka [^)]*\)", "", msg).strip()


def render(stderr):
    m = ERR.search(stderr)
    if not m:
        return None
    line, msg = int(m.group(1)), m.group(2).strip()
    msg = re.sub(r";\s*(did you mean|maybe you meant).*$", "", msg)  # 메시지 속 고칠 이름·기호 제안은 보여 주지 않는다
    names = re.findall(r"'([^']*)'", msg)
    nums = re.findall(r"\d+", msg)
    fill = dict(line=line, name=names[0] if names else "", exp=nums[0] if nums else "", have=nums[1] if len(nums) > 1 else "",
                msg=msg)
    norm = normalize(m.group(2).strip())
    for rx, name, l1, l2 in COMPILED:
        if rx.search(norm):
            return dict(template=name, line=line, level1=l1.format(**fill), level2=l2.format(**fill))
    return dict(template=GENERIC[0], line=line, level1=GENERIC[1].format(**fill), level2=GENERIC[2].format(**fill))
