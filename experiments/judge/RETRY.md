# 판정기 남은 판정 이어서 돌리기

1차 실행(`judge_hints_run1.ipynb`, 2026-11-14)은 Groq 하루 한도로 152번째에서 멈췄고, 출력이 판정 길이 제한(800토큰)에 잘린 것도 있어 200개 중 113개만 점수를 얻었다.
남은 87개 id는 `judge_retry_ids.json`. 다음 날 같은 노트북(드라이브 `judge_hints_v2.ipynb`, 키 접근 허용됨)의 마지막 셀 맨 위에 아래 두 줄을 넣고 그 셀만 다시 실행한다. 출력 길이 제한은 1500으로 올린다.

```python
RETRY = set(<judge_retry_ids.json 내용>)
ITEMS = [it for it in ITEMS if it['id'] in RETRY]
```
그리고 셀 안의 `max_completion_tokens=800`을 `1500`으로 바꾼다. 결과 노트북은 `judge_hints_run2.ipynb`로 저장하고
`python3 experiments/judge/analyze_judge.py experiments/judge/judge_hints_run1.ipynb experiments/judge/judge_hints_run2.ipynb results/judge`로 합쳐 분석한다(같은 id는 나중 실행이 덮어씀).
