# 힌트 생성 시험 사례 50개 정의 (작성: 이완석, 2026-11-12)
#
# - 개발용 사례(hint_levels_v3의 T01~T18, C1~C5)와 퓨샷 예시 4개에 쓰인 코드와 겹치지 않도록 새로 작성했다.
#   오류 종류는 겹칠 수 있지만(예: 세미콜론 누락) 코드와 문제 상황은 모두 다르다.
# - "result"(컴파일·실행 결과)는 여기서 적지 않는다. build_test_cases.py가 gcc로 실제 실행해 채운다.
# - fixes: (줄 번호, 그 줄의 원래 내용, 바꿀 내용). 바꿀 내용이 None이면 그 줄을 지운다.
#   바꿀 내용에 줄바꿈이 있으면 여러 줄로 늘어난다. build_test_cases.py가 원래 내용이 맞는지 확인한다.
# - line_no: 진단이 가리키는 줄(학생이 다시 봐야 할 줄). diagnosis의 {n}에 들어간다.
# - kind: compile_error(컴파일 실패) / link_error(링크 실패) / warning(경고만 나고 실행됨) / logic(경고 없이 컴파일되지만 결과가 틀림)
# - ub: 정의되지 않은 동작이라 실행 결과가 환경마다 다를 수 있는 사례

H = "#include <stdio.h>\n\n"

CASES = [
# ───────────────────────── 컴파일 오류 (S01~S26) ─────────────────────────
dict(id="S01", kind="compile_error", category="문법: 세미콜론", concept=["세미콜론", "문장의 끝"],
     task="정수 하나를 입력받아 그 수의 제곱을 출력하는 프로그램을 작성하시오.",
     stdin="4\n", expected="16\n",
     code=H + r'''int main(void) {
    int n;
    scanf("%d", &n)
    printf("%d\n", n * n);
    return 0;
}''',
     line_no=5, fixes=[(5, '    scanf("%d", &n)', '    scanf("%d", &n);')],
     diagnosis="{n}번째 줄 scanf 문장 끝에 세미콜론이 빠져 있다."),

dict(id="S02", kind="compile_error", category="문법: 세미콜론", concept=["세미콜론", "변수 선언"],
     task="정수를 입력받아 양수이면 positive, 아니면 not positive를 출력하는 프로그램을 작성하시오.",
     stdin="-3\n", expected="not positive\n",
     code=H + r'''int main(void) {
    int x
    scanf("%d", &x);
    if (x > 0) {
        printf("positive\n");
    } else {
        printf("not positive\n");
    }
    return 0;
}''',
     line_no=4, fixes=[(4, '    int x', '    int x;')],
     diagnosis="{n}번째 줄 변수 선언 끝에 세미콜론이 빠져 있다."),

dict(id="S03", kind="compile_error", category="문법: 중괄호", concept=["중괄호 짝", "블록"],
     task="1부터 5까지의 정수를 한 줄에 하나씩 출력하는 프로그램을 작성하시오.",
     stdin="", expected="1\n2\n3\n4\n5\n",
     code=H + r'''int main(void) {
    for (int i = 1; i <= 5; i++) {
        printf("%d\n", i);
    return 0;
}''',
     line_no=5, fixes=[(5, '        printf("%d\\n", i);', '        printf("%d\\n", i);\n    }')],
     diagnosis="{n}번째 줄 뒤에 for 문을 닫는 중괄호가 빠져 있다."),

dict(id="S04", kind="compile_error", category="문법: 중괄호", concept=["중괄호 짝", "if-else 블록"],
     task="정수를 입력받아 짝수이면 even과 그 수의 절반을 줄을 바꿔 출력하고, 홀수이면 odd를 출력하는 프로그램을 작성하시오.",
     stdin="8\n", expected="even\n4\n",
     code=H + r'''int main(void) {
    int n;
    scanf("%d", &n);
    if (n % 2 == 0)
        printf("even\n");
        printf("%d\n", n / 2);
    else
        printf("odd\n");
    return 0;
}''',
     line_no=6, fixes=[(6, '    if (n % 2 == 0)', '    if (n % 2 == 0) {'), (9, '    else', '    } else')],
     diagnosis="{n}번째 줄 if 문에서 실행할 문장이 두 개인데 중괄호로 묶지 않아, 아래의 else가 짝이 되는 if를 잃었다."),

dict(id="S05", kind="compile_error", category="선언: 대소문자", concept=["대소문자 구분", "변수 이름"],
     task="직사각형의 가로와 세로(정수)를 입력받아 넓이를 출력하는 프로그램을 작성하시오.",
     stdin="3 4\n", expected="12\n",
     code=H + r'''int main(void) {
    int width, height, area;
    scanf("%d %d", &width, &height);
    area = width * height;
    printf("%d\n", Area);
    return 0;
}''',
     line_no=7, fixes=[(7, '    printf("%d\\n", Area);', '    printf("%d\\n", area);')],
     diagnosis="{n}번째 줄에서 변수 area를 대문자 Area로 적었다. C는 대소문자를 구분하므로 Area는 선언되지 않은 이름이다."),

dict(id="S06", kind="link_error", category="선언: 함수 이름 오타", concept=["함수 이름", "철자"],
     task="Hello, C!를 출력하는 프로그램을 작성하시오.",
     stdin="", expected="Hello, C!\n",
     code=H + r'''int main(void) {
    pritnf("Hello, C!\n");
    return 0;
}''',
     line_no=4, fixes=[(4, '    pritnf("Hello, C!\\n");', '    printf("Hello, C!\\n");')],
     diagnosis="{n}번째 줄에서 출력 함수 printf의 철자를 틀리게 적었다."),

dict(id="S07", kind="warning", category="선언: 헤더 누락", concept=["#include", "헤더 파일"],
     task="반지름(정수)을 입력받아 원의 둘레(2 x 3.14 x 반지름)를 소수점 둘째 자리까지 출력하는 프로그램을 작성하시오.",
     stdin="2\n", expected="12.56\n",
     code=r'''int main(void) {
    int r;
    scanf("%d", &r);
    printf("%.2f\n", 2 * 3.14 * r);
    return 0;
}''',
     line_no=1, fixes=[(1, 'int main(void) {', '#include <stdio.h>\n\nint main(void) {')],
     diagnosis="{n}번째 줄 앞에 표준 입출력 헤더(stdio.h)를 포함하는 줄이 없다. gcc 13에서는 경고만 나지만 gcc 14부터는 컴파일 오류다."),

dict(id="S08", kind="compile_error", category="문법: 괄호", concept=["괄호 짝", "함수 호출"],
     task="정수 두 개를 입력받아 더 큰 수를 출력하는 프로그램을 작성하시오.",
     stdin="7 12\n", expected="12\n",
     code=H + r'''int main(void) {
    int a, b;
    scanf("%d %d", &a, &b);
    if (a > b) {
        printf("%d\n", a;
    } else {
        printf("%d\n", b);
    }
    return 0;
}''',
     line_no=7, fixes=[(7, '        printf("%d\\n", a;', '        printf("%d\\n", a);')],
     diagnosis="{n}번째 줄 printf 호출에서 닫는 괄호가 빠져 있다."),

dict(id="S09", kind="compile_error", category="문법: 괄호", concept=["괄호 짝", "if 조건"],
     task="나이를 입력받아 20 이상이면 adult, 아니면 minor를 출력하는 프로그램을 작성하시오.",
     stdin="19\n", expected="minor\n",
     code=H + r'''int main(void) {
    int age;
    scanf("%d", &age);
    if (age >= 20 {
        printf("adult\n");
    } else {
        printf("minor\n");
    }
    return 0;
}''',
     line_no=6, fixes=[(6, '    if (age >= 20 {', '    if (age >= 20) {')],
     diagnosis="{n}번째 줄 if 조건을 닫는 괄호가 빠져 있다."),

dict(id="S10", kind="compile_error", category="문법: for 문 구분자", concept=["for 문 형식", "세미콜론"],
     task="정수 n을 입력받아 1부터 n까지의 짝수의 합을 출력하는 프로그램을 작성하시오.",
     stdin="10\n", expected="30\n",
     code=H + r'''int main(void) {
    int n, sum = 0;
    scanf("%d", &n);
    for (int i = 2, i <= n; i += 2) {
        sum += i;
    }
    printf("%d\n", sum);
    return 0;
}''',
     line_no=6, fixes=[(6, '    for (int i = 2, i <= n; i += 2) {', '    for (int i = 2; i <= n; i += 2) {')],
     diagnosis="{n}번째 줄 for 문 괄호 안의 첫 번째 구분 기호가 세미콜론이 아니라 쉼표로 되어 있다."),

dict(id="S11", kind="compile_error", category="문법: 인자 구분자", concept=["함수 인자", "쉼표"],
     task="정수 두 개를 입력받아 두 수의 합과 차를 한 줄에 공백으로 구분해 출력하는 프로그램을 작성하시오.",
     stdin="9 4\n", expected="13 5\n",
     code=H + r'''int main(void) {
    int a, b;
    scanf("%d %d", &a, &b);
    printf("%d %d\n", a + b; a - b);
    return 0;
}''',
     line_no=6, fixes=[(6, '    printf("%d %d\\n", a + b; a - b);', '    printf("%d %d\\n", a + b, a - b);')],
     diagnosis="{n}번째 줄 printf의 두 인자 사이를 쉼표가 아니라 세미콜론으로 구분했다."),

dict(id="S12", kind="compile_error", category="문법: 연산자 생략", concept=["곱셈 연산자", "수식"],
     task="직사각형의 가로 a와 세로 b(정수)를 입력받아 둘레 2(a+b)를 출력하는 프로그램을 작성하시오.",
     stdin="3 5\n", expected="16\n",
     code=H + r'''int main(void) {
    int a, b;
    scanf("%d %d", &a, &b);
    printf("%d\n", 2(a + b));
    return 0;
}''',
     line_no=6, fixes=[(6, '    printf("%d\\n", 2(a + b));', '    printf("%d\\n", 2 * (a + b));')],
     diagnosis="{n}번째 줄 수식에서 2와 괄호 사이에 곱셈 연산자가 빠져 있다. C에서는 곱셈 기호를 생략할 수 없다."),

dict(id="S13", kind="compile_error", category="선언: 변수의 범위", concept=["변수의 유효 범위", "for 문 변수"],
     task="제곱이 100보다 커지는 가장 작은 양의 정수를 반복문으로 찾아 출력하는 프로그램을 작성하시오.",
     stdin="", expected="11\n",
     code=H + r'''int main(void) {
    for (int i = 1; i * i <= 100; i++) {
    }
    printf("%d\n", i);
    return 0;
}''',
     line_no=6, fixes=[(4, '    for (int i = 1; i * i <= 100; i++) {', '    int i;\n    for (i = 1; i * i <= 100; i++) {')],
     diagnosis="{n}번째 줄에서 쓰는 i는 for 문 괄호 안에서 선언되어, 반복문이 끝나면 사라진다."),

dict(id="S14", kind="compile_error", category="선언: 함수 선언 순서", concept=["함수 원형", "선언 순서"],
     task="정수 두 개를 입력받아 평균을 계산하는 함수를 만들어, 평균을 소수점 첫째 자리까지 출력하시오.",
     stdin="3 4\n", expected="3.5\n",
     code=H + r'''int main(void) {
    int a, b;
    scanf("%d %d", &a, &b);
    printf("%.1f\n", average(a, b));
    return 0;
}

double average(int x, int y) {
    return (x + y) / 2.0;
}''',
     line_no=6, fixes=[(1, '#include <stdio.h>', '#include <stdio.h>\n\ndouble average(int x, int y);')],
     diagnosis="{n}번째 줄에서 average 함수를 호출하는 시점에 함수가 아직 선언되지 않았다. 함수 정의가 main 뒤에 있고 앞에 함수 원형도 없다."),

dict(id="S15", kind="compile_error", category="함수 호출: 인자 수", concept=["함수 인자 개수", "함수 호출"],
     task="정수 b와 e를 입력받아 b의 e제곱을 반복문으로 계산하는 함수 power를 만들어 결과를 출력하시오.",
     stdin="2 5\n", expected="32\n",
     code=H + r'''int power(int base, int exp) {
    int result = 1;
    for (int i = 0; i < exp; i++) {
        result *= base;
    }
    return result;
}

int main(void) {
    int b, e;
    scanf("%d %d", &b, &e);
    printf("%d\n", power(b));
    return 0;
}''',
     line_no=14, fixes=[(14, '    printf("%d\\n", power(b));', '    printf("%d\\n", power(b, e));')],
     diagnosis="{n}번째 줄 power 함수를 호출할 때 인자를 하나만 넘겼다. 함수는 인자 두 개를 받는다."),

dict(id="S16", kind="compile_error", category="타입: 배열 초기화", concept=["배열 초기화", "선언과 대입"],
     task="크기 3인 배열에 10, 20, 30을 저장하고 세 값의 합을 출력하는 프로그램을 작성하시오.",
     stdin="", expected="60\n",
     code=H + r'''int main(void) {
    int arr[3];
    arr = {10, 20, 30};
    printf("%d\n", arr[0] + arr[1] + arr[2]);
    return 0;
}''',
     line_no=5, fixes=[(4, '    int arr[3];', '    int arr[3] = {10, 20, 30};'), (5, '    arr = {10, 20, 30};', None)],
     diagnosis="{n}번째 줄처럼 중괄호 목록으로 배열 전체에 값을 넣는 것은 배열을 선언할 때(초기화)만 할 수 있다."),

dict(id="S17", kind="compile_error", category="타입: 문자열 대입", concept=["문자열", "배열은 대입 불가", "strcpy"],
     task="문자 배열에 이름 Kim을 저장한 뒤 Hello, Kim!을 출력하는 프로그램을 작성하시오.",
     stdin="", expected="Hello, Kim!\n",
     code=r'''#include <stdio.h>
#include <string.h>

int main(void) {
    char name[10];
    name = "Kim";
    printf("Hello, %s!\n", name);
    return 0;
}''',
     line_no=6, fixes=[(6, '    name = "Kim";', '    strcpy(name, "Kim");')],
     diagnosis="{n}번째 줄에서 문자 배열 name에 대입 연산자로 문자열을 넣으려 했다. 배열은 대입 연산자로 통째로 바꿀 수 없다."),

dict(id="S18", kind="compile_error", category="문법: 따옴표", concept=["문자열 상수", "큰따옴표 짝"],
     task="Good morning을 출력하는 프로그램을 작성하시오.",
     stdin="", expected="Good morning\n",
     code=H + r'''int main(void) {
    printf("Good morning\n);
    return 0;
}''',
     line_no=4, fixes=[(4, '    printf("Good morning\\n);', '    printf("Good morning\\n");')],
     diagnosis="{n}번째 줄 문자열을 닫는 큰따옴표가 빠져 있다."),

dict(id="S19", kind="compile_error", category="선언: 재선언", concept=["변수 재선언", "선언과 대입"],
     task="정수 두 개를 입력받아 합을 출력하는 프로그램을 작성하시오.",
     stdin="6 7\n", expected="13\n",
     code=H + r'''int main(void) {
    int sum = 0;
    int a, b;
    scanf("%d %d", &a, &b);
    int sum = a + b;
    printf("%d\n", sum);
    return 0;
}''',
     line_no=7, fixes=[(7, '    int sum = a + b;', '    sum = a + b;')],
     diagnosis="{n}번째 줄에서 이미 위에서 선언한 sum 앞에 자료형을 다시 붙여 같은 이름을 또 선언했다."),

dict(id="S20", kind="compile_error", category="문법: 키워드", concept=["else if", "키워드 띄어쓰기"],
     task="점수를 입력받아 90 이상이면 A, 80 이상이면 B, 그 외에는 C를 출력하는 프로그램을 작성하시오.",
     stdin="85\n", expected="B\n",
     code=H + r'''int main(void) {
    int score;
    scanf("%d", &score);
    if (score >= 90) {
        printf("A\n");
    } elseif (score >= 80) {
        printf("B\n");
    } else {
        printf("C\n");
    }
    return 0;
}''',
     line_no=8, fixes=[(8, '    } elseif (score >= 80) {', '    } else if (score >= 80) {')],
     diagnosis="{n}번째 줄에서 else와 if를 띄우지 않고 붙여 써서 하나의 이름처럼 되었다."),

dict(id="S21", kind="compile_error", category="문법: 중괄호", concept=["중괄호 짝", "main 함수의 끝"],
     task="정수를 입력받아 절댓값을 출력하는 프로그램을 작성하시오.",
     stdin="-9\n", expected="9\n",
     code=H + r'''int main(void) {
    int n;
    scanf("%d", &n);
    if (n < 0) {
        n = -n;
    }
    }
    printf("%d\n", n);
    return 0;
}''',
     line_no=9, fixes=[(9, '    }', None)],
     diagnosis="{n}번째 줄에 닫는 중괄호가 하나 더 있어 main 함수가 그 줄에서 끝나 버린다."),

dict(id="S22", kind="compile_error", category="타입: 연산자와 자료형", concept=["나머지 연산자", "정수와 실수"],
     task="총 시간(분, 정수)을 입력받아 몇 시간 몇 분인지 공백으로 구분해 출력하는 프로그램을 작성하시오.",
     stdin="135\n", expected="2 15\n",
     code=H + r'''int main(void) {
    double minutes;
    scanf("%lf", &minutes);
    printf("%d %d\n", minutes / 60, minutes % 60);
    return 0;
}''',
     line_no=6, fixes=[(4, '    double minutes;', '    int minutes;'), (5, '    scanf("%lf", &minutes);', '    scanf("%d", &minutes);')],
     diagnosis="{n}번째 줄의 나머지 연산자는 정수에만 쓸 수 있는데, minutes가 실수(double)로 선언되어 있다."),

dict(id="S23", kind="compile_error", category="문법: 인자 구분자", concept=["printf 인자", "쉼표"],
     task="정수를 입력받아 3을 곱한 값을 출력하는 프로그램을 작성하시오.",
     stdin="7\n", expected="21\n",
     code=H + r'''int main(void) {
    int n;
    scanf("%d", &n);
    printf("%d\n" n * 3);
    return 0;
}''',
     line_no=6, fixes=[(6, '    printf("%d\\n" n * 3);', '    printf("%d\\n", n * 3);')],
     diagnosis="{n}번째 줄 printf에서 서식 문자열과 다음 인자 사이에 쉼표가 빠져 있다."),

dict(id="S24", kind="compile_error", category="문법: switch 문", concept=["case 라벨", "콜론"],
     task="1~3을 입력받아 one, two, three를, 그 외의 수는 other를 출력하는 프로그램을 switch 문으로 작성하시오.",
     stdin="2\n", expected="two\n",
     code=H + r'''int main(void) {
    int n;
    scanf("%d", &n);
    switch (n) {
    case 1:
        printf("one\n");
        break;
    case 2;
        printf("two\n");
        break;
    case 3:
        printf("three\n");
        break;
    default:
        printf("other\n");
    }
    return 0;
}''',
     line_no=10, fixes=[(10, '    case 2;', '    case 2:')],
     diagnosis="{n}번째 줄 case 라벨 뒤에 콜론이 아니라 세미콜론을 썼다."),

dict(id="S25", kind="compile_error", category="타입: 배열 크기", concept=["배열 크기", "배열 초기화"],
     task="정수 n(100 이하)을 입력받고, 이어서 n개의 정수를 배열에 입력받아 합을 출력하는 프로그램을 작성하시오.",
     stdin="3\n4 5 6\n", expected="15\n",
     code=H + r'''int main(void) {
    int n;
    scanf("%d", &n);
    int arr[n] = {0};
    int sum = 0;
    for (int i = 0; i < n; i++) {
        scanf("%d", &arr[i]);
        sum += arr[i];
    }
    printf("%d\n", sum);
    return 0;
}''',
     line_no=6, fixes=[(6, '    int arr[n] = {0};', '    int arr[100];')],
     diagnosis="{n}번째 줄에서 크기를 변수 n으로 정한 배열을 선언하면서 동시에 초기화하려 했다. 크기가 변수인 배열은 이렇게 초기화할 수 없다."),

dict(id="S26", kind="compile_error", category="타입: void 함수", concept=["void 함수", "반환값"],
     task="정수 n을 입력받아 별(*) n개를 한 줄에 출력하는 함수 print_stars를 만들어 사용하시오.",
     stdin="4\n", expected="****\n",
     code=H + r'''void print_stars(int n) {
    for (int i = 0; i < n; i++) {
        printf("*");
    }
    printf("\n");
}

int main(void) {
    int n;
    scanf("%d", &n);
    int result = print_stars(n);
    return 0;
}''',
     line_no=13, fixes=[(13, '    int result = print_stars(n);', '    print_stars(n);')],
     diagnosis="{n}번째 줄에서 돌려주는 값이 없는(void) 함수의 결과를 변수에 저장하려 했다."),

# ───────────────────────── 경고만 나고 실행되는 오류 (S27~S34, S33은 경고 없음) ─────────────────────────
dict(id="S27", kind="warning", category="입출력: scanf 주소", concept=["주소 연산자", "scanf"], ub=True,
     task="정수 두 개를 입력받아 합을 출력하는 프로그램을 작성하시오.",
     stdin="3 8\n", expected="11\n",
     code=H + r'''int main(void) {
    int a, b;
    scanf("%d %d", &a, b);
    printf("%d\n", a + b);
    return 0;
}''',
     line_no=5, fixes=[(5, '    scanf("%d %d", &a, b);', '    scanf("%d %d", &a, &b);')],
     diagnosis="{n}번째 줄 scanf에서 두 번째 변수 b에는 주소가 아니라 값을 넘겼다."),

dict(id="S28", kind="warning", category="입출력: printf 인자 수", concept=["서식 지정자 개수", "printf"], ub=True,
     task="정수 두 개를 입력받아 'a + b = 합' 형식으로 출력하는 프로그램을 작성하시오. 예: 2 + 3 = 5",
     stdin="2 3\n", expected="2 + 3 = 5\n",
     code=H + r'''int main(void) {
    int a, b;
    scanf("%d %d", &a, &b);
    printf("%d + %d = %d\n", a, b);
    return 0;
}''',
     line_no=6, fixes=[(6, '    printf("%d + %d = %d\\n", a, b);', '    printf("%d + %d = %d\\n", a, b, a + b);')],
     diagnosis="{n}번째 줄 printf의 서식 지정자는 세 개인데 넘긴 값은 두 개뿐이다."),

dict(id="S29", kind="warning", category="입출력: scanf 서식", concept=["서식 지정자와 자료형", "scanf"], ub=True,
     task="키(m, 실수)를 입력받아 cm 단위로 바꿔 소수점 첫째 자리까지 출력하는 프로그램을 작성하시오.",
     stdin="1.75\n", expected="175.0\n",
     code=H + r'''int main(void) {
    double h;
    scanf("%d", &h);
    printf("%.1f\n", h * 100);
    return 0;
}''',
     line_no=5, fixes=[(5, '    scanf("%d", &h);', '    scanf("%lf", &h);')],
     diagnosis="{n}번째 줄 scanf에서 실수(double) 변수에 정수용 서식 지정자를 썼다."),

dict(id="S30", kind="warning", category="논리: 대입과 비교", concept=["대입 연산자와 비교 연산자", "if 조건"],
     task="정수를 입력받아 0이면 zero, 아니면 nonzero를 출력하는 프로그램을 작성하시오.",
     stdin="0\n", expected="zero\n",
     code=H + r'''int main(void) {
    int n;
    scanf("%d", &n);
    if (n = 0) {
        printf("zero\n");
    } else {
        printf("nonzero\n");
    }
    return 0;
}''',
     line_no=6, fixes=[(6, '    if (n = 0) {', '    if (n == 0) {')],
     diagnosis="{n}번째 줄 if 조건에서 비교 대신 대입을 써서, n에 0이 들어가고 조건은 항상 거짓이 된다."),

dict(id="S31", kind="warning", category="논리: 반환 누락", concept=["return", "함수의 모든 경로"], ub=True,
     task="정수 세 개를 입력받아 가장 큰 값을 돌려주는 함수 max3를 만들어 결과를 출력하시오.",
     stdin="1 2 9\n", expected="9\n",
     code=H + r'''int max3(int a, int b, int c) {
    if (a >= b && a >= c) {
        return a;
    } else if (b >= a && b >= c) {
        return b;
    }
}

int main(void) {
    int x, y, z;
    scanf("%d %d %d", &x, &y, &z);
    printf("%d\n", max3(x, y, z));
    return 0;
}''',
     line_no=8, fixes=[(8, '    }', '    }\n    return c;')],
     diagnosis="{n}번째 줄에서 if 문이 끝난 뒤, c가 가장 큰 경우에 값을 돌려주는 return이 없다."),

dict(id="S32", kind="warning", category="논리: 문자열 비교", concept=["문자열 비교", "strcmp"],
     task="영어 단어 하나를 입력받아 yes이면 OK, 아니면 NO를 출력하는 프로그램을 작성하시오.",
     stdin="yes\n", expected="OK\n",
     code=r'''#include <stdio.h>
#include <string.h>

int main(void) {
    char answer[20];
    scanf("%s", answer);
    if (answer == "yes") {
        printf("OK\n");
    } else {
        printf("NO\n");
    }
    return 0;
}''',
     line_no=7, fixes=[(7, '    if (answer == "yes") {', '    if (strcmp(answer, "yes") == 0) {')],
     diagnosis="{n}번째 줄에서 문자열의 내용을 비교 연산자로 비교했다. 이렇게 하면 내용이 아니라 문자열이 놓인 메모리 위치를 비교한다."),

dict(id="S33", kind="logic", category="논리: 초기화하지 않은 변수", concept=["변수 초기화", "최솟값 찾기"], ub=True,
     task="정수 5개를 배열에 입력받아 가장 작은 값을 출력하는 프로그램을 작성하시오.",
     stdin="3 9 2 7 5\n", expected="2\n",
     code=H + r'''int main(void) {
    int arr[5];
    int min;
    for (int i = 0; i < 5; i++) {
        scanf("%d", &arr[i]);
    }
    for (int i = 0; i < 5; i++) {
        if (arr[i] < min) {
            min = arr[i];
        }
    }
    printf("%d\n", min);
    return 0;
}''',
     line_no=5, fixes=[(9, '    for (int i = 0; i < 5; i++) {', '    min = arr[0];\n    for (int i = 0; i < 5; i++) {')],
     diagnosis="{n}번째 줄에서 min을 선언만 하고 처음 값을 정하지 않은 채 비교에 사용한다. -Wall에서도 경고가 나지 않는다(최적화 없이 컴파일할 때)."),

dict(id="S34", kind="warning", category="입출력: printf 서식", concept=["정수 나눗셈", "서식 지정자와 자료형"], ub=True,
     task="정수 두 개 a, b를 입력받아 a를 b로 나눈 값을 소수점 둘째 자리까지 출력하는 프로그램을 작성하시오.",
     stdin="7 2\n", expected="3.50\n",
     code=H + r'''int main(void) {
    int a, b;
    scanf("%d %d", &a, &b);
    printf("%.2f\n", a / b);
    return 0;
}''',
     line_no=6, fixes=[(6, '    printf("%.2f\\n", a / b);', '    printf("%.2f\\n", (double)a / b);')],
     diagnosis="{n}번째 줄에서 정수끼리 나눈 결과(정수)를 실수용 서식 지정자로 출력한다."),

# ───────────────────────── 논리 오류: 결과가 틀림 (S35~S50) ─────────────────────────
# S37~S39는 -Wall -Wextra에서 경고가 나므로 kind=warning, 나머지는 경고 없음(kind=logic)
dict(id="S35", kind="logic", category="논리: 반복 범위", concept=["반복 조건", "경계값"],
     task="정수 n을 입력받아 1부터 n까지 한 줄에 하나씩 출력하는 프로그램을 작성하시오.",
     stdin="4\n", expected="1\n2\n3\n4\n",
     code=H + r'''int main(void) {
    int n;
    scanf("%d", &n);
    for (int i = 1; i < n; i++) {
        printf("%d\n", i);
    }
    return 0;
}''',
     line_no=6, fixes=[(6, '    for (int i = 1; i < n; i++) {', '    for (int i = 1; i <= n; i++) {')],
     diagnosis="{n}번째 줄 for 문의 조건 때문에 n-1까지만 반복하고 n은 출력되지 않는다."),

dict(id="S36", kind="logic", category="논리: 정수 나눗셈", concept=["정수 나눗셈", "계산 순서"],
     task="전체 문제 수와 맞힌 문제 수를 입력받아 정답률(%)을 정수로 출력하는 프로그램을 작성하시오.",
     stdin="20 15\n", expected="75\n",
     code=H + r'''int main(void) {
    int total, correct;
    scanf("%d %d", &total, &correct);
    printf("%d\n", correct / total * 100);
    return 0;
}''',
     line_no=6, fixes=[(6, '    printf("%d\\n", correct / total * 100);', '    printf("%d\\n", correct * 100 / total);')],
     diagnosis="{n}번째 줄에서 correct / total을 먼저 계산하는데, 정수끼리 나누면 소수 부분이 버려져 0이 된다."),

dict(id="S37", kind="warning", category="논리: 빈 반복문", concept=["for 문 뒤 세미콜론", "반복문의 본문"],
     task="정수 n을 입력받아 Hi를 n번, 한 줄에 하나씩 출력하는 프로그램을 작성하시오.",
     stdin="3\n", expected="Hi\nHi\nHi\n",
     code=H + r'''int main(void) {
    int n;
    scanf("%d", &n);
    for (int i = 0; i < n; i++); {
        printf("Hi\n");
    }
    return 0;
}''',
     line_no=6, fixes=[(6, '    for (int i = 0; i < n; i++); {', '    for (int i = 0; i < n; i++) {')],
     diagnosis="{n}번째 줄 for 문의 괄호 바로 뒤에 세미콜론이 있어, 반복되는 것은 빈 문장뿐이고 중괄호 안은 한 번만 실행된다."),

dict(id="S38", kind="warning", category="논리: 빈 조건문", concept=["if 문 뒤 세미콜론", "조건문의 본문"],
     task="정수를 입력받아 음수이면 negative를 출력하고, 마지막에는 항상 done을 출력하는 프로그램을 작성하시오.",
     stdin="5\n", expected="done\n",
     code=H + r'''int main(void) {
    int n;
    scanf("%d", &n);
    if (n < 0); {
        printf("negative\n");
    }
    printf("done\n");
    return 0;
}''',
     line_no=6, fixes=[(6, '    if (n < 0); {', '    if (n < 0) {')],
     diagnosis="{n}번째 줄 if 조건 바로 뒤에 세미콜론이 있어, 중괄호 안의 문장이 조건과 상관없이 실행된다."),

dict(id="S39", kind="warning", category="논리: switch break 누락", concept=["break", "switch 문 흐름"],
     task="1~3을 입력받아 small, medium, large를, 그 외의 수는 unknown을 출력하는 프로그램을 switch 문으로 작성하시오.",
     stdin="1\n", expected="small\n",
     code=H + r'''int main(void) {
    int n;
    scanf("%d", &n);
    switch (n) {
    case 1:
        printf("small\n");
    case 2:
        printf("medium\n");
        break;
    case 3:
        printf("large\n");
        break;
    default:
        printf("unknown\n");
    }
    return 0;
}''',
     line_no=8, fixes=[(8, '        printf("small\\n");', '        printf("small\\n");\n        break;')],
     diagnosis="{n}번째 줄 뒤에 break가 없어, case 1을 실행한 뒤 case 2의 문장까지 이어서 실행된다."),

dict(id="S40", kind="logic", category="논리: 끝나지 않는 반복", concept=["반복 종료 조건", "나머지와 몫"],
     task="양의 정수를 입력받아 몇 자리 수인지 출력하는 프로그램을 작성하시오.",
     stdin="4071\n", expected="4\n",
     code=H + r'''int main(void) {
    int n, count = 0;
    scanf("%d", &n);
    while (n > 0) {
        count++;
        n = n % 10;
    }
    printf("%d\n", count);
    return 0;
}''',
     line_no=8, fixes=[(8, '        n = n % 10;', '        n = n / 10;')],
     diagnosis="{n}번째 줄에서 n을 10으로 나눈 나머지로 바꾸고 있어, n이 0이 되지 않아 반복이 끝나지 않는다."),

dict(id="S41", kind="logic", category="논리: 논리 연산자", concept=["&&와 ||", "범위 조건"],
     task="점수를 입력받아 0 이상 100 이하이면 valid, 아니면 invalid를 출력하는 프로그램을 작성하시오.",
     stdin="150\n", expected="invalid\n",
     code=H + r'''int main(void) {
    int score;
    scanf("%d", &score);
    if (score >= 0 || score <= 100) {
        printf("valid\n");
    } else {
        printf("invalid\n");
    }
    return 0;
}''',
     line_no=6, fixes=[(6, '    if (score >= 0 || score <= 100) {', '    if (score >= 0 && score <= 100) {')],
     diagnosis="{n}번째 줄 조건에서 두 조건을 '또는'으로 연결해, 어떤 점수를 넣어도 참이 된다."),

dict(id="S42", kind="logic", category="논리: 연산자 우선순위", concept=["연산자 우선순위", "괄호"],
     task="정수 세 개를 입력받아 평균을 정수로 출력하는 프로그램을 작성하시오.",
     stdin="3 6 9\n", expected="6\n",
     code=H + r'''int main(void) {
    int a, b, c;
    scanf("%d %d %d", &a, &b, &c);
    printf("%d\n", a + b + c / 3);
    return 0;
}''',
     line_no=6, fixes=[(6, '    printf("%d\\n", a + b + c / 3);', '    printf("%d\\n", (a + b + c) / 3);')],
     diagnosis="{n}번째 줄 수식에서 나눗셈이 덧셈보다 먼저 계산되어 c만 3으로 나뉜다."),

dict(id="S43", kind="logic", category="논리: 값 교환", concept=["값 교환", "임시 변수"],
     task="정수 두 개 a, b를 입력받아 두 변수의 값을 서로 바꾼 뒤 a, b 순서로 출력하는 프로그램을 작성하시오.",
     stdin="1 2\n", expected="2 1\n",
     code=H + r'''int main(void) {
    int a, b;
    scanf("%d %d", &a, &b);
    a = b;
    b = a;
    printf("%d %d\n", a, b);
    return 0;
}''',
     line_no=6, fixes=[(6, '    a = b;', '    int temp = a;\n    a = b;'), (7, '    b = a;', '    b = temp;')],
     diagnosis="{n}번째 줄에서 a에 b를 넣는 순간 원래 a의 값이 사라져, 다음 줄에서 b에 넣을 값이 남아 있지 않다."),

dict(id="S44", kind="logic", category="입출력: 입력 버퍼", concept=["입력 버퍼", "줄바꿈 문자", "%c"],
     task="나이(정수)와 성별 문자(M 또는 F)를 각각 다른 줄에 입력받아 '나이 성별' 형식으로 출력하는 프로그램을 작성하시오.",
     stdin="21\nM\n", expected="21 M\n",
     code=H + r'''int main(void) {
    int age;
    char gender;
    scanf("%d", &age);
    scanf("%c", &gender);
    printf("%d %c\n", age, gender);
    return 0;
}''',
     line_no=7, fixes=[(7, '    scanf("%c", &gender);', '    scanf(" %c", &gender);')],
     diagnosis="{n}번째 줄 scanf가 앞에서 입력한 숫자 뒤에 남아 있던 줄바꿈 문자를 성별 문자로 읽어 버린다."),

dict(id="S45", kind="logic", category="논리: 시작값", concept=["최댓값의 시작값", "음수 입력"],
     task="정수 4개(음수일 수도 있음)를 입력받아 가장 큰 값을 출력하는 프로그램을 작성하시오.",
     stdin="-7 -3 -9 -5\n", expected="-3\n",
     code=H + r'''int main(void) {
    int x, max = 0;
    for (int i = 0; i < 4; i++) {
        scanf("%d", &x);
        if (x > max) {
            max = x;
        }
    }
    printf("%d\n", max);
    return 0;
}''',
     line_no=4, fixes=[(7, '        if (x > max) {', '        if (i == 0 || x > max) {')],
     diagnosis="{n}번째 줄에서 최댓값을 0으로 시작해, 입력이 모두 음수이면 0이 답으로 남는다."),

dict(id="S46", kind="logic", category="논리: 시작값", concept=["곱셈의 시작값", "누적 변수"],
     task="정수 3개를 입력받아 세 수의 곱을 출력하는 프로그램을 작성하시오.",
     stdin="2 3 4\n", expected="24\n",
     code=H + r'''int main(void) {
    int x, product = 0;
    for (int i = 0; i < 3; i++) {
        scanf("%d", &x);
        product *= x;
    }
    printf("%d\n", product);
    return 0;
}''',
     line_no=4, fixes=[(4, '    int x, product = 0;', '    int x, product = 1;')],
     diagnosis="{n}번째 줄에서 곱을 저장할 변수를 0으로 시작해, 무엇을 곱해도 0이 된다."),

dict(id="S47", kind="logic", category="논리: 중첩 반복 범위", concept=["중첩 반복문", "안쪽 반복 조건"],
     task="정수 n을 입력받아 i번째 줄에 별(*) i개가 찍히는 직각삼각형을 n줄 출력하는 프로그램을 작성하시오.",
     stdin="3\n", expected="*\n**\n***\n",
     code=H + r'''int main(void) {
    int n;
    scanf("%d", &n);
    for (int i = 1; i <= n; i++) {
        for (int j = 1; j <= n; j++) {
            printf("*");
        }
        printf("\n");
    }
    return 0;
}''',
     line_no=7, fixes=[(7, '        for (int j = 1; j <= n; j++) {', '        for (int j = 1; j <= i; j++) {')],
     diagnosis="{n}번째 줄 안쪽 for 문이 줄 번호 i가 아니라 n까지 반복해, 모든 줄에 별이 n개씩 찍힌다."),

dict(id="S48", kind="logic", category="논리: 값에 의한 전달", concept=["함수 인자 복사", "포인터 기초"],
     task="두 정수의 값을 서로 바꾸는 함수 swap을 만들고, 입력받은 두 수를 바꾼 뒤 출력하시오.",
     stdin="1 2\n", expected="2 1\n",
     code=H + r'''void swap(int x, int y) {
    int temp = x;
    x = y;
    y = temp;
}

int main(void) {
    int a, b;
    scanf("%d %d", &a, &b);
    swap(a, b);
    printf("%d %d\n", a, b);
    return 0;
}''',
     line_no=3,
     fixes=[(3, 'void swap(int x, int y) {', 'void swap(int *x, int *y) {'), (4, '    int temp = x;', '    int temp = *x;'),
            (5, '    x = y;', '    *x = *y;'), (6, '    y = temp;', '    *y = temp;'), (12, '    swap(a, b);', '    swap(&a, &b);')],
     diagnosis="{n}번째 줄의 swap 함수는 값의 복사본을 받으므로, 함수 안에서 바꿔도 main의 a와 b는 그대로다."),

dict(id="S49", kind="logic", category="논리: 음수 나머지", concept=["나머지 연산", "음수"],
     task="정수(음수 포함)를 입력받아 홀수이면 odd, 짝수이면 even을 출력하는 프로그램을 작성하시오.",
     stdin="-3\n", expected="odd\n",
     code=H + r'''int main(void) {
    int n;
    scanf("%d", &n);
    if (n % 2 == 1) {
        printf("odd\n");
    } else {
        printf("even\n");
    }
    return 0;
}''',
     line_no=6, fixes=[(6, '    if (n % 2 == 1) {', '    if (n % 2 != 0) {')],
     diagnosis="{n}번째 줄 조건은 나머지가 1일 때만 홀수로 보는데, 음수 홀수를 2로 나눈 나머지는 -1이다."),

dict(id="S50", kind="logic", category="논리: 배열 인덱스 시작", concept=["배열 인덱스는 0부터", "반복 시작값"],
     task="배열 {4, 8, 15, 16, 23}의 모든 원소의 합을 출력하는 프로그램을 작성하시오.",
     stdin="", expected="66\n",
     code=H + r'''int main(void) {
    int arr[5] = {4, 8, 15, 16, 23};
    int sum = 0;
    for (int i = 1; i < 5; i++) {
        sum += arr[i];
    }
    printf("%d\n", sum);
    return 0;
}''',
     line_no=6, fixes=[(6, '    for (int i = 1; i < 5; i++) {', '    for (int i = 0; i < 5; i++) {')],
     diagnosis="{n}번째 줄 for 문이 인덱스 1부터 시작해 첫 번째 원소 arr[0]이 합에서 빠진다."),
]
