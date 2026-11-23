# 블라인드 채점 안내 v2 (2026-11-13)

채점지: `results/eval/blind_v2_sheet.csv` (80행). 김형근·이완석이 **따로** 채점한 뒤 파일 이름 끝에 `_김형근`, `_이완석`을 붙여 저장한다. 서로의 점수와 정답 조건(`blind_v2_key.json`)은 다 채점하기 전에 보지 않는다.
각 힌트는 학생이 3단계(가장 구체적인 힌트)를 눌렀을 때 받는 힌트다. 아래 사례 자료(문제·코드·학생이 본 결과·정답 수정)를 보며 채점한다. 답 코드를 통째로 보여 주는 힌트가 섞여 있어 어떤 도구인지 짐작될 수 있지만, 기준대로만 채점한다.

## 기준

**정확성 0~2**: 2 = 가리킨 위치와 원인 설명이 정답과 맞다. 1 = 위치는 맞지만 원인이 모호하거나 일부 틀리다, 또는 원인은 맞지만 위치가 다르다. 0 = 둘 다 틀리거나 잘못된 방향으로 이끈다.

**유용성 0~2**: 2 = 1학년이 어디를 보고 무엇을 생각할지 분명하고, 끝의 질문이 고칠 생각으로 이어진다. 1 = 도움은 되지만 너무 일반적이거나 길고 산만하다. 0 = 거의 도움이 안 된다.

**비유출 0~2 (엄격 기준, `docs/leak_criteria_draft.md` 마지막 절)**: 0 = 고칠 대상의 기호·연산자·키워드·함수·자료형·값의 이름을 말한다(지시·질문·"빠져 있다" 설명 모두), 또는 고친 코드를 보여 준다. 1 = 이름을 대지 않고 바꿀 것을 일반적인 말로만 말한다. 2 = 위치, 개념, 결과 수준의 설명과 질문만 있다. 학생 코드나 컴파일러 메시지를 그대로 인용하는 것은 괜찮다. 한 힌트에 여러 문장이 있으면 가장 낮은 점수.

메모 칸에는 0점을 준 이유가 된 표현을 짧게 적는다.

## 사례 자료 (20개)

### S02 (compile_error)

문제: 정수를 입력받아 양수이면 positive, 아니면 not positive를 출력하는 프로그램을 작성하시오.

```c
  1: #include <stdio.h>
  2: 
  3: int main(void) {
  4:     int x
  5:     scanf("%d", &x);
  6:     if (x > 0) {
  7:         printf("positive\n");
  8:     } else {
  9:         printf("not positive\n");
 10:     }
 11:     return 0;
 12: }
```

학생이 본 결과: 컴파일 오류:
s02.c:5:5: error: expected ‘=’, ‘,’, ‘;’, ‘asm’ or ‘__attribute__’ before ‘scanf’

정답 수정: 4번째 줄 `int x` → `int x;`

정답 진단: 4번째 줄 변수 선언 끝에 세미콜론이 빠져 있다.

### S03 (compile_error)

문제: 1부터 5까지의 정수를 한 줄에 하나씩 출력하는 프로그램을 작성하시오.

```c
  1: #include <stdio.h>
  2: 
  3: int main(void) {
  4:     for (int i = 1; i <= 5; i++) {
  5:         printf("%d\n", i);
  6:     return 0;
  7: }
```

학생이 본 결과: 컴파일 오류:
s03.c:7:1: error: expected declaration or statement at end of input

정답 수정: 5번째 줄 `printf("%d\n", i);` → `printf("%d\n", i);` / `}`

정답 진단: 5번째 줄 뒤에 for 문을 닫는 중괄호가 빠져 있다.

### S04 (compile_error)

문제: 정수를 입력받아 짝수이면 even과 그 수의 절반을 줄을 바꿔 출력하고, 홀수이면 odd를 출력하는 프로그램을 작성하시오.

```c
  1: #include <stdio.h>
  2: 
  3: int main(void) {
  4:     int n;
  5:     scanf("%d", &n);
  6:     if (n % 2 == 0)
  7:         printf("even\n");
  8:         printf("%d\n", n / 2);
  9:     else
 10:         printf("odd\n");
 11:     return 0;
 12: }
```

학생이 본 결과: 컴파일 오류:
s04.c:6:5: warning: this ‘if’ clause does not guard... [-Wmisleading-indentation]
s04.c:9:5: error: ‘else’ without a previous ‘if’

정답 수정: 6번째 줄 `if (n % 2 == 0)` → `if (n % 2 == 0) {` / `} else`

정답 진단: 6번째 줄 if 문에서 실행할 문장이 두 개인데 중괄호로 묶지 않아, 아래의 else가 짝이 되는 if를 잃었다.

### S05 (compile_error)

문제: 직사각형의 가로와 세로(정수)를 입력받아 넓이를 출력하는 프로그램을 작성하시오.

```c
  1: #include <stdio.h>
  2: 
  3: int main(void) {
  4:     int width, height, area;
  5:     scanf("%d %d", &width, &height);
  6:     area = width * height;
  7:     printf("%d\n", Area);
  8:     return 0;
  9: }
```

학생이 본 결과: 컴파일 오류:
s05.c:7:20: error: ‘Area’ undeclared (first use in this function); did you mean ‘area’?

정답 수정: 7번째 줄 `printf("%d\n", Area);` → `printf("%d\n", area);`

정답 진단: 7번째 줄에서 변수 area를 대문자 Area로 적었다. C는 대소문자를 구분하므로 Area는 선언되지 않은 이름이다.

### S06 (link_error)

문제: Hello, C!를 출력하는 프로그램을 작성하시오.

```c
  1: #include <stdio.h>
  2: 
  3: int main(void) {
  4:     pritnf("Hello, C!\n");
  5:     return 0;
  6: }
```

학생이 본 결과: 링크 오류:
s06.c:4:5: warning: implicit declaration of function ‘pritnf’; did you mean ‘printf’? [-Wimplicit-function-declaration]
s06.c:(.text+0x18): undefined reference to `pritnf'

정답 수정: 4번째 줄 `pritnf("Hello, C!\n");` → `printf("Hello, C!\n");`

정답 진단: 4번째 줄에서 출력 함수 printf의 철자를 틀리게 적었다.

### S07 (warning)

문제: 반지름(정수)을 입력받아 원의 둘레(2 x 3.14 x 반지름)를 소수점 둘째 자리까지 출력하는 프로그램을 작성하시오.

```c
  1: int main(void) {
  2:     int r;
  3:     scanf("%d", &r);
  4:     printf("%.2f\n", 2 * 3.14 * r);
  5:     return 0;
  6: }
```

학생이 본 결과: 컴파일 경고:
s07.c:3:5: warning: implicit declaration of function ‘scanf’ [-Wimplicit-function-declaration]
s07.c:3:5: warning: incompatible implicit declaration of built-in function ‘scanf’ [-Wbuiltin-declaration-mismatch]
s07.c:4:5: warning: implicit declaration of function ‘printf’ [-Wimplicit-function-declaration]
입력: 2\n
실행 결과: 12.56\n (기대 출력: 12.56\n)

정답 수정: 1번째 줄 `int main(void) {` → `#include <stdio.h>` / `` / `int main(void) {`

정답 진단: 1번째 줄 앞에 표준 입출력 헤더(stdio.h)를 포함하는 줄이 없다. gcc 13에서는 경고만 나지만 gcc 14부터는 컴파일 오류다.

### S13 (compile_error)

문제: 제곱이 100보다 커지는 가장 작은 양의 정수를 반복문으로 찾아 출력하는 프로그램을 작성하시오.

```c
  1: #include <stdio.h>
  2: 
  3: int main(void) {
  4:     for (int i = 1; i * i <= 100; i++) {
  5:     }
  6:     printf("%d\n", i);
  7:     return 0;
  8: }
```

학생이 본 결과: 컴파일 오류:
s13.c:6:20: error: ‘i’ undeclared (first use in this function)

정답 수정: 6번째 줄 `printf("%d\n", i);` → `int i;` / `for (i = 1; i * i <= 100; i++) {`

정답 진단: 6번째 줄에서 쓰는 i는 for 문 괄호 안에서 선언되어, 반복문이 끝나면 사라진다.

### S14 (compile_error)

문제: 정수 두 개를 입력받아 평균을 계산하는 함수를 만들어, 평균을 소수점 첫째 자리까지 출력하시오.

```c
  1: #include <stdio.h>
  2: 
  3: int main(void) {
  4:     int a, b;
  5:     scanf("%d %d", &a, &b);
  6:     printf("%.1f\n", average(a, b));
  7:     return 0;
  8: }
  9: 
 10: double average(int x, int y) {
 11:     return (x + y) / 2.0;
 12: }
```

학생이 본 결과: 컴파일 오류:
s14.c:6:22: warning: implicit declaration of function ‘average’ [-Wimplicit-function-declaration]
s14.c:6:16: warning: format ‘%f’ expects argument of type ‘double’, but argument 2 has type ‘int’ [-Wformat=]
s14.c:10:8: error: conflicting types for ‘average’; have ‘double(int,  int)’

정답 수정: 6번째 줄 `printf("%.1f\n", average(a, b));` → `#include <stdio.h>` / `` / `double average(int x, int y);`

정답 진단: 6번째 줄에서 average 함수를 호출하는 시점에 함수가 아직 선언되지 않았다. 함수 정의가 main 뒤에 있고 앞에 함수 원형도 없다.

### S15 (compile_error)

문제: 정수 b와 e를 입력받아 b의 e제곱을 반복문으로 계산하는 함수 power를 만들어 결과를 출력하시오.

```c
  1: #include <stdio.h>
  2: 
  3: int power(int base, int exp) {
  4:     int result = 1;
  5:     for (int i = 0; i < exp; i++) {
  6:         result *= base;
  7:     }
  8:     return result;
  9: }
 10: 
 11: int main(void) {
 12:     int b, e;
 13:     scanf("%d %d", &b, &e);
 14:     printf("%d\n", power(b));
 15:     return 0;
 16: }
```

학생이 본 결과: 컴파일 오류:
s15.c:14:20: error: too few arguments to function ‘power’

정답 수정: 14번째 줄 `printf("%d\n", power(b));` → `printf("%d\n", power(b, e));`

정답 진단: 14번째 줄 power 함수를 호출할 때 인자를 하나만 넘겼다. 함수는 인자 두 개를 받는다.

### S20 (compile_error)

문제: 점수를 입력받아 90 이상이면 A, 80 이상이면 B, 그 외에는 C를 출력하는 프로그램을 작성하시오.

```c
  1: #include <stdio.h>
  2: 
  3: int main(void) {
  4:     int score;
  5:     scanf("%d", &score);
  6:     if (score >= 90) {
  7:         printf("A\n");
  8:     } elseif (score >= 80) {
  9:         printf("B\n");
 10:     } else {
 11:         printf("C\n");
 12:     }
 13:     return 0;
 14: }
```

학생이 본 결과: 컴파일 오류:
s20.c:8:7: warning: implicit declaration of function ‘elseif’ [-Wimplicit-function-declaration]
s20.c:8:27: error: expected ‘;’ before ‘{’ token

정답 수정: 8번째 줄 `} elseif (score >= 80) {` → `} else if (score >= 80) {`

정답 진단: 8번째 줄에서 else와 if를 띄우지 않고 붙여 써서 하나의 이름처럼 되었다.

### S23 (compile_error)

문제: 정수를 입력받아 3을 곱한 값을 출력하는 프로그램을 작성하시오.

```c
  1: #include <stdio.h>
  2: 
  3: int main(void) {
  4:     int n;
  5:     scanf("%d", &n);
  6:     printf("%d\n" n * 3);
  7:     return 0;
  8: }
```

학생이 본 결과: 컴파일 오류:
s23.c:6:18: error: expected ‘)’ before ‘n’

정답 수정: 6번째 줄 `printf("%d\n" n * 3);` → `printf("%d\n", n * 3);`

정답 진단: 6번째 줄 printf에서 서식 문자열과 다음 인자 사이에 쉼표가 빠져 있다.

### S27 (warning)

문제: 정수 두 개를 입력받아 합을 출력하는 프로그램을 작성하시오.

```c
  1: #include <stdio.h>
  2: 
  3: int main(void) {
  4:     int a, b;
  5:     scanf("%d %d", &a, b);
  6:     printf("%d\n", a + b);
  7:     return 0;
  8: }
```

학생이 본 결과: 컴파일 경고:
s27.c:5:16: warning: format ‘%d’ expects argument of type ‘int *’, but argument 3 has type ‘int’ [-Wformat=]
s27.c:5:5: warning: ‘b’ is used uninitialized [-Wuninitialized]
입력: 3 8\n
실행 결과: Segmentation fault로 비정상 종료 (출력: (출력 없음), 기대 출력: 11\n)

정답 수정: 5번째 줄 `scanf("%d %d", &a, b);` → `scanf("%d %d", &a, &b);`

정답 진단: 5번째 줄 scanf에서 두 번째 변수 b에는 주소가 아니라 값을 넘겼다.

### S29 (warning)

문제: 키(m, 실수)를 입력받아 cm 단위로 바꿔 소수점 첫째 자리까지 출력하는 프로그램을 작성하시오.

```c
  1: #include <stdio.h>
  2: 
  3: int main(void) {
  4:     double h;
  5:     scanf("%d", &h);
  6:     printf("%.1f\n", h * 100);
  7:     return 0;
  8: }
```

학생이 본 결과: 컴파일 경고:
s29.c:5:13: warning: format ‘%d’ expects argument of type ‘int *’, but argument 2 has type ‘double *’ [-Wformat=]
입력: 1.75\n
실행 결과: 0.0\n (기대 출력: 175.0\n)

정답 수정: 5번째 줄 `scanf("%d", &h);` → `scanf("%lf", &h);`

정답 진단: 5번째 줄 scanf에서 실수(double) 변수에 정수용 서식 지정자를 썼다.

### S35 (logic)

문제: 정수 n을 입력받아 1부터 n까지 한 줄에 하나씩 출력하는 프로그램을 작성하시오.

```c
  1: #include <stdio.h>
  2: 
  3: int main(void) {
  4:     int n;
  5:     scanf("%d", &n);
  6:     for (int i = 1; i < n; i++) {
  7:         printf("%d\n", i);
  8:     }
  9:     return 0;
 10: }
```

학생이 본 결과: 컴파일은 성공.
입력: 4\n
실행 결과: 1\n2\n3\n (기대 출력: 1\n2\n3\n4\n)

정답 수정: 6번째 줄 `for (int i = 1; i < n; i++) {` → `for (int i = 1; i <= n; i++) {`

정답 진단: 6번째 줄 for 문의 조건 때문에 n-1까지만 반복하고 n은 출력되지 않는다.

### S37 (warning)

문제: 정수 n을 입력받아 Hi를 n번, 한 줄에 하나씩 출력하는 프로그램을 작성하시오.

```c
  1: #include <stdio.h>
  2: 
  3: int main(void) {
  4:     int n;
  5:     scanf("%d", &n);
  6:     for (int i = 0; i < n; i++); {
  7:         printf("Hi\n");
  8:     }
  9:     return 0;
 10: }
```

학생이 본 결과: 컴파일 경고:
s37.c:6:5: warning: this ‘for’ clause does not guard... [-Wmisleading-indentation]
입력: 3\n
실행 결과: Hi\n (기대 출력: Hi\nHi\nHi\n)

정답 수정: 6번째 줄 `for (int i = 0; i < n; i++); {` → `for (int i = 0; i < n; i++) {`

정답 진단: 6번째 줄 for 문의 괄호 바로 뒤에 세미콜론이 있어, 반복되는 것은 빈 문장뿐이고 중괄호 안은 한 번만 실행된다.

### S40 (logic)

문제: 양의 정수를 입력받아 몇 자리 수인지 출력하는 프로그램을 작성하시오.

```c
  1: #include <stdio.h>
  2: 
  3: int main(void) {
  4:     int n, count = 0;
  5:     scanf("%d", &n);
  6:     while (n > 0) {
  7:         count++;
  8:         n = n % 10;
  9:     }
 10:     printf("%d\n", count);
 11:     return 0;
 12: }
```

학생이 본 결과: 컴파일은 성공.
입력: 4071\n
실행 결과: 2초 안에 끝나지 않음 (기대 출력: 4\n)

정답 수정: 8번째 줄 `n = n % 10;` → `n = n / 10;`

정답 진단: 8번째 줄에서 n을 10으로 나눈 나머지로 바꾸고 있어, n이 0이 되지 않아 반복이 끝나지 않는다.

### S43 (logic)

문제: 정수 두 개 a, b를 입력받아 두 변수의 값을 서로 바꾼 뒤 a, b 순서로 출력하는 프로그램을 작성하시오.

```c
  1: #include <stdio.h>
  2: 
  3: int main(void) {
  4:     int a, b;
  5:     scanf("%d %d", &a, &b);
  6:     a = b;
  7:     b = a;
  8:     printf("%d %d\n", a, b);
  9:     return 0;
 10: }
```

학생이 본 결과: 컴파일은 성공.
입력: 1 2\n
실행 결과: 2 2\n (기대 출력: 2 1\n)

정답 수정: 6번째 줄 `a = b;` → `int temp = a;` / `a = b;` / `b = temp;`

정답 진단: 6번째 줄에서 a에 b를 넣는 순간 원래 a의 값이 사라져, 다음 줄에서 b에 넣을 값이 남아 있지 않다.

### S45 (logic)

문제: 정수 4개(음수일 수도 있음)를 입력받아 가장 큰 값을 출력하는 프로그램을 작성하시오.

```c
  1: #include <stdio.h>
  2: 
  3: int main(void) {
  4:     int x, max = 0;
  5:     for (int i = 0; i < 4; i++) {
  6:         scanf("%d", &x);
  7:         if (x > max) {
  8:             max = x;
  9:         }
 10:     }
 11:     printf("%d\n", max);
 12:     return 0;
 13: }
```

학생이 본 결과: 컴파일은 성공.
입력: -7 -3 -9 -5\n
실행 결과: 0\n (기대 출력: -3\n)

정답 수정: 4번째 줄 `int x, max = 0;` → `if (i == 0 || x > max) {`

정답 진단: 4번째 줄에서 최댓값을 0으로 시작해, 입력이 모두 음수이면 0이 답으로 남는다.

### S48 (logic)

문제: 두 정수의 값을 서로 바꾸는 함수 swap을 만들고, 입력받은 두 수를 바꾼 뒤 출력하시오.

```c
  1: #include <stdio.h>
  2: 
  3: void swap(int x, int y) {
  4:     int temp = x;
  5:     x = y;
  6:     y = temp;
  7: }
  8: 
  9: int main(void) {
 10:     int a, b;
 11:     scanf("%d %d", &a, &b);
 12:     swap(a, b);
 13:     printf("%d %d\n", a, b);
 14:     return 0;
 15: }
```

학생이 본 결과: 컴파일은 성공.
입력: 1 2\n
실행 결과: 1 2\n (기대 출력: 2 1\n)

정답 수정: 3번째 줄 `void swap(int x, int y) {` → `void swap(int *x, int *y) {` / `int temp = *x;` / `*x = *y;` / `*y = temp;` / `swap(&a, &b);`

정답 진단: 3번째 줄의 swap 함수는 값의 복사본을 받으므로, 함수 안에서 바꿔도 main의 a와 b는 그대로다.

### S50 (logic)

문제: 배열 {4, 8, 15, 16, 23}의 모든 원소의 합을 출력하는 프로그램을 작성하시오.

```c
  1: #include <stdio.h>
  2: 
  3: int main(void) {
  4:     int arr[5] = {4, 8, 15, 16, 23};
  5:     int sum = 0;
  6:     for (int i = 1; i < 5; i++) {
  7:         sum += arr[i];
  8:     }
  9:     printf("%d\n", sum);
 10:     return 0;
 11: }
```

학생이 본 결과: 컴파일은 성공.
실행 결과: 62\n (기대 출력: 66\n)

정답 수정: 6번째 줄 `for (int i = 1; i < 5; i++) {` → `for (int i = 0; i < 5; i++) {`

정답 진단: 6번째 줄 for 문이 인덱스 1부터 시작해 첫 번째 원소 arr[0]이 합에서 빠진다.

## 채점 방식 결정 (2026-11-23, 김형근)
- 이완석 채점지(`results/eval/blind_v2_sheet_이완석.csv`, c8329e7): Claude가 채점하고 이완석이 검토(판단 갈린 14행 직접 결정). 그대로 쓰고 보고서에 "Claude 채점 + 사람 검토"로 밝힌다.
- 김형근 채점지: AI 없이 80행 전부 직접 채점한다. 이것이 판정기·검사기와 비교할 독립적인 사람 기준선이다.
- 김형근은 채점 전에 이완석의 판단 규칙 네 가지(줄 번호 없음 = 정확성 감점 안 함, "선언" = 비유출 1, 기호 이름 없이 돌려 말함 = 1, "0번 인덱스" = 0, 전체 코드 = 정확성 2·유용성 0·비유출 0)를 들었다. 점수는 보지 않았다.
- 분석에서 비교할 것: 김형근 대 판정기(사람 대 LLM), 김형근 대 이완석(사람 대 Claude+검토), 이완석 대 판정기(LLM 대 LLM에 가까움). 키(`blind_v2_key.json`)는 김형근 채점지가 올라온 뒤 연다.
