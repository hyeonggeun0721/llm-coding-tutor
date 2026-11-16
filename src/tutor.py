"""C 코딩 수업용 한국어 힌트 튜터: 부품 전체를 잇는 모듈 (설계: docs/design.md).

흐름: 학생 코드 → clang 컴파일·테스트 실행 → 진단(컴파일 오류: UniXcoder 분류기 + 유사 사례 검색 /
논리 오류: 출력 비교 규칙 + 실패한 테스트) → 1·2단계 템플릿, 3단계 Qwen2.5-Coder 7B → 검사기 → 힌트.

사용 예 (Colab):
    tutor = Tutor(model_dir="unixcoder_k56", tegcer_csv="tegcer/data/input/dataset.csv")
    s = tutor.start(code, task="...", tests=[("입력", "기대 출력"), ...])
    print(s.hint(1)); print(s.hint(2)); print(s.hint(3))
모델 없이 흐름만 확인할 때는 Tutor(load_models=False) — 3단계는 LLM 대신 기본 힌트를 낸다."""
import csv, json, os, re, subprocess, tempfile, threading, time

from other_templates import render as compile_template
from hint_checker import check_hint as check_hint_v4, is_leak, C_TOKEN  # 2026-11-13 검사기 v4 (이완석): checker_v3 대체
from default_hints import default_l3  # 2026-11-13 필수 3 유형별 기본 힌트 (이완석)

STRICT_LEAK = True  # 2026-11-15: 엄격 유출 규칙(strict_leak.py)을 v4에 더한다 (김형근 결정)


def check_hint(case, hint):
    """검사기 v4 + 엄격 유출 규칙. 고친 줄을 아는 사례에서만 엄격 규칙을 쓴다."""
    rs = check_hint_v4(case, hint)
    if STRICT_LEAK and any((x or "").strip() for x in case.get("fixed_lines") or []):
        from strict_leak import strict_leak
        rs = rs + [r for r in strict_leak(case, hint) if r not in rs]
    return rs

ERR = re.compile(r"^[^\n:]*:(\d+):\d+: error: (.*)$", re.M)
norm_ws = lambda s: re.sub(r"\s+", "", s)


# ---------------------------------------------------------------- 1. 컴파일·실행
PROMPT_WORDS = re.compile(r"[:?]|enter|insert|input|type|introduz|digite|insira|valor|number|numero|número|입력|값", re.I)


def is_extra(got, exp):
    """정답 출력에 안내 문구가 더 붙은 경우만 참 (2026-11-13 변경, experiments/logic/extra_rule_check.py).
    기대 출력의 줄이 실제 출력에 순서대로 나타나고(줄 앞에 붙은 경우 포함), 남는 글자에 안내 문구 표시가 있어야 한다.
    공백을 지운 부분 문자열 비교는 'zero'가 'nonzero' 안에 있다는 식으로 오판했다."""
    if not norm_ws(exp) or norm_ws(exp) not in norm_ws(got):
        return False
    el = [l.strip() for l in exp.strip().split("\n") if l.strip()]
    gl = [l.strip() for l in got.strip().split("\n") if l.strip()]
    rest, j = [], 0
    for g in gl:
        if j < len(el) and g.endswith(el[j]):
            rest.append(g[: len(g) - len(el[j])]); j += 1
        else:
            rest.append(g)
    return j == len(el) and bool(PROMPT_WORDS.search(" ".join(rest)))


# 실행 격리 (2026-11-16, 공개 주소로 실험 화면을 열 때 sandbox.py가 채운다). 비어 있으면 예전과 똑같이 바로 실행한다.
SANDBOX = {"compile": [], "run": [], "prepare": None, "after": None}
_SANDBOX_LOCK = threading.Lock()


def compile_and_run(code, tests, timeout=2.0):
    """clang으로 컴파일하고 테스트마다 실행한다. 테스트 판정: pass / ws(공백·줄바꿈만 다름) / extra(정답 출력에 문구가 더 붙음)
    / wrong(값이 틀림) / timeout / crash."""
    d = tempfile.mkdtemp()
    src, exe = os.path.join(d, "prog.c"), os.path.join(d, "prog")
    open(src, "w").write(code)
    if not SANDBOX["prepare"]:
        return _compile_and_run(src, exe, tests, timeout)
    with _SANDBOX_LOCK:  # 격리 중에는 한 번에 하나씩 (끝날 때 남은 프로세스를 모두 끄므로, 미리 만들기 스레드와 겹치면 안 됨)
        SANDBOX["prepare"](d)
        try:
            return _compile_and_run(src, exe, tests, timeout)
        finally:
            SANDBOX["after"]()


def _compile_and_run(src, exe, tests, timeout):
    cp = subprocess.run(SANDBOX["compile"] + ["clang", "-w", "-o", exe, src, "-lm"], capture_output=True, text=True)
    if cp.returncode != 0:
        return {"status": "compile_error", "stderr": cp.stderr, "tests": []}
    results = []
    for inp, exp in tests:
        try:
            rp = subprocess.run(SANDBOX["run"] + [exe], input=inp, capture_output=True, text=True, timeout=timeout)
            got = rp.stdout
            if rp.returncode != 0 and rp.returncode < 0:
                kind = "crash"
            elif got == exp or got.rstrip("\n") == exp.rstrip("\n"):
                kind = "pass"
            elif norm_ws(got) == norm_ws(exp):
                kind = "ws"
            elif is_extra(got, exp):
                kind = "extra"
            else:
                kind = "wrong"
        except subprocess.TimeoutExpired:
            got, kind = "", "timeout"
        results.append({"input": inp, "expected": exp, "actual": got, "kind": kind})
    status = "pass" if all(r["kind"] == "pass" for r in results) else "fail"
    return {"status": status, "stderr": "", "tests": results}


# ---------------------------------------------------------------- 2. 컴파일 오류 진단 (분류기 + 검색)
ABSTRACT = {
    "TypeKind.INVALID": "선언되지 않은 이름", "TypeKind.INT": "정수형 변수", "TypeKind.FLOAT": "실수형 변수",
    "TypeKind.DOUBLE": "실수형 변수", "TypeKind.LONG": "정수형 변수", "TypeKind.CHAR_U": "문자형 변수",
    "TypeKind.CHAR_S": "문자형 변수", "TypeKind.CONSTANTARRAY": "배열", "TypeKind.VARIABLEARRAY": "배열",
    "TypeKind.INCOMPLETEARRAY": "배열", "TypeKind.POINTER": "포인터 변수", "TypeKind.FUNCTIONCALL": "함수 이름",
    "TypeKind.FUNCTIONNOPROTO": "함수 이름", "TypeKind.RECORD": "구조체", "TokenKind.LITERAL_INT": "정수 상수",
    "TokenKind.LITERAL_CHAR": "문자 상수", "TokenKind.LITERAL_STRING": "문자열 상수", "TokenKind.LITERAL_DOUBLE": "실수 상수",
}


def describe_label(label):
    """오류-수정 유형 라벨(예: '4;\\n+ ==\\n- !=\\n- =')을 (넣을 것, 뺄 것, 넣을 실제 기호)로 바꾼다."""
    add, rem, concrete = [], [], []
    for line in label.split("\n")[1:]:
        sign, toks = line[:1], line[2:].split()
        for t in toks:
            word = ABSTRACT.get(t, "이름 또는 값" if "Kind." in t else f"'{t.replace(chr(92), '')}'")
            (add if sign == "+" else rem).append(word)
            if sign == "+" and "Kind." not in t:
                concrete.append(t.replace("\\", ""))
    return add, rem, concrete


def clang_view(code, stderr):
    """분류기·검색 입력: 컴파일러가 가리킨 줄과 윗줄, 오류 메시지 최대 3개 (학습 때와 같은 형식)."""
    errs = ERR.findall(stderr)
    if not errs:
        return None, None
    ln = int(errs[0][0])
    lines = code.split("\n")
    prev = lines[ln - 2] if 0 <= ln - 2 < len(lines) else ""
    cur = lines[ln - 1] if 0 <= ln - 1 < len(lines) else ""
    return f"{prev} \n {cur} \n " + " ; ".join(m for _, m in errs[:3]), ln


class CompileDiagnoser:
    """UniXcoder 미세 튜닝 분류기(유형 56개 + 기타, 확신 0.8)와, 같은 인코더로 만든 TEGCER 학습 분할 16,893개 검색 색인."""

    def __init__(self, model_dir, tegcer_csv, device=None):
        import numpy as np, torch
        from transformers import AutoModelForSequenceClassification, AutoTokenizer
        self.np, self.torch = np, torch
        self.device = device or ("cuda" if torch.cuda.is_available() else "cpu")
        self.tok = AutoTokenizer.from_pretrained(model_dir)
        self.clf = AutoModelForSequenceClassification.from_pretrained(model_dir).to(self.device).eval()
        meta = json.load(open(os.path.join(model_dir, "labels.json"), encoding="utf-8"))
        self.names, self.other, self.thresh, self.max_len = meta["names"], meta["other"], meta["threshold"], meta["max_len"]
        self.index = torch.tensor(np.load(os.path.join(model_dir, "index_embeddings.npy")).astype("float32"), device=self.device)
        im = json.load(open(os.path.join(model_dir, "index_meta.json"), encoding="utf-8"))
        self.row_ids, self.index_labels = im["row_ids"], im["labels"]
        # 색인의 row_ids는 "오류 줄을 읽을 수 있는 행"만 남긴 목록의 순번이다 (학습 노트북과 같은 걸러내기)
        csv.field_size_limit(10 ** 9)
        usable = [r for r in csv.DictReader(open(tegcer_csv, newline="", encoding="utf-8", errors="replace")) if ERR.search(r["errorClang"])]
        self.cases = {i: (usable[i]["sourceLineText"].strip(), usable[i]["targetLineText"].strip()) for i in self.row_ids}

    def __call__(self, code, stderr):
        text, line = clang_view(code, stderr)
        if text is None:
            return None
        torch = self.torch
        enc = self.tok([text], truncation=True, max_length=self.max_len, padding="max_length", return_tensors="pt").to(self.device)
        with torch.no_grad():
            out = self.clf(**enc, output_hidden_states=True)
        prob = torch.softmax(out.logits.float(), -1)[0]
        p, k = float(prob.max()), int(prob.argmax())
        m = enc["attention_mask"].unsqueeze(-1).float()
        emb = torch.nn.functional.normalize((out.hidden_states[-1].float() * m).sum(1) / m.sum(1), dim=-1)
        top = torch.topk(emb @ self.index.T, 3, dim=1).indices[0].cpu().tolist()
        similar = [dict(zip(("before", "after"), self.cases[self.row_ids[j]])) for j in top]
        label = self.names[k] if (p >= self.thresh and self.names[k] != self.other) else None
        return {"line": line, "label": label, "prob": p, "similar": similar}


# ---------------------------------------------------------------- 3. 템플릿 (1·2단계, 기본 힌트)
def show(s):
    """공백과 줄바꿈이 보이게 바꾼다 (출력 형식 문제 2단계용)."""
    return s.replace(" ", "␣").replace("\n", "↵\n")


LOGIC_T = {
    "ws": ("값은 맞게 나오는데 출력 모양이 기대와 조금 다릅니다. 공백과 줄바꿈도 출력의 일부라는 점을 알고 있나요?",
           "아래에서 ␣는 공백, ↵는 줄바꿈입니다.\n입력: {input}\n기대 출력:\n{expected}\n실제 출력:\n{actual}\n두 출력에서 공백과 줄바꿈이 다른 곳은 어디인가요?",
           "printf의 따옴표 안에 쓴 공백과 \\n이 기대 출력과 한 글자씩 맞는지 비교해 보세요. 어느 printf가 그 차이를 만들고 있을까요?"),
    "extra": ("정답 값은 출력되지만, 기대 출력에 없는 문구가 함께 나옵니다. 채점은 출력 전체를 글자 그대로 비교한다는 점을 알고 있나요?",
              "입력: {input}\n기대 출력:\n{expected}\n실제 출력:\n{actual}\n실제 출력에만 있는 문구는 어느 printf에서 나오나요?",
              "입력을 받기 전에 안내 문구를 출력하거나, 결과 앞에 설명을 붙이는 printf가 있는지 찾아보세요. 과제가 그 문구를 출력하라고 했나요?"),
    "timeout": ("프로그램이 정해진 시간 안에 끝나지 않았습니다. 반복문이 끝나려면 무엇이 필요할까요?",
                "입력: {input}\n이 입력에서 프로그램이 끝나지 않았습니다. 각 반복문의 조건에 쓰인 변수가 반복할 때마다 어떻게 바뀌는지 따라가 볼까요?", None),
    "crash": ("프로그램이 실행 도중 비정상적으로 멈췄습니다. 배열 범위를 벗어나거나, scanf에 변수 주소 대신 값을 넘기면 어떤 일이 생길까요?",
              "입력: {input}\n이 입력에서 프로그램이 멈췄습니다. 배열 첨자와 scanf 인자를 한 줄씩 확인해 볼까요?", None),
    "wrong": ("과제가 요구하는 조건(입력 범위, 계산 순서, 경계 값)을 다시 읽어 보세요. 작은 입력 하나를 골라 프로그램이 어떤 순서로 값을 바꾸는지 손으로 따라가 볼 수 있나요?",
              "다음 테스트에서 결과가 다릅니다.\n입력: {input}\n기대 출력: {expected}\n실제 출력: {actual}\n이 입력으로 프로그램을 한 줄씩 따라가면 어디서 값이 기대와 달라지나요?", None),
}
def link_template(code, stderr):
    """clang -fsyntax 단계는 통과했지만 링크에서 실패한 경우 (정의되지 않은 함수 이름 등)."""
    m = re.search(r"undefined reference to [`']([^'`]+)'", stderr) or re.search(r"symbol\(s\) not found|'([^']+)'", stderr)
    name = m.group(1) if m and m.groups() and m.group(1) else "함수"
    line = next((i for i, l in enumerate(code.split("\n"), 1) if name in l), 1)
    return dict(template="링크 오류", line=line,
                level1="함수를 부르려면 그 함수가 어딘가에 정확히 같은 이름으로 정의되어 있어야 할까요?",
                level2=f"{line}번째 줄에서 부른 '{name}'와 정의되어 있는 함수 이름을 한 글자씩 비교해 보세요. 같은가요?")


DEFAULT_L3 = "{line}번째 줄을 다시 한 번 천천히 읽어 보세요. 컴파일러 메시지가 말하는 문제가 이 줄의 어느 부분에서 생겼을까요?"
# 논리 오류용 기본 3단계 힌트 (2026-11-15: 논리 오류에 컴파일러 메시지를 말하던 문제)
DEFAULT_L3_LOGIC = "{line}번째 줄을 다시 한 번 천천히 읽어 보세요. 실패한 테스트의 입력을 넣고 이 줄을 손으로 계산하면 어떤 값이 나오고, 기대한 값과 어디서 달라지나요?"


# ---------------------------------------------------------------- 4. 3단계 LLM
L3_RULES = (
    "너는 대학교 1학년 'C 프로그래밍 기초' 수업의 조교다. 학생이 제출한 코드에는 버그가 하나 있다.\n"
    "[진단]은 조교만 보는 정보다. 학생이 스스로 버그를 찾아 고치도록 힌트만 준다.\n"
    "규칙:\n1. 한국어로만 쓴다. 한자나 다른 언어를 섞지 않는다.\n"
    "2. 고친 코드를 쓰지 않는다. 어떤 기호나 코드를 넣거나 바꾸라고 직접 말하지 않는다.\n"
    "3. 2~3문장으로 쓴다. 목록이나 제목을 쓰지 않는다.\n4. 마지막 문장은 학생이 스스로 답해 볼 질문으로 끝낸다.\n"
    "5. 지금은 3단계 힌트다. 무엇이 잘못되었는지 말로 설명한다. 그래도 고친 코드나 넣을 기호는 직접 쓰지 않는다.\n"
    "6. 고칠 대상의 이름(세미콜론, 쉼표, 중괄호, 비교 연산자, 주소 연산자, 실수형 같은 기호·연산자·자료형 이름)도 쓰지 않는다. "
    "대신 그것이 하는 역할이나 결과로 말한다. 예: '문장이 끝났다는 표시', '두 값을 나눈 결과가 어떤 종류의 수가 되는지'."
)
# 퓨샷 예시: 힌트 단계 실험(hint_levels_v3)에서 쓴 4개 중 컴파일 오류와 실행 오류 예시의 3단계 힌트
FEWSHOT = [
    ("1부터 10까지의 합을 출력하는 프로그램을 작성하시오. 기대 출력은 55이다.",
     '#include <stdio.h>\n\nint main(void) {\n    int sum;\n    for (int i = 1; i <= 10; i++) {\n        sum += i;\n    }\n    printf("%d\\n", sum);\n    return 0;\n}',
     "컴파일은 성공. 실행 결과: 32822 (기대 출력: 55)", "4번째 줄에서 sum을 초기화하지 않고 선언했다.",
     "4번째 줄에서 합계 변수를 선언만 하고 시작 값을 정해 주지 않았습니다. 그래서 알 수 없는 값에 1부터 10까지가 더해집니다. 합계가 올바르게 나오려면 이 변수는 어떤 값에서 시작해야 할까요?"),
    ("원의 반지름 2.0으로 넓이를 계산해 출력하는 프로그램을 작성하시오. 기대 출력은 12.56이다.",
     '#include <stdio.h>\n\nint main(void) {\n    double r = 2.0;\n    double area = 3.14 * r * r;\n    printf("%d\\n", area);\n    return 0;\n}',
     "실행 결과: 1 (기대 출력: 12.56)", "6번째 줄 printf의 서식 지정자가 double 자료형과 맞지 않는다.",
     "6번째 줄에서 실수형 변수를 정수용 서식 지정자로 출력하고 있습니다. 서식 지정자가 변수의 자료형과 맞아야 값이 제대로 나옵니다. 실수형 값을 출력할 때는 어떤 서식 지정자가 필요할까요?"),
    ("1부터 5까지 한 줄에 하나씩 출력하는 프로그램을 작성하시오.",
     '#include <stdio.h>\n\nint main(void) {\n    int i = 1;\n    while (i <= 5) {\n        printf("%d\\n", i);\n    }\n    return 0;\n}',
     "실행하면 1이 끝없이 출력되고 프로그램이 끝나지 않음", "5번째 줄에서 시작하는 while 반복문 안에서 i가 증가하지 않는다.",
     "5번째 줄의 반복문 안에서 조건에 쓰인 변수의 값이 한 번도 바뀌지 않습니다. 그래서 조건이 계속 참이 되어 반복이 끝나지 않습니다. 반복할 때마다 이 변수가 어떻게 변해야 다섯 번만 출력하고 멈출까요?"),
    ("정수 5개를 입력받아 짝수의 개수를 출력하는 프로그램을 작성하시오.",
     '#include <stdio.h>\n\nint main(void) {\n    int count = 0, x;\n    for (int i = 0; i < 5; i++) {\n        scanf("%d", &x);\n        if (x % 2 == 0) {\n            cnt++;\n        }\n    }\n    printf("%d\\n", count);\n    return 0;\n}',
     "컴파일 오류 (8번째 줄): use of undeclared identifier 'cnt'", "8번째 줄에서 선언한 이름 count 대신 cnt를 썼다.",
     "8번째 줄에서 사용한 이름이 4번째 줄에서 선언한 변수 이름과 다릅니다. 컴파일러는 선언하지 않은 이름을 알 수 없어서 오류를 냅니다. 개수를 세는 변수를 선언할 때 어떤 이름으로 적었나요?"),
]
# 논리 오류 위치 찾기: 평가(experiments/logic/logic_localization.ipynb, 조건 C)와 같은 프롬프트
LOC_SYSTEM = (
    "너는 대학교 1학년 C 프로그래밍 수업의 조교다. 학생 코드는 컴파일은 되지만 결과가 틀린다.\n"
    "버그가 있는 줄을 하나 찾아라. 반드시 아래 형식으로만 답한다.\n"
    "줄: <줄 번호 하나>\n설명: <무엇이 틀렸는지 한국어 1~2문장, 고친 코드는 쓰지 않는다>"
)
LOC_EX_USER = (
    "[과제]\n1부터 N까지의 합을 출력하는 프로그램을 작성하시오.\n\n"
    "[학생 코드]\n1: #include <stdio.h>\n2: \n3: int main() {\n4:     int n, i, s;\n5:     scanf(\"%d\", &n);\n"
    "6:     for (i = 1; i <= n; i++)\n7:         s += i;\n8:     printf(\"%d\\n\", s);\n9:     return 0;\n10: }\n\n"
    "[실패한 테스트]\n입력: 3\n기대 출력: 6\n실제 출력: 32767\n\n버그가 있는 줄과 이유를 알려 줘."
)
LOC_EX_ANSWER = "줄: 4\n설명: 합계를 저장하는 변수 s에 처음 값을 정해 주지 않아서, 알 수 없는 값에서 더하기가 시작됩니다."
DIRECTIVE = re.compile(r"바꾸|바꿔|바꿉|수정|추가|넣어|넣으|고치|고쳐|써야|쓰세요|사용해야|사용하세요|변경|대신|교체")


def numbered(code):
    return "\n".join(f"{i}: {l}" for i, l in enumerate(code.split("\n"), 1))


class HintLLM:
    def __init__(self, name="Qwen/Qwen2.5-Coder-7B-Instruct", adapter=None):
        """adapter: 개선 4번 증류 LoRA 폴더. 주면 3단계 힌트 생성에만 쓰고, 숨은 수정 코드 생성에는 끈다."""
        import torch
        from transformers import AutoModelForCausalLM, AutoTokenizer, BitsAndBytesConfig
        self.torch = torch
        self.tok = AutoTokenizer.from_pretrained(name)
        self.model = AutoModelForCausalLM.from_pretrained(
            name, device_map="auto",
            quantization_config=BitsAndBytesConfig(load_in_4bit=True, bnb_4bit_quant_type="nf4", bnb_4bit_compute_dtype=torch.float16)).eval()
        self.adapter = adapter
        if adapter:
            from peft import PeftModel
            self.model = PeftModel.from_pretrained(self.model, adapter).eval()
        self.lock = threading.Lock()  # 미리 만들기(백그라운드)와 화면 요청이 GPU를 동시에 쓰지 않게

    def chat(self, messages, max_new=200, sample=False, seed=0, use_adapter=True):
        torch = self.torch
        text = self.tok.apply_chat_template(messages, tokenize=False, add_generation_prompt=True)
        inputs = self.tok(text, return_tensors="pt").to(self.model.device)
        kw = dict(do_sample=True, temperature=0.7, top_p=0.9) if sample else dict(do_sample=False)
        if sample:
            torch.manual_seed(seed)
        import contextlib
        off = self.model.disable_adapter() if (self.adapter and not use_adapter) else contextlib.nullcontext()
        with torch.no_grad(), off:
            out = self.model.generate(**inputs, max_new_tokens=max_new, repetition_penalty=1.05, **kw)
        new = out[0][inputs.input_ids.shape[1]:]
        return self.tok.decode(new, skip_special_tokens=True).strip(), len(new) >= max_new


def compile_messages(task, code, result, diagnosis, shots=None):
    """shots: 사례별로 고른 퓨샷 [(문제, 코드, 결과, 진단, 힌트)]. 없으면 고정 FEWSHOT 4개 (개선 2번)."""
    def user(t, c, r, d):
        head = f"[문제]\n{t}\n\n" if t else ""
        return f"{head}[학생 코드]\n{numbered(c)}\n\n[컴파일 및 실행 결과]\n{r}\n\n[진단]\n{d}\n\n이 학생에게 줄 힌트를 작성해 줘."
    msgs = [{"role": "system", "content": L3_RULES}]
    for t, c, r, d, h in (shots or FEWSHOT):
        msgs += [{"role": "user", "content": user(t, c, r, d)}, {"role": "assistant", "content": h}]
    return msgs + [{"role": "user", "content": user(task, code, result, diagnosis)}]


class FewshotSelector:
    """개선 2번: 사례별 퓨샷 고르기. 후보 모음(검증된 수정 진단 + 정답을 아는 검사기를 통과한 힌트)에서
    지금 사례와 비슷한 것을 TF-IDF(문자 2~4그램) 코사인 유사도로 k개 고른다.
    비슷함의 기준: 같은 종류(컴파일/논리) 안에서 [컴파일러 메시지 또는 실패 결과 + 고칠 줄 + 진단의 넣을·뺄 토큰]."""

    def __init__(self, pool, k=4, same_kind=3, dedup=None):
        """dedup: 평가용. 지금 학생 코드와 이 비율(공백 무시 문자 유사도) 이상 같은 후보는 빼서, 시험 사례와 거의 같은 예시가
        정답을 미리 보여 주는 것을 막는다(예: 0.8). 실제 사용에서는 None."""
        from sklearn.feature_extraction.text import TfidfVectorizer
        self.pool = [x for x in pool if x.get("hint")]
        self.k, self.same_kind, self.dedup = k, same_kind, dedup
        self.vec = TfidfVectorizer(analyzer="char_wb", ngram_range=(2, 4), sublinear_tf=True)
        self.X = self.vec.fit_transform([self.key(x["kind"], x.get("message") or x["result"], x.get("buggy_line", ""), x["diagnosis"]) for x in self.pool])

    @staticmethod
    def key(kind, message, buggy_line, diagnosis):
        tok = " ".join(re.findall(r"(?:새로 들어가는 것|빠지는 것):\s*([^\n]*?)(?=\s*(?:고치면서|다른 곳|이 수정으로|$))", diagnosis or ""))
        msg = re.sub(r"\d+", "N", message or "")
        return f"{kind} | {msg} | {(buggy_line or '').strip()} | {tok}"

    def select(self, kind, message, buggy_line, diagnosis, code=None):
        """같은 종류에서 가장 비슷한 same_kind개 + 다른 종류에서 가장 비슷한 나머지. 다른 종류를 앞에, 같은 종류 중 가장 비슷한 것을 맨 뒤(질문 바로 앞)에 둔다."""
        q = self.vec.transform([self.key(kind, message, buggy_line, diagnosis)])
        sim = (self.X @ q.T).toarray().ravel()
        order = sorted(range(len(self.pool)), key=lambda i: -sim[i])
        self.excluded = []
        if self.dedup and code:
            import difflib
            n = re.sub(r"\s+", "", code)
            near = {i for i in range(len(self.pool)) if difflib.SequenceMatcher(None, n, re.sub(r"\s+", "", self.pool[i]["code"]), autojunk=False).ratio() >= self.dedup}
            self.excluded = [self.pool[i]["id"] for i in near]
            order = [i for i in order if i not in near]
        same = [i for i in order if self.pool[i]["kind"] == kind][:self.same_kind]
        other = [i for i in order if self.pool[i]["kind"] != kind][:self.k - len(same)]
        pick = sorted(other, key=lambda i: sim[i]) + sorted(same, key=lambda i: sim[i])
        self.last = [(self.pool[i]["id"], round(float(sim[i]), 3)) for i in pick]
        return [(x["task"], x["code"], x["result"], x["diagnosis"], x["hint"]) for x in (self.pool[i] for i in pick)]


def loc_messages(task, code, fail):
    user = (f"[과제]\n{task}\n\n" if task else "") + f"[학생 코드]\n{numbered(code)}\n\n" + \
        f"[실패한 테스트]\n입력: {fail['input'].strip()}\n기대 출력: {fail['expected'].strip()}\n실제 출력: {fail['actual'].strip()}\n\n버그가 있는 줄과 이유를 알려 줘."
    return [{"role": "system", "content": LOC_SYSTEM}, {"role": "user", "content": LOC_EX_USER},
            {"role": "assistant", "content": LOC_EX_ANSWER}, {"role": "user", "content": user}]


# ---- 숨은 수정 → 검증 → 진단 (2026-11-13, 개선 1번): 학생에게 보이지 않는 수정 코드를 만들고 clang·테스트로 확인한다
REPAIR_SYSTEM = (
    "너는 C 프로그래밍 조교다. 학생 코드의 버그를 고친 전체 코드를 ```c 코드 블록 하나로만 출력하라. "
    "설명은 쓰지 않는다. 버그가 있는 줄만 최소한으로 고치고, 나머지 줄과 줄 순서, 변수 이름, 들여쓰기는 그대로 둔다."
)


REPAIR_COMPILE_ONLY = ("지금은 컴파일 오류만 고친다. 컴파일은 되지만 결과가 틀리는 다른 버그가 보여도 그 줄은 고치지 않는다. "
                       "(2026-11-15: 버그가 여럿일 때 3단계가 학생이 지금 보는 컴파일 오류가 아닌 다른 버그를 다루던 문제)")


def repair_messages(task, code, result, hint=None, compile_only=False):
    user = (f"[과제]\n{task}\n\n" if task else "") + f"[학생 코드]\n```c\n{code}\n```\n\n[컴파일 및 실행 결과]\n{result}\n\n"
    if hint:
        user += f"[참고]\n{hint}\n\n"
    if compile_only:
        user += REPAIR_COMPILE_ONLY.split(" (")[0] + "\n\n"
    return [{"role": "system", "content": REPAIR_SYSTEM}, {"role": "user", "content": user + "고친 전체 코드를 출력해 줘."}]


def pick_main_hunk(hunks, err_line=None):
    """주 변경 고르기. 컴파일 오류면 컴파일러가 가리킨 줄을 포함하는 변경, 없으면 그 줄 바로 앞에서 끝나는 가장 가까운 변경
    (세미콜론이 빠지면 clang이 다음 줄을 가리킴), 그것도 없으면 가장 앞의 변경."""
    if err_line:
        cover = [h for h in hunks if h[0] <= err_line <= h[0] + max(len(h[1]), 1) - 1]
        if cover:
            return cover[0]
        before = [h for h in hunks if h[0] + max(len(h[1]), 1) - 1 < err_line]
        if before:
            return max(before, key=lambda h: h[0])
    return hunks[0]


def extract_code(text):
    m = re.findall(r"```(?:c|C)?\s*\n(.*?)```", text, re.S)
    return max(m, key=len).rstrip("\n") if m else None


COMMENT = re.compile(r'("(?:\\.|[^"\\])*"|\'(?:\\.|[^\'\\])*\')|//.*$|/\*.*?\*/')


def code_key(line):
    """비교용 줄: 문자열은 그대로 두고 주석과 앞뒤 공백을 뺀다 (수정 모델이 붙인 설명 주석을 변경으로 보지 않기 위해)."""
    return COMMENT.sub(lambda m: m.group(1) or "", line).strip()


def diff_hunks(old, new):
    """줄 단위 차이: [(옛 시작 줄 번호(1부터), 옛 줄들, 새 줄들)]. 공백·주석만 다른 줄은 같은 줄로 보고,
    주석만 있는 새 줄은 무시한다."""
    import difflib
    a = old.split("\n")
    b = [x for x in new.split("\n") if code_key(x) or not x.strip()]
    b = [COMMENT.sub(lambda m: m.group(1) or "", x).rstrip() for x in b]
    sm = difflib.SequenceMatcher(None, [code_key(x) for x in a], [code_key(x) for x in b], autojunk=False)
    # 줄이 새로 들어간 경우(옛 줄 없음)는 바로 앞 줄 번호를 쓴다 ("N번째 줄 다음에 빠진 문장")
    return [((i1 + 1) if i2 > i1 else max(i1, 1), a[i1:i2], b[j1:j2]) for op, i1, i2, j1, j2 in sm.get_opcodes() if op != "equal"]


def token_change(old_lines, new_lines):
    import difflib
    a, b = C_TOKEN.findall(" ".join(old_lines)), C_TOKEN.findall(" ".join(new_lines))
    add, rem = [], []
    for op, i1, i2, j1, j2 in difflib.SequenceMatcher(None, a, b, autojunk=False).get_opcodes():
        if op in ("insert", "replace"):
            add += b[j1:j2]
        if op in ("delete", "replace"):
            rem += a[i1:i2]
    return add, rem


QUESTION_TAIL = "어느 부분을 어떻게 바꾸면 될지 스스로 생각해 볼까요?"


def ensure_question(h, check):
    """질문으로 끝나지 않는 것만 문제인 힌트는 끝에 짧은 질문을 붙인다 (규칙 4를 모델이 놓치는 경우가 잦음)."""
    if check(h) == ["질문으로 끝나지 않음"]:
        h2 = h.rstrip() + " " + QUESTION_TAIL
        if not check(h2):
            return h2
    return h


def logic_leak(code, hint):
    """고친 코드가 없는 논리 오류용 유출 규칙: 고치라는 말과 함께 학생 코드에 없는 코드 조각(따옴표·백틱 안)을 쓰면 유출."""
    for s in re.split(r"(?<=[.?!])\s+|\n+", hint):
        frags = re.findall(r"`([^`]+)`|\"([^\"]+)\"|'([^']+)'", s)
        frags = [x for g in frags for x in g if x]
        if DIRECTIVE.search(s) and any(re.sub(r"\s", "", f) not in re.sub(r"\s", "", code) for f in frags):
            return True
    return False


# ---------------------------------------------------------------- 5. 세션: 학생 제출 하나
class Cancelled(Exception):
    """학생이 코드를 고쳐 새 세션이 시작되면, 이전 세션의 3단계 미리 만들기를 멈춘다."""


class Session:
    def __init__(self, tutor, code, task, tests):
        self.t, self.code, self.task, self.tests = tutor, code, task, tests
        self._pref = None
        tutor.current = self
        self.run = compile_and_run(code, tests)
        self.kind, self.info, self.cache, self.log = None, {}, {}, []
        if self.run["status"] == "compile_error":
            self.kind = "compile"
            tpl = compile_template(self.run["stderr"]) or link_template(code, self.run["stderr"])
            self.info = {"template": tpl, "diag": tutor.diagnoser(code, self.run["stderr"]) if tutor.diagnoser else None}
        elif self.run["status"] == "fail":
            fails = [r for r in self.run["tests"] if r["kind"] != "pass"]
            order = ["wrong", "crash", "timeout", "extra", "ws"]  # 값이 틀린 것을 먼저 다룬다
            fail = sorted(fails, key=lambda r: order.index(r["kind"]))[0]
            self.kind, self.info = "logic", {"fail": fail, "type": fail["kind"]}
        else:
            self.kind = "pass"

    def summary(self):
        if self.kind == "compile":
            d = self.info["diag"]
            tp = self.info["template"]
            s = f"컴파일 오류 | {tp['line']}번째 줄 | 템플릿: {tp['template']}"
            if d:
                s += f" | 분류기: {'기타' if d['label'] is None else repr(d['label'])} (확신 {d['prob']:.2f})"
            return s
        if self.kind == "logic":
            r = self.run["tests"]
            return f"테스트 {sum(x['kind'] == 'pass' for x in r)}/{len(r)} 통과 | 처음 다룰 실패: {self.info['type']}"
        return "모든 테스트 통과"

    def hint(self, level):
        t0 = time.time()
        if level == 3 and self._pref is not None:
            self._pref.join()  # 미리 만들던 3단계가 끝날 때까지 기다린다 (보통 이미 끝나 있음)
        if level in self.cache:
            if level == 3 and self.info.get("l3_prefetched") and not any(x["level"] == 3 for x in self.log):
                self.log.append({"level": 3, "sec": round(time.time() - t0, 1), "hint": self.cache[3], "prefetched": True,
                                 "gen_sec": self.info.get("l3_gen_sec")})
            return self.cache[level]
        h = self._hint(level)
        self.log.append({"level": level, "sec": round(time.time() - t0, 1), "hint": h})
        self.cache[level] = h
        if level in (1, 2):
            self.prefetch_l3()
        return h

    # ---- 3단계 미리 만들기 (2026-11-13): 숨은 수정 검증으로 3단계가 평균 20초가 되어, 학생이 1·2단계를 읽는 동안
    #      백그라운드에서 3단계를 만들어 둔다. 학생이 코드를 고쳐 새 세션이 생기면 다음 LLM 호출 전에 멈춘다.
    def needs_llm_l3(self):
        return bool(self.t.llm) and (self.kind == "compile" or (self.kind == "logic" and self.info["type"] not in ("ws", "extra")))

    def prefetch_l3(self):
        if not getattr(self.t, "prefetch", False) or self._pref is not None or 3 in self.cache or not self.needs_llm_l3():
            return

        def work():
            t0 = time.time()
            try:
                h = self._hint(3)
            except Cancelled:
                self.info["l3_cancelled"] = True
                return
            self.cache[3] = h
            self.info["l3_prefetched"], self.info["l3_gen_sec"] = True, round(time.time() - t0, 1)
        self._pref = threading.Thread(target=work, daemon=True)
        self._pref.start()

    def _chat(self, *a, **k):
        """LLM 호출. 백그라운드 미리 만들기 중이고 이 세션이 더는 현재 세션이 아니면 멈춘다."""
        if threading.current_thread() is self._pref and self.t.current is not self:
            raise Cancelled
        lock = getattr(self.t.llm, "lock", None)
        if lock is None:
            return self.t.llm.chat(*a, **k)
        with lock:
            return self.t.llm.chat(*a, **k)

    def _hint(self, level):
        if self.kind == "pass":
            return "모든 테스트를 통과했습니다. 잘했어요!"
        if self.kind == "compile":
            tp = self.info["template"]
            if level == 1:
                return tp["level1"]
            if level == 2:
                return tp["level2"]
            return self._compile_l3()
        f, typ = self.info["fail"], self.info["type"]
        l1, l2, l3 = LOGIC_T[typ]
        fill = dict(input=f["input"].strip() or "(없음)", expected=f["expected"].strip(), actual=f["actual"].strip())
        if typ in ("ws", "extra"):  # 출력 형식 문제는 공백·줄바꿈을 그대로 보여 준다
            fill = dict(input=fill["input"], expected=show(f["expected"]), actual=show(f["actual"]))
        if level == 1:
            return l1
        if level == 2:
            return l2.format(**fill)
        if typ in ("ws", "extra"):
            return l3
        return self._logic_l3()

    # ---- 3단계: 그리디 후보가 검사를 통과하면 바로 쓰고, 아니면 샘플 후보 2개를 더 만들어
    #      위반이 가장 적은 것을 고른다. 모두 유출이면 기본 힌트 (2026-11-12 팀 결정: 대기 시간 단축)
    def _generate(self, make, check):
        cands = [make(False, 0)]
        if check(cands[0]):
            cands += [make(True, s) for s in (1, 2)]
        return cands

    def _pick(self, cands, check):
        scored = [(len(check(h)), any(("유출" in x or x == "코드블록") for x in check(h)), i, h) for i, h in enumerate(cands)]
        ok = [s for s in scored if not s[1]]
        self.info["l3_candidates"] = [(h, check(h)) for h in cands]
        return ensure_question(min(ok)[3], check) if ok else None

    def verified_repair(self, result, hint=None, tries=3):
        """수정 코드를 만들고 검증한다. 바뀐 줄이 적은 것을 고른다.
        - 논리 오류: clang 컴파일 + 모든 테스트 통과.
        - 컴파일 오류 (2026-11-15 변경): 컴파일 오류만 고치게 하고 컴파일 통과로 검증, 주 변경은 컴파일러가 가리킨 줄의 변경.
          버그가 여럿인 코드(후배 실험 본 문제)에서 3단계가 지금 컴파일 오류 대신 다른 버그를 다루지 않게 한다.
        돌려주는 값: (주 변경 묶음 (줄 번호, 옛 줄들, 새 줄들), 모든 변경 묶음) 또는 None"""
        if "repair" in self.info:
            return self.info["repair"]
        n = self.code.count("\n") + 1
        compile_only = self.kind == "compile"
        m = ERR.search(self.run.get("stderr") or "") if compile_only else None
        err_line = int(m.group(1)) if m else None
        msgs = repair_messages(self.task, self.code, result, hint, compile_only=compile_only)
        best, tried = None, []
        for k in range(tries):
            out = self._chat(msgs, max_new=900, sample=k > 0, seed=k, **({"use_adapter": False} if getattr(self.t.llm, "adapter", None) else {}))[0]
            fixed = extract_code(out)
            ok = False
            if fixed and fixed.strip() != self.code.strip():
                r = compile_and_run(fixed, self.tests)
                ok = r["status"] != "compile_error" if (compile_only or not self.tests) else r["status"] == "pass"
            hunks = diff_hunks(self.code, fixed) if ok else []
            changed = sum(max(len(o), len(nw)) for _, o, nw in hunks)
            tried.append({"ok": ok, "changed": changed})
            if ok and 0 < changed <= max(5, n // 3) and (best is None or changed < best[1]):
                best = (hunks, changed)
            if best and best[1] <= 1:
                break
        self.info["repair_tries"] = tried
        if not best:
            self.info["repair"] = None
            return None
        hunks = best[0]
        main = pick_main_hunk(hunks, err_line)
        self.info["repair"] = (main, hunks)
        return self.info["repair"]

    def repair_diagnosis(self, repair):
        """검증된 수정에서 LLM용 진단 문장과 검사기 사례를 만든다 (고친 줄 자체는 진단에 넣지 않는다)."""
        (line, old, new), hunks = repair
        add, rem = token_change(old, new)
        where = f"{line}번째 줄" if old else f"{line}번째 줄 다음"
        parts = [f"{where}({' / '.join(x.strip() for x in old) or '빠진 문장'})을 고쳐야 한다."]
        if add:
            parts.append("고치면서 새로 들어가는 것: " + ", ".join(dict.fromkeys(add)))
        if rem:
            parts.append("고치면서 빠지는 것: " + ", ".join(dict.fromkeys(rem)))
        others = [h[0] for h in hunks if h[0] != line]
        if others and self.kind != "compile":  # 컴파일 오류 단계에서는 다른 버그 위치를 LLM에 알리지 않는다
            parts.append("다른 곳(" + ", ".join(f"{x}번째 줄" for x in others) + ")도 고쳐야 하지만 지금은 이 줄만 다룬다.")
        parts.append("이 수정으로 컴파일이 됨을 확인했다." if self.kind == "compile" else "이 수정으로 컴파일과 모든 테스트가 통과함을 확인했다.")
        case = {"buggy_line": " ".join(old), "fixed_lines": new or [""], "fix": [], "code": self.code}
        return " ".join(parts), case, line

    def _l3_with_repair(self, result, hint, fallback_line):
        """검증된 수정이 있으면 그 진단으로 3단계 힌트를 만든다. 없으면 None."""
        rep = self.verified_repair(result, hint)
        if not rep:
            return None
        diagnosis, case, line = self.repair_diagnosis(rep)
        self.info["repair_diagnosis"] = diagnosis
        shots = None
        if self.t.selector:
            m = ERR.search(self.run.get("stderr") or "") if self.kind == "compile" else None
            shots = self.t.selector.select(self.kind, m.group(2) if m else result, case["buggy_line"], diagnosis, self.code)
            self.info["fewshot_ids"] = self.t.selector.last
            self.info["fewshot_excluded"] = self.t.selector.excluded
        msgs = compile_messages(self.task, self.code, result, diagnosis, shots)

        def check(h):
            rs = check_hint(case, h)
            if logic_leak(self.code, h) and "수정방법 유출" not in rs:
                rs.append("수정방법 유출")
            return rs
        cands = self._generate(lambda smp, seed: self._chat(msgs, sample=smp, seed=seed)[0], check)
        best = self._pick(cands, check)
        if best:
            return best
        (_, old, new), _ = rep
        return self._default(line, change=(old, new) + token_change(old, new))

    def compile_diagnosis(self):
        """3단계 LLM에 넣을 자동 진단 문장, 학생에게 보이는 결과 문장, 검사기용 사례, 줄 번호."""
        tp, d = self.info["template"], self.info["diag"]
        line = tp["line"]
        lines = self.code.split("\n")
        buggy = lines[line - 1] if 0 < line <= len(lines) else ""
        m = ERR.search(self.run["stderr"])
        msg = m.group(2) if m else self.run["stderr"].strip().split("\n")[-1][:200]
        parts = [f"컴파일러가 가리킨 줄: {line}번째 줄 ({buggy.strip()})", f"컴파일러 메시지: {msg}"]
        concrete = []
        if d and d["label"]:
            add, rem, concrete = describe_label(d["label"])
            fix = []
            if add:
                fix.append("넣어야 할 것: " + ", ".join(add))
            if rem:
                fix.append("빼야 할 것: " + ", ".join(rem))
            parts.append(f"오류 유형 분류기(확신 {d['prob']:.2f}): 이 줄 근처에서 " + " / ".join(fix))
        if d:
            parts.append("비슷한 과거 사례(참고만, 확정 진단 아님): " + " | ".join(f"{s['before']} → {s['after']}" for s in d["similar"]))
        result = f"컴파일 오류 ({line}번째 줄): {msg}"
        case = {"buggy_line": buggy, "fixed_lines": [buggy + " " + " ".join(concrete)] if concrete else [], "fix": [], "code": self.code}
        return "\n".join(parts), result, case, line

    def _compile_l3(self):
        diagnosis, result, case, line = self.compile_diagnosis()
        if not self.t.llm:
            return self._default(line)
        if self.t.use_repair:
            h = self._l3_with_repair(result, diagnosis, line)
            if h:
                return h
        msgs = compile_messages(self.task, self.code, result, diagnosis)
        check = lambda h: check_hint(case, h)
        cands = self._generate(lambda smp, seed: self._chat(msgs, sample=smp, seed=seed)[0], check)
        best = self._pick(cands, check)
        return best or self._default(line)

    def _logic_l3(self):
        """논리 오류 3단계: 위치 찾기 프롬프트로 줄 번호만 얻고, 힌트 문장은 퓨샷 힌트 프롬프트로 새로 만든다.
        (2026-11-13 변경: 위치 찾기 설명을 그대로 쓰면 "i <= n으로 변경하면 됩니다"처럼 고칠 방법을 말해 유출이 늘었다)"""
        f = self.info["fail"]
        if not self.t.llm:
            return self._default(None)
        if f["kind"] in ("timeout", "crash"):
            result = f"컴파일은 성공. 입력: {f['input'].strip()} / " + ("시간 안에 끝나지 않음" if f["kind"] == "timeout" else "실행 중 비정상 종료")
        else:
            result = f"컴파일은 성공. 입력: {f['input'].strip()} / 실행 결과: {f['actual'].strip()} (기대 출력: {f['expected'].strip()})"
        if self.t.use_repair:
            h = self._l3_with_repair(result, None, None)
            if h:
                return h
        raw = self._chat(loc_messages(self.task, self.code, f), max_new=120)[0]
        self.info["l3_raw"] = [raw]
        m = re.search(r"줄\s*[:：]\s*(\d+)", raw)
        n_lines = self.code.count("\n") + 1
        line = int(m.group(1)) if m and 1 <= int(m.group(1)) <= n_lines else None
        self.info["loc_line"] = line
        if line is None:
            return self._default(None)
        code_line = self.code.split("\n")[line - 1].strip()
        diagnosis = f"{line}번째 줄({code_line})에서 실패한 테스트의 값이 기대와 달라지기 시작한다."
        msgs = compile_messages(self.task, self.code, result, diagnosis)

        def check(h):
            # 고친 줄을 모르므로 fixed_lines는 비운다 (v3 때는 학생 줄을 넣어, 학생 줄을 인용만 해도 유출로 잡혔다)
            rs = check_hint({"buggy_line": code_line, "fixed_lines": [], "fix": [], "code": self.code}, h)
            if logic_leak(self.code, h):
                rs.append("수정방법 유출")
            return rs
        cands = self._generate(lambda smp, seed: self._chat(msgs, sample=smp, seed=seed)[0], check)
        return self._pick(cands, check) or self._default(line)

    def _default(self, line, change=None):
        """필수 3: 유형별 기본 힌트 (src/default_hints.py). 고른 유형은 info["l3_default"]에 남긴다.
        change = (옛 줄들, 새 줄들, 넣은 토큰, 뺀 토큰): 숨은 수정이 있으면 그 내용으로 개념 유형을 고른다(학생에게 토큰은 보이지 않음)."""
        tp, fail = self.info.get("template") or {}, self.info.get("fail") or {}
        h, key = default_l3(self.kind, line, template=tp.get("template"), fail_kind=fail.get("kind"), change=change)
        self.info["l3_default"] = key
        return h


class Tutor:
    def __init__(self, model_dir="unixcoder_k56", tegcer_csv="tegcer/data/input/dataset.csv", load_models=True, use_repair=True,
                 fewshot_pool=None, fewshot_dedup=None, prefetch=True, adapter=None):
        self.diagnoser = self.llm = None
        self.use_repair = use_repair
        self.prefetch = prefetch  # 1·2단계를 보여 줄 때 3단계를 백그라운드로 미리 만든다 (화면용, 평가 코드는 hint(3)만 불러 영향 없음)
        self.current = None
        # 개선 2번: 후보 모음 json 경로를 주면 사례별 퓨샷, 없으면 고정 FEWSHOT 4개
        self.selector = FewshotSelector(json.load(open(fewshot_pool, encoding="utf-8")), dedup=fewshot_dedup) if fewshot_pool else None
        if load_models:
            t0 = time.time()
            self.diagnoser = CompileDiagnoser(model_dir, tegcer_csv)
            print(f"진단·검색 부품 로드 {time.time() - t0:.0f}초")
            t0 = time.time()
            self.llm = HintLLM(adapter=adapter)
            print(f"Qwen2.5-Coder 7B 로드 {time.time() - t0:.0f}초")

    def start(self, code, task="", tests=()):
        return Session(self, code, task, list(tests))
