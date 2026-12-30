import os
import json
import torch
import subprocess
from transformers import (
    AutoTokenizer,
    Gemma3ForConditionalGeneration,
    BitsAndBytesConfig,
    DataCollatorForLanguageModeling,
)
from peft import LoraConfig, get_peft_model, prepare_model_for_kbit_training, PeftModel
from trl import SFTTrainer, SFTConfig
from datasets import Dataset

# =========================================================
# 0 Path setup
# =========================================================

BASE_DIR      = os.getcwd()
MODEL_ID      = "/workspace/gemma-3-4b-it"
TRAIN_PATH    = os.path.join(BASE_DIR, "train_guardrail_v2.jsonl")
LORA_DIR      = os.path.join(BASE_DIR, "lora_adapter")
MERGED_DIR    = "/workspace/merged_model"
GGUF_DIR      = "/workspace/gguf"
LLAMA_CPP_DIR = os.path.join(BASE_DIR, "llama.cpp")

os.makedirs(LORA_DIR,   exist_ok=True)
os.makedirs(MERGED_DIR, exist_ok=True)
os.makedirs(GGUF_DIR,   exist_ok=True)

# =========================================================
# 1 Load tokenizer
# =========================================================

print("토크나이저 로드 중...")
tokenizer = AutoTokenizer.from_pretrained(MODEL_ID, use_fast=False)

if tokenizer.pad_token is None:
    tokenizer.pad_token = tokenizer.eos_token

tokenizer.padding_side = "right"

# =========================================================
# 2 Load and convert data + tokenize
# =========================================================

print("데이터 로드 중...")

def convert_and_tokenize(line):
    data = json.loads(line)
    convs = data["conversations"]
    messages = []
    for c in convs:
        if c["role"] == "system":
            messages.append({"role": "system",    "content": c["value"]})
        elif c["role"] == "user":
            messages.append({"role": "user",      "content": c["value"]})
        elif c["role"] == "assistant":
            messages.append({"role": "assistant", "content": c["value"]})

    text = tokenizer.apply_chat_template(
        messages,
        tokenize=False,
        add_generation_prompt=False,
    )

    tokenized = tokenizer(
        text,
        truncation=True,
        max_length=1024,
        padding=False,
    )

    # Add token_type_ids explicitly (required for Gemma3 training)
    tokenized["token_type_ids"] = [0] * len(tokenized["input_ids"])
    tokenized["labels"] = tokenized["input_ids"].copy()

    return tokenized

raw_lines = open(TRAIN_PATH, "r", encoding="utf-8").readlines()
converted = [convert_and_tokenize(l) for l in raw_lines]

dataset = Dataset.from_list(converted)
print(f"Dataset size: {len(dataset)}")
print(f"컬럼: {dataset.column_names}")
print("=" * 50)

# =========================================================
# 3 Load model
# =========================================================

print("모델 로드 중...")

bnb_config = BitsAndBytesConfig(
    load_in_8bit=True,
)

base_model = Gemma3ForConditionalGeneration.from_pretrained(
    MODEL_ID,
    quantization_config=bnb_config,
    device_map="auto",
    attn_implementation="eager",
)

base_model.config.use_cache = False
base_model = prepare_model_for_kbit_training(base_model)

# =========================================================
# 4 LoRA configuration
# =========================================================

peft_config = LoraConfig(
    r=16,
    lora_alpha=32,
    target_modules=["q_proj", "k_proj", "v_proj", "o_proj",
                    "gate_proj", "up_proj", "down_proj"],
    lora_dropout=0.05,
    bias="none",
    task_type="CAUSAL_LM",
)

model = get_peft_model(base_model, peft_config)
model.print_trainable_parameters()
model.enable_input_require_grads()

# =========================================================
# 5 Data collator
# =========================================================

data_collator = DataCollatorForLanguageModeling(
    tokenizer=tokenizer,
    mlm=False,
)

# =========================================================
# 6 Training configuration
# =========================================================

sft_config = SFTConfig(
    output_dir="./outputs",
    max_length=1024,
    packing=False,
    remove_unused_columns=False,
    per_device_train_batch_size=1,
    gradient_accumulation_steps=8,
    num_train_epochs=3,
    learning_rate=2e-4,
    bf16=True,
    logging_steps=10,
    save_steps=200,
    save_total_limit=2,
    optim="paged_adamw_8bit",
    warmup_ratio=0.05,
    lr_scheduler_type="cosine",
    report_to="none",
    gradient_checkpointing=True,
    gradient_checkpointing_kwargs={"use_reentrant": False},
)

trainer = SFTTrainer(
    model=model,
    train_dataset=dataset,
    args=sft_config,
    data_collator=data_collator,
)

# =========================================================
# 7 Run training
# =========================================================

print("LoRA 학습 시작...")
trainer.train()

print("LoRA 저장...")
trainer.model.save_pretrained(LORA_DIR)
tokenizer.save_pretrained(LORA_DIR)
print(f"LoRA 저장 완료: {LORA_DIR}")

# =========================================================
# 8 Merge
# =========================================================

print("모델 병합 중...")

base_model = Gemma3ForConditionalGeneration.from_pretrained(
    MODEL_ID,
    torch_dtype=torch.float16,
    device_map="auto",
)

model = PeftModel.from_pretrained(base_model, LORA_DIR)
merged_model = model.merge_and_unload()

merged_model.save_pretrained(MERGED_DIR)
tokenizer.save_pretrained(MERGED_DIR)
print(f"병합 완료: {MERGED_DIR}")

# =========================================================
# 9 GGUF conversion
# =========================================================

print("llama.cpp 설치 중...")
if not os.path.exists(LLAMA_CPP_DIR):
    subprocess.run(
        ["git", "clone", "https://github.com/ggerganov/llama.cpp", LLAMA_CPP_DIR],
        check=True
    )

subprocess.run(
    ["pip", "install", "-q", "-r", os.path.join(LLAMA_CPP_DIR, "requirements.txt")],
    check=True
)

gguf_path      = os.path.join(GGUF_DIR, "guardrail-q8_0.gguf")
convert_script = os.path.join(LLAMA_CPP_DIR, "convert_hf_to_gguf.py")

subprocess.run([
    "python3", convert_script,
    MERGED_DIR,
    "--outfile", gguf_path,
    "--outtype", "q8_0",
], check=True)

print("=" * 50)
print("파이프라인 완료!")
print(f"GGUF 위치: {gguf_path}")
print("=" * 50)
print("\n다음 단계 - Ollama 등록:")
print("  ollama create guardrail -f Modelfile")