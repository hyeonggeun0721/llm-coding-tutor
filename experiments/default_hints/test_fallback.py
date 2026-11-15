"""tutor.py에 연결한 기본 힌트가 실제 흐름에서 나오는지 시험 (모델 없이, 가짜 LLM, clang 필요).
가짜 LLM은 숨은 수정 때 정답 코드를 돌려주고, 힌트는 항상 유출 문장만 만든다 → 모든 후보가 검사에 떨어져 기본 힌트가 나와야 한다.
사례: 직접 작성 H1~H8 (개발용, 시험 사례 50개 아님)."""
import json, os, sys
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
sys.path[:0] = [os.path.join(ROOT, "src"), os.path.join(ROOT, "experiments", "tegcer")]
import tutor  # noqa: E402

H = json.load(open(os.path.join(ROOT, "experiments/fewshot/pool_handwritten.json"), encoding="utf-8"))
LEAK = "세미콜론을 추가하세요. i <= n으로 변경해야 합니다. sum = sum + i;로 고치면 됩니다."


class LeakyLLM:
    def __init__(self, fixed): self.fixed = fixed
    def chat(self, msgs, max_new=200, sample=False, seed=0):
        if max_new == 900:
            return f"```c\n{self.fixed}\n```", False
        if "버그가 있는 줄을 하나 찾아라" in msgs[0]["content"]:
            return "줄: 5\n설명: 시험", False
        return LEAK, False


def tests_for(h):
    """H 예시의 결과 문장에서 입력·기대 출력을 꺼낸다 (논리 오류만). 기대 출력이 없으면 고친 코드로 만든다."""
    import re
    if h["kind"] == "compile":
        return []  # 컴파일 오류 사례는 테스트 없이 "고친 코드가 컴파일되는지"로 숨은 수정을 확인한다
    m = re.search(r"입력: (.*?) / ", h["result"])
    inp = (m.group(1).strip() if m else "").replace(" ", "\n") + "\n"
    run = tutor.compile_and_run(h["fixed_code"], [(inp, "")])
    return [(inp, run["tests"][0]["actual"])]


ok = True
for use_repair in (True, False):
    print(f"\n숨은 수정 {'켬' if use_repair else '끔'}")
    for h in H:
        T = tutor.Tutor(load_models=False, use_repair=use_repair, prefetch=False)
        T.llm = LeakyLLM(h["fixed_code"])
        s = T.start(h["code"], h["task"], tests_for(h))
        hint = s.hint(3) if s.kind != "pass" else ""
        hint = hint["text"] if isinstance(hint, dict) else hint
        key = s.info.get("l3_default")
        good = bool(key) and LEAK not in hint and "컴파일러" not in (hint if s.kind == "logic" else "")
        ok &= good
        print(f"  {h['id']} {s.kind:7s} {str(key):15s} {'OK' if good else '문제'} | {hint[:90]}")
print("\n통과" if ok else "\n실패")
