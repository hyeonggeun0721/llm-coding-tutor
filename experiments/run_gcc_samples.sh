#!/bin/bash
# 초보자 C 실수 샘플을 gcc로 컴파일해 오류/경고 메시지를 수집한다.
# 사용: bash experiments/run_gcc_samples.sh > experiments/gcc_results.txt
cd "$(dirname "$0")/samples" || exit 1
for f in e*.c; do
  echo "=== $f"
  gcc -Wall -Wextra -c "$f" -o /dev/null 2>&1 | grep -E "error|warning" | sed 's/^[^ ]* //'
done
