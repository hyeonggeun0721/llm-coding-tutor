"""개선 4번: 증류 학습 + 평가 노트북(distill_train_eval.ipynb) 만들기.
한 런타임에서 (1) Qwen2.5-Coder 7B 4비트에 QLoRA로 선생 힌트를 학습하고 (2) 같은 어댑터를 넣은 튜터로 시험 사례 50개를 D5와 같은 방식으로 평가한다(D6).
어댑터는 3단계 힌트 생성에만 쓰고 숨은 수정 코드 생성에는 끈다(tutor.HintLLM).
사용법: python3 experiments/distill/build_train_set.py ... 다음에 python3 experiments/distill/build_train_notebook.py"""
import json, base64, copy

data = json.load(open("experiments/distill/train_set.json", encoding="utf-8"))
blob = base64.b64encode(json.dumps(data, ensure_ascii=False).encode()).decode()
src = lambda t: t.splitlines(keepends=True)
code = lambda t: {"cell_type": "code", "metadata": {}, "execution_count": None, "outputs": [], "source": src(t)}
md = lambda t: {"cell_type": "markdown", "metadata": {}, "source": src(t)}
train = '''# ===== QLoRA 학습 =====
import os
os.environ.setdefault("PYTORCH_CUDA_ALLOC_CONF", "expandable_segments:True")  # 메모리 조각 줄이기 (torch보다 먼저)
import json, base64, torch, random
import torch.nn.functional as F
from transformers import AutoModelForCausalLM, AutoTokenizer, BitsAndBytesConfig
from peft import LoraConfig, get_peft_model, prepare_model_for_kbit_training
from transformers import set_seed
# 2026-11-17 재현성(교수님 공지): LoRA 초기값·드롭아웃·학습 순서의 무작위를 고정한다(random·numpy·torch·CUDA 모두 0).
# GPU 역전파의 부동소수 더하기 순서까지는 고정되지 않아 손실이 소수 몇째 자리에서 다를 수 있다.
SEED = 0
set_seed(SEED)
torch.backends.cudnn.deterministic, torch.backends.cudnn.benchmark = True, False
NAME = "Qwen/Qwen2.5-Coder-7B-Instruct"
tok = AutoTokenizer.from_pretrained(NAME)
model = AutoModelForCausalLM.from_pretrained(NAME, device_map="auto", quantization_config=BitsAndBytesConfig(
    load_in_4bit=True, bnb_4bit_quant_type="nf4", bnb_4bit_compute_dtype=torch.float16))
model = prepare_model_for_kbit_training(model, use_gradient_checkpointing=True)
model = get_peft_model(model, LoraConfig(r=16, lora_alpha=32, lora_dropout=0.05, task_type="CAUSAL_LM",
                                         target_modules=["q_proj", "k_proj", "v_proj", "o_proj", "gate_proj", "up_proj", "down_proj"]))
model.print_trainable_parameters()


def encode(msgs):
    """프롬프트 부분은 손실에서 빼고(-100) 선생 힌트(assistant)만 배운다."""
    prompt = tok.apply_chat_template(msgs[:-1], tokenize=False, add_generation_prompt=True)
    full = prompt + msgs[-1]["content"] + tok.eos_token
    p_ids = tok(prompt, add_special_tokens=False).input_ids
    ids = tok(full, add_special_tokens=False).input_ids[:3072]
    return torch.tensor(ids), torch.tensor([-100] * len(p_ids) + ids[len(p_ids):])[:len(ids)]


random.seed(SEED)
TR = [encode(d["messages"]) for d in DATA]
EPOCHS, ACC, LR = 2, 8, 2e-4
opt = torch.optim.AdamW([p for p in model.parameters() if p.requires_grad], lr=LR)
steps = EPOCHS * len(TR) // ACC
sched = torch.optim.lr_scheduler.LambdaLR(opt, lambda s: min(1.0, (s + 1) / 5) * max(0.0, 1 - s / max(steps, 1)))
model.train(); step = 0; t0 = __import__("time").time()
for ep in range(EPOCHS):
    order = list(range(len(TR))); random.shuffle(order); tot = 0
    for k, i in enumerate(order):
        ids, lab = TR[i]
        # 2026-11-17: 프롬프트(퓨샷 포함 약 2,500토큰) 전체의 어휘 확률(15만 개)을 만들면 T4 메모리가 넘친다(OOM).
        # 답(선생 힌트) 부분의 마지막 K개 위치만 어휘 확률을 계산해 같은 손실을 낸다.
        K = int((lab != -100).sum()) + 1
        with torch.autocast("cuda", dtype=torch.float16):
            logits = model(input_ids=ids[None].cuda(), logits_to_keep=K).logits[0, :-1].float()
        loss = F.cross_entropy(logits, lab[-(K - 1):].cuda(), ignore_index=-100) / ACC
        del logits
        loss.backward(); tot += loss.item() * ACC
        if (k + 1) % ACC == 0 or k + 1 == len(order):
            torch.nn.utils.clip_grad_norm_(model.parameters(), 1.0); opt.step(); sched.step(); opt.zero_grad(); step += 1
    print(f"epoch {ep + 1} 평균 손실 {tot / len(order):.3f} ({__import__('time').time() - t0:.0f}초)")
model.save_pretrained("distill_lora")
# 2026-11-17 김형근 결정: 학습한 어댑터를 드라이브(분류기 모델과 같은 폴더)에 저장해, 제출 노트북은 다시 학습하지 않고 불러와 평가할 수 있게 한다.
import shutil
SAVE_DIR = f"/content/drive/MyDrive/llm-coding-tutor/models/distill_lora_seed{SEED}"
if os.path.isdir("/content/drive/MyDrive"):
    shutil.copytree("distill_lora", SAVE_DIR, dirs_exist_ok=True)
    print("어댑터 저장:", SAVE_DIR, sorted(os.listdir(SAVE_DIR)), f"{sum(os.path.getsize(os.path.join(SAVE_DIR, f)) for f in os.listdir(SAVE_DIR)) / 2**20:.0f}MB")
else:
    print("드라이브가 연결되지 않아 어댑터는 런타임에만 있다(distill_lora)")
print("TRAIN_DONE", len(TR))
del model, opt; torch.cuda.empty_cache()
'''
d5 = json.load(open("experiments/eval/hint_ablation_d5.ipynb", encoding="utf-8"))
cells = [md("# 개선 4번: 증류 학습(QLoRA) + 평가 D6 (데이터마이닝 텀프로젝트)\n\n"
            f"선생(gpt-oss-120b) 힌트 {len(data)}개(검사기 v4 + 엄격 규칙 + 정답 줄 통과)로 Qwen2.5-Coder 7B에 LoRA를 학습하고, "
            "같은 런타임에서 지금 튜터(D5)와 똑같이 시험 사례 50개를 평가한다(D6). 이어서 어댑터만 끈 같은 튜터(D5r)로 한 번 더 평가해 어댑터 효과만 비교한다. 런타임: T4 GPU, 모두 실행. 약 1시간 20분.\n"),
         code("!pip -q install -U peft bitsandbytes accelerate\n"
              "# 학습한 어댑터를 드라이브에 저장하려고 연결한다 (권한 창이 뜨면 허용)\n"
              "from google.colab import drive\ndrive.mount('/content/drive')\n"),
         code("# 학습 데이터 (내용은 저장소 experiments/distill/train_set.json과 같음)\nimport base64, json\n"
              f"DATA = json.loads(base64.b64decode('{blob}').decode())\nprint(len(DATA))\n"),
         code(train)]
ev = copy.deepcopy(d5["cells"][1:])
for c in ev:
    if c["cell_type"] == "code":
        c["outputs"], c["execution_count"] = [], None
for c in ev:
    s = "".join(c["source"])
    if "T = tutor.Tutor(" in s:
        c["source"] = src(s.replace("tegcer_csv='tegcer/data/input/dataset.csv')", "tegcer_csv='tegcer/data/input/dataset.csv', adapter='distill_lora')"))
        assert "adapter='distill_lora'" in "".join(c["source"])
# 2026-11-17 김형근 결정: 저장된 D5는 v5 이전 코드로 돌린 것이라, 같은 런타임에서 어댑터만 끈 D5r을 다시 돌려 어댑터 효과만 비교한다.
# 튜터가 부르는 llm.chat에 use_adapter=False를 강제한다(숨은 수정도 원래 어댑터를 끄므로 같음). 모델을 다시 올리지 않는다.
run = "".join(ev[-1]["source"])
for a, b in (("SUMMARY_START", "BASE_SUMMARY_START"), ("SUMMARY_END", "BASE_SUMMARY_END"), ("INFOS_JSON ", "BASE_INFOS_JSON "),
             ("ROWS_JSON ", "BASE_ROWS_JSON "), ("ALL_DONE", "BASE_DONE")):
    assert a in run; run = run.replace(a, b)
base = code("# ===== D5r: 같은 튜터, 어댑터 끔 (비교 기준) =====\n"
            "D6_INFOS, D6_ROWS = INFOS, ROWS\n"
            "_chat = T.llm.chat\n"
            "T.llm.chat = lambda *a, **k: _chat(*a, **{**k, 'use_adapter': False})\n" + run)
nb = dict(d5, cells=cells + [md("## 평가 D6: 지금 튜터 + 증류 어댑터 (D5와 같은 셀)\n")] + ev
          + [md("## 비교 기준 D5r: 같은 런타임, 어댑터만 끔 (약 20분)\n\nD6 결과가 위에 다 나온 뒤 실행된다. 이 셀이 중간에 끊겨도 D6 결과는 남는다.\n"), base])
json.dump(nb, open("experiments/distill/distill_train_eval.ipynb", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print("셀", len(nb["cells"]), "학습 데이터", len(data))
