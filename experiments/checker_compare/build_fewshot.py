# 3단계 퓨샷 예시 v2를 만들고 검증한다 (작성: 이완석, 2026-11-13)
#
# 왜 바꾸나
#   - 지금 퓨샷 4개(src/tutor.py FEWSHOT)의 [진단]은 사람이 쓴 문장("4번째 줄에서 sum을 초기화하지 않고 선언했다")이다.
#     실제 시스템이 넣는 진단은 형식이 다르다(컴파일러 줄·메시지, 분류기의 "넣어야 할 것: ';'", 비슷한 사례 /
#     논리 오류는 "N번째 줄(...)에서 실패한 테스트의 값이 기대와 달라지기 시작한다").
#     자동 평가에서 자동 진단을 넣자 유출이 8%→22%로 늘었다(docs/logs/2026-11-13_hint_ablation.md).
#     가설: 예시에서 "넣어야 할 것: ';'" 같은 진단을 받고도 기호를 말하지 않는 모습을 본 적이 없어서다.
#   - 컴파일 오류 예시가 1개뿐이고, 3단계 힌트가 모두 "N번째 줄에서 ..."로 시작한다.
#     시연에서 "7번째 줄에서 선언한 변수"처럼 예시 문장 틀을 그대로 따라 쓴 틀린 설명이 나왔다(integration 로그 문제 2).
# 무엇을 하나
#   - 기존 예시 4개의 힌트는 그대로 두고, 결과·진단만 실제 시스템 형식으로 바꾼다 (clang으로 실제 실행한 값).
#   - 새 예시 4개를 더한다: 분류기가 기호를 알려 준 컴파일 오류, 분류기가 "기타"인 컴파일 오류, 논리 오류 2개.
#   - 예시 코드는 개발용 20개, 시험용 50개, 시연 6개와 겹치지 않게 새로 썼다.
#   - 분류기·비슷한 사례 줄은 형식을 보여 주려고 직접 쓴 것이다 (분류기를 실제로 돌린 값이나 TEGCER 원문이 아니다).
#     분류기 라벨은 시연·자동 평가에서 실제로 나온 라벨 모양('2;\n+ ;', '12;\n+ TypeKind.INT\n- TypeKind.INVALID')을 따랐다.
# 확인하는 것
#   1) 버그 코드가 튜터와 같은 clang 실행에서 실제로 실패한다 (결과 문장은 실행 값으로 채움)
#   2) 고친 코드는 테스트를 통과한다
#   3) 예시 힌트가 검사기 v4를 통과한다 (고친 줄을 넣어 검사)
#   4) 다른 사례 집합과 코드가 겹치지 않는다
# 사용: python3 experiments/checker_compare/build_fewshot.py → src/fewshot.py, results/checker_compare/verify_fewshot.txt
import json, os, re, sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
sys.path[:0] = [os.path.join(ROOT, "src"), os.path.join(ROOT, "experiments", "tegcer")]
import tutor  # noqa: E402
from hint_checker import check_hint  # noqa: E402

H = "#include <stdio.h>\n\n"
EXAMPLES = [
    # ---- 기존 예시 4개 (hint_levels_v3, 김형근 작성). 힌트 문장은 그대로 둔다.
    dict(id="F1", origin="기존", task="1부터 10까지의 합을 출력하는 프로그램을 작성하시오. 기대 출력은 55이다.",
         code=H + 'int main(void) {\n    int sum;\n    for (int i = 1; i <= 10; i++) {\n        sum += i;\n    }\n    printf("%d\\n", sum);\n    return 0;\n}',
         tests=[("", "55\n")], loc_line=4, fix=(4, "    int sum = 0;"),
         hint="4번째 줄에서 합계 변수를 선언만 하고 시작 값을 정해 주지 않았습니다. 그래서 알 수 없는 값에 1부터 10까지가 더해집니다. 합계가 올바르게 나오려면 이 변수는 어떤 값에서 시작해야 할까요?"),
    dict(id="F2", origin="기존", task="원의 반지름 2.0으로 넓이를 계산해 출력하는 프로그램을 작성하시오. 기대 출력은 12.56이다.",
         code=H + 'int main(void) {\n    double r = 2.0;\n    double area = 3.14 * r * r;\n    printf("%d\\n", area);\n    return 0;\n}',
         tests=[("", "12.56\n")], loc_line=6, fix=(6, '    printf("%.2f\\n", area);'),
         hint="6번째 줄에서 실수형 변수를 정수용 서식 지정자로 출력하고 있습니다. 서식 지정자가 변수의 자료형과 맞아야 값이 제대로 나옵니다. 실수형 값을 출력할 때는 어떤 서식 지정자가 필요할까요?"),
    dict(id="F3", origin="기존", task="1부터 5까지 한 줄에 하나씩 출력하는 프로그램을 작성하시오.",
         code=H + 'int main(void) {\n    int i = 1;\n    while (i <= 5) {\n        printf("%d\\n", i);\n    }\n    return 0;\n}',
         tests=[("", "1\n2\n3\n4\n5\n")], loc_line=5, fix=(6, '        printf("%d\\n", i);\n        i++;'),
         hint="5번째 줄의 반복문 안에서 조건에 쓰인 변수의 값이 한 번도 바뀌지 않습니다. 그래서 조건이 계속 참이 되어 반복이 끝나지 않습니다. 반복할 때마다 이 변수가 어떻게 변해야 다섯 번만 출력하고 멈출까요?"),
    dict(id="F4", origin="기존", task="정수 5개를 입력받아 짝수의 개수를 출력하는 프로그램을 작성하시오.",
         code=H + 'int main(void) {\n    int count = 0, x;\n    for (int i = 0; i < 5; i++) {\n        scanf("%d", &x);\n        if (x % 2 == 0) {\n            cnt++;\n        }\n    }\n    printf("%d\\n", count);\n    return 0;\n}',
         tests=[("1 2 3 4 6\n", "3\n")], fix=(8, "            count++;"),
         clf=("12;\n+ TypeKind.INT\n- TypeKind.INVALID", 0.93),
         similar=["total = totl + x ; → total = total + x ;", "cnt ++ ; → count ++ ;", "printf ( \"%d\" , summ ) ; → printf ( \"%d\" , sum ) ;"],
         hint="8번째 줄에서 사용한 이름이 4번째 줄에서 선언한 변수 이름과 다릅니다. 컴파일러는 선언하지 않은 이름을 알 수 없어서 오류를 냅니다. 개수를 세는 변수를 선언할 때 어떤 이름으로 적었나요?"),
    # ---- 새 예시 4개 (이완석 작성)
    dict(id="F5", origin="새로 작성: 분류기가 넣을 기호를 알려 준 컴파일 오류",
         task="섭씨온도(정수)를 입력받아 화씨온도를 소수점 첫째 자리까지 출력하시오. 화씨 = 섭씨 x 1.8 + 32",
         code=H + 'int main(void) {\n    int c;\n    scanf("%d", &c);\n    double f = c * 1.8 + 32\n    printf("%.1f\\n", f);\n    return 0;\n}',
         tests=[("100\n", "212.0\n")], fix=(6, "    double f = c * 1.8 + 32;"),
         clf=("2;\n+ ;", 0.98),
         similar=["int d = b * b - 4 * a * c → int d = b * b - 4 * a * c ;", "sum = sum + i → sum = sum + i ;", "avg = total / n → avg = total / n ;"],
         hint="화씨온도를 계산하는 6번째 줄의 선언은 끝났다는 표시 없이 다음 줄로 넘어갑니다. 그래서 컴파일러는 이 선언이 아직 이어진다고 보고 printf 앞에서 멈췄습니다. C에서 한 문장이 끝났다는 것을 컴파일러에게 알리는 방법은 무엇이었나요?"),
    dict(id="F6", origin="새로 작성: 분류기가 '기타'인 컴파일 오류",
         task="정수 두 개를 입력받아 합을 변수 sum에 저장한 뒤 출력하시오.",
         code=H + 'int main(void) {\n    int a, b, sum;\n    scanf("%d %d", &a, &b);\n    a + b = sum;\n    printf("%d\\n", sum);\n    return 0;\n}',
         tests=[("2 5\n", "7\n")], fix=(6, "    sum = a + b;"),
         clf=None,
         similar=["a * b = c ; → c = a * b ;", "x + 1 = y ; → y = x + 1 ;", "n % 10 = d ; → d = n % 10 ;"],
         hint="대입 연산자는 오른쪽에서 계산한 값을 왼쪽에 있는 변수 하나에 저장합니다. 그런데 6번째 줄에서는 왼쪽에 변수가 아니라 계산식이 있어서, 컴파일러가 값을 저장할 곳을 찾지 못했습니다. 합계를 담을 변수는 등호의 어느 쪽에 있어야 할까요?"),
    dict(id="F7", origin="새로 작성: 논리 오류 (경계 값)",
         task="점수(0~100)를 입력받아 60점 이상이면 pass, 아니면 fail을 출력하시오.",
         code=H + 'int main(void) {\n    int score;\n    scanf("%d", &score);\n    if (score > 60) {\n        printf("pass\\n");\n    } else {\n        printf("fail\\n");\n    }\n    return 0;\n}',
         tests=[("75\n", "pass\n"), ("60\n", "pass\n")], loc_line=6, fix=(6, "    if (score >= 60) {"),
         hint="실패한 입력이 정확히 60점이라는 점에 주목해 보세요. 6번째 줄의 조건은 60보다 큰 점수만 통과시키고 있어서, 과제가 말한 '60점 이상'과 경계에서 한 점이 어긋납니다. 60점은 이 조건에서 참일까요, 거짓일까요?"),
    dict(id="F8", origin="새로 작성: 논리 오류 (누적)",
         task="정수 N을 입력받아 1부터 N까지의 합을 출력하시오.",
         code=H + 'int main(void) {\n    int n, sum = 0;\n    scanf("%d", &n);\n    for (int i = 1; i <= n; i++) {\n        sum = i;\n    }\n    printf("%d\\n", sum);\n    return 0;\n}',
         tests=[("4\n", "10\n")], loc_line=7, fix=(7, "        sum += i;"),
         hint="입력이 4일 때 기대한 값은 10인데 4가 나왔습니다. 7번째 줄은 반복할 때마다 sum에 i를 새로 저장하기 때문에, 앞에서 모아 둔 값이 매번 지워지고 마지막 i만 남습니다. 지금까지의 합을 유지하면서 i를 보태려면 이 줄이 무엇을 해야 할까요?"),
]


def apply_fix(code, fix):
    ln, new = fix
    lines = code.split("\n")
    old = lines[ln - 1]
    lines[ln - 1:ln] = new.split("\n")
    return "\n".join(lines), old.strip(), [l.strip() for l in new.split("\n")]


def build():
    T = tutor.Tutor(load_models=False)
    built, log, problems = [], [], []
    for e in EXAMPLES:
        s = T.start(e["code"], e["task"], e["tests"])
        fixed_code, buggy, fixed_lines = apply_fix(e["code"], e["fix"])
        fixed_run = tutor.compile_and_run(fixed_code, e["tests"])
        if s.kind == "compile":
            # 실제 시스템과 같은 형식: compile_diagnosis()에 분류기·비슷한 사례 줄을 덧붙인다
            s.info["diag"] = {"line": s.info["template"]["line"], "label": e["clf"][0] if e.get("clf") else None,
                              "prob": e["clf"][1] if e.get("clf") else 0.55,
                              "similar": [dict(zip(("before", "after"), x.split(" → "))) for x in e["similar"]]}
            diagnosis, result, _, line = s.compile_diagnosis()
        elif s.kind == "logic":
            f = s.info["fail"]
            if f["kind"] in ("timeout", "crash"):
                result = f"컴파일은 성공. 입력: {f['input'].strip()} / " + ("시간 안에 끝나지 않음" if f["kind"] == "timeout" else "실행 중 비정상 종료")
            else:
                result = f"컴파일은 성공. 입력: {f['input'].strip()} / 실행 결과: {f['actual'].strip()} (기대 출력: {f['expected'].strip()})"
            line = e["loc_line"]
            code_line = e["code"].split("\n")[line - 1].strip()
            diagnosis = f"{line}번째 줄({code_line})에서 실패한 테스트의 값이 기대와 달라지기 시작한다."
        else:
            problems.append(f"{e['id']}: 버그 코드가 테스트를 통과함")
            continue
        reasons = check_hint({"buggy_line": buggy, "fixed_lines": fixed_lines, "fix": [], "code": e["code"]}, e["hint"])
        if fixed_run["status"] != "pass":
            problems.append(f"{e['id']}: 고친 코드가 테스트를 통과하지 못함")
        if reasons:
            problems.append(f"{e['id']}: 예시 힌트가 검사기에 걸림 {reasons}")
        built.append((e["task"], e["code"], result, diagnosis, e["hint"]))
        log += [f"=== {e['id']} ({e['origin']}) | 시스템 판정: {s.summary()} | 고친 코드: {fixed_run['status']} | 검사기: {reasons or '통과'}",
                "[결과]", result, "[진단]", diagnosis, "[힌트]", e["hint"], ""]
    return built, log, problems


def overlap_check():
    """다른 사례 집합과 코드가 겹치는지 (공백 무시 완전 일치, 버그 줄 일치)"""
    sq = lambda t: re.sub(r"\s+", "", t)
    others = {}
    tc = json.load(open(os.path.join(ROOT, "results/test_cases/test_cases_v1.json"), encoding="utf-8"))["cases"]
    others.update({f"시험 {c['id']}": c["code"] for c in tc})
    from demo_cases import DEMO
    others.update({f"시연 {d['id']}": d["code"] for d in DEMO})
    nb = json.load(open(os.path.join(ROOT, "experiments/hint_quality/hint_levels_v3.ipynb"), encoding="utf-8"))
    dev = json.loads(re.search(r"json\.loads\(r'''(.*?)'''\)", "".join(nb["cells"][2]["source"]), re.S).group(1))
    others.update({f"개발 {c['id']}": c["code"] for c in dev})
    hits = []
    for e in EXAMPLES:
        if e["origin"] == "기존":
            continue
        buggy = sq(e["code"].split("\n")[e["fix"][0] - 1])
        for k, code in others.items():
            if sq(e["code"]) == sq(code) or (len(buggy) > 8 and buggy in sq(code)):
                hits.append(f"{e['id']} ↔ {k}")
    return hits, len(others)


if __name__ == "__main__":
    built, log, problems = build()
    hits, n_other = overlap_check()
    head = [f"퓨샷 예시 v2: {len(built)}개 (기존 4 + 새로 4) / 실행: 튜터와 같은 clang -w / 검사기: src/hint_checker.py",
            f"문제: {len(problems)}개" + "".join(f"\n  {p}" for p in problems),
            f"다른 사례와 겹침 (시험·시연·개발 {n_other}개와 비교): {len(hits)}개" + "".join(f"\n  {h}" for h in hits), ""]
    os.makedirs(os.path.join(ROOT, "results/checker_compare"), exist_ok=True)
    open(os.path.join(ROOT, "results/checker_compare/verify_fewshot.txt"), "w", encoding="utf-8").write("\n".join(head + log))
    with open(os.path.join(ROOT, "src/fewshot.py"), "w", encoding="utf-8") as f:
        f.write('"""3단계 힌트 퓨샷 예시 v2 (이완석, 2026-11-13). 이 파일은 experiments/checker_compare/build_fewshot.py가 만든다. 직접 고치지 말 것.\n'
                '(문제, 학생 코드, 컴파일·실행 결과, 진단, 힌트) 순서. 결과·진단은 실제 시스템이 3단계 LLM에 넣는 형식과 같다.\n'
                'F1~F4: 기존 예시(힌트 문장 유지), F5~F8: 새 예시. 분류기·비슷한 사례 줄은 형식을 보여 주려고 직접 쓴 것."""\n')
        f.write("FEWSHOT_V2 = " + json.dumps(built, ensure_ascii=False, indent=1) + "\n")
    print("\n".join(head))
    sys.exit(1 if problems or hits else 0)
