"""후배 실험 문제 4개 (직접 작성, 시험 사례 50개·퓨샷 예시·시연 사례와 겹치지 않음).
- 본 문제 P, Q: 도구(우리 튜터 또는 ChatGPT)를 쓰며 10분. 버그 2개(컴파일 오류 1 + 논리 오류 1).
- 전이 문제 P2, Q2: 도구 없이 4분. 본 문제의 논리 오류와 같은 개념을 다른 맥락에 넣은 버그 1개.
fixed는 정답 확인용이며 참가자에게 보여 주지 않는다."""
PROBLEMS = {
    "P": dict(
        title="세 수의 합과 평균",
        task="정수 3개를 입력받아 합과 평균을 공백 하나로 구분해 한 줄에 출력하시오. 평균은 소수 둘째 자리까지 출력한다.",
        concepts=["선언하지 않은 이름(오타)", "정수 나눗셈"],
        code='#include <stdio.h>\n\nint main(void) {\n    int a, b, c, sum;\n    double avg;\n    scanf("%d %d %d", &a, &b, &c);\n    sum = a + b + c;\n    avg = sume / 3;\n    printf("%d %.2f\\n", sum, avg);\n    return 0;\n}',
        fixed='#include <stdio.h>\n\nint main(void) {\n    int a, b, c, sum;\n    double avg;\n    scanf("%d %d %d", &a, &b, &c);\n    sum = a + b + c;\n    avg = sum / 3.0;\n    printf("%d %.2f\\n", sum, avg);\n    return 0;\n}',
        tests=[("4 5 8\n", "17 5.67\n"), ("10 0 1\n", "11 3.67\n")],
    ),
    "P2": dict(
        title="정답률",
        task="맞힌 문항 수 c와 전체 문항 수 n을 입력받아 정답률(%)을 소수 첫째 자리까지 출력하시오.",
        concepts=["정수 나눗셈"],
        code='#include <stdio.h>\n\nint main(void) {\n    int c, n;\n    scanf("%d %d", &c, &n);\n    double rate = c / n * 100;\n    printf("%.1f\\n", rate);\n    return 0;\n}',
        fixed='#include <stdio.h>\n\nint main(void) {\n    int c, n;\n    scanf("%d %d", &c, &n);\n    double rate = (double)c / n * 100;\n    printf("%.1f\\n", rate);\n    return 0;\n}',
        tests=[("7 8\n", "87.5\n"), ("3 4\n", "75.0\n")],
    ),
    "Q": dict(
        title="짝수의 합",
        task="정수 N을 입력받아 1부터 N까지의 짝수를 모두 더한 값을 출력하시오. N은 2 이상 100 이하이다.",
        concepts=["세미콜론 누락", "반복 범위(경계 값)"],
        code='#include <stdio.h>\n\nint main(void) {\n    int n, sum = 0;\n    scanf("%d", &n);\n    for (int i = 2; i < n; i += 2) {\n        sum += i;\n    }\n    printf("%d\\n", sum)\n    return 0;\n}',
        fixed='#include <stdio.h>\n\nint main(void) {\n    int n, sum = 0;\n    scanf("%d", &n);\n    for (int i = 2; i <= n; i += 2) {\n        sum += i;\n    }\n    printf("%d\\n", sum);\n    return 0;\n}',
        tests=[("10\n", "30\n"), ("8\n", "20\n")],
    ),
    "Q2": dict(
        title="거꾸로 세기",
        task="정수 N을 입력받아 N부터 1까지 한 줄에 하나씩 출력하시오. N은 1 이상 20 이하이다.",
        concepts=["반복 범위(경계 값)"],
        code='#include <stdio.h>\n\nint main(void) {\n    int n;\n    scanf("%d", &n);\n    for (int i = n; i > 1; i--) {\n        printf("%d\\n", i);\n    }\n    return 0;\n}',
        fixed='#include <stdio.h>\n\nint main(void) {\n    int n;\n    scanf("%d", &n);\n    for (int i = n; i >= 1; i--) {\n        printf("%d\\n", i);\n    }\n    return 0;\n}',
        tests=[("4\n", "4\n3\n2\n1\n"), ("1\n", "1\n")],
    ),
}
