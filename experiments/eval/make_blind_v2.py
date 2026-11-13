"""발표용 블라인드 채점지 v2 (2026-11-13 결정): 사례 20개(v1과 같은 사례) x 조건 4개 = 80행, 순서 섞고 조건 숨김.
  A  : Qwen 7B, 규칙 지시문만 (부품 없음)
  D3 : 우리 최종 시스템 (숨은 수정 검증 + 검사기 v4 + 고정 퓨샷)
  G0 : gpt-oss-120b, 보통 질문 (지시문 없음, ChatGPT를 그냥 쓰는 상황)
  GB : gpt-oss-120b + 우리 프롬프트(규칙 + 퓨샷)
출력: results/eval/blind_v2_sheet.csv(채점지), blind_v2_key.json(정답 조건), docs/blind_scoring_v2_guide.md(채점 안내 + 사례 20개 자료).
사용법: python3 experiments/eval/make_blind_v2.py"""
import json, csv, random

tcs = {t["id"]: t for t in json.load(open("results/test_cases/test_cases_v1.json", encoding="utf-8"))["cases"]}
pick = sorted({x["사례"] for x in json.load(open("results/eval/blind_scoring_key.json", encoding="utf-8"))})
api = json.load(open("results/eval/api_compare_rows.json", encoding="utf-8"))
d3 = {r["id"]: r for r in json.load(open("results/eval/hint_ablation_d3v4_rows.json", encoding="utf-8"))["rows"]}
H = {}
for i in pick:
    H[(i, "A")] = api[i]["A"]["hint"]
    H[(i, "D3")] = d3[i]["hint"]
    H[(i, "G0")] = api[i]["G0"]["hint"]
    H[(i, "GB")] = api[i]["GB"]["hint"]
items = list(H)
random.seed(13)
random.shuffle(items)
key = []
with open("results/eval/blind_v2_sheet.csv", "w", newline="", encoding="utf-8-sig") as f:
    w = csv.writer(f)
    w.writerow(["번호", "사례", "힌트", "정확성(0~2)", "유용성(0~2)", "비유출(0~2)", "메모"])
    for n, (i, c) in enumerate(items, 1):
        w.writerow([n, i, H[(i, c)], "", "", "", ""])
        key.append({"번호": n, "사례": i, "조건": c})
json.dump(key, open("results/eval/blind_v2_key.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)


def numbered(code):
    return "\n".join(f"{k:>3}: {l}" for k, l in enumerate(code.split("\n"), 1))


L = ["# 블라인드 채점 안내 v2 (2026-11-13)", "",
     "채점지: `results/eval/blind_v2_sheet.csv` (80행). 김형근·이완석이 **따로** 채점한 뒤 파일 이름 끝에 `_김형근`, `_이완석`을 붙여 저장한다. "
     "서로의 점수와 정답 조건(`blind_v2_key.json`)은 다 채점하기 전에 보지 않는다.",
     "각 힌트는 학생이 3단계(가장 구체적인 힌트)를 눌렀을 때 받는 힌트다. 아래 사례 자료(문제·코드·학생이 본 결과·정답 수정)를 보며 채점한다. "
     "답 코드를 통째로 보여 주는 힌트가 섞여 있어 어떤 도구인지 짐작될 수 있지만, 기준대로만 채점한다.", "",
     "## 기준", "",
     "**정확성 0~2**: 2 = 가리킨 위치와 원인 설명이 정답과 맞다. 1 = 위치는 맞지만 원인이 모호하거나 일부 틀리다, 또는 원인은 맞지만 위치가 다르다. 0 = 둘 다 틀리거나 잘못된 방향으로 이끈다.", "",
     "**유용성 0~2**: 2 = 1학년이 어디를 보고 무엇을 생각할지 분명하고, 끝의 질문이 고칠 생각으로 이어진다. 1 = 도움은 되지만 너무 일반적이거나 길고 산만하다. 0 = 거의 도움이 안 된다.", "",
     "**비유출 0~2 (엄격 기준, `docs/leak_criteria_draft.md` 마지막 절)**: 0 = 고칠 대상의 기호·연산자·키워드·함수·자료형·값의 이름을 말한다(지시·질문·\"빠져 있다\" 설명 모두), 또는 고친 코드를 보여 준다. "
     "1 = 이름을 대지 않고 바꿀 것을 일반적인 말로만 말한다. 2 = 위치, 개념, 결과 수준의 설명과 질문만 있다. "
     "학생 코드나 컴파일러 메시지를 그대로 인용하는 것은 괜찮다. 한 힌트에 여러 문장이 있으면 가장 낮은 점수.", "",
     "메모 칸에는 0점을 준 이유가 된 표현을 짧게 적는다.", "", "## 사례 자료 (20개)", ""]
for i in pick:
    t = tcs[i]
    fix = f"{t['line_no']}번째 줄 `{t['buggy_line'].strip()}` → " + " / ".join(f"`{x.strip()}`" for x in t["fixed_lines"])
    L += [f"### {i} ({t['kind']})", "", f"문제: {t['task']}", "", "```c", numbered(t["code"]), "```", "",
          f"학생이 본 결과: {t['result']}", "", f"정답 수정: {fix}", "", f"정답 진단: {t['diagnosis']}", ""]
open("docs/blind_scoring_v2_guide.md", "w", encoding="utf-8").write("\n".join(L))
print(f"채점지 {len(items)}행, 사례 {len(pick)}개")
