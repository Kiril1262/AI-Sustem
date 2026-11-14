"""Порівняння якості fp16 і Q4_K_M на 10 промптах. Результат: quality_compare.md."""
import argparse
from openai import OpenAI

p = argparse.ArgumentParser()
p.add_argument("--base-url", default="http://localhost:11434/v1")
p.add_argument("--before", default="qwen3:4b-instruct-2507-fp16")
p.add_argument("--after", default="qwen3:4b-instruct-2507-q4_K_M")
a = p.parse_args()
c = OpenAI(base_url=a.base_url, api_key="ollama")

PROMPTS = [
    "Що таке квантизація моделей? Поясни двома реченнями.",
    "Translate to English: «Я вивчаю штучний інтелект у Житомирі».",
    "Переклади українською: «Local models run on your own hardware».",
    "Скільки буде 17 * 23? Відповідай лише числом.",
    "Напиши функцію Python, яка перевіряє, чи є рядок паліндромом.",
    "Столиця Австралії? Відповідай одним словом.",
    "Склади короткий план підготовки до іспиту з трьох пунктів.",
    "У кошику 5 яблук, я з'їв 2 і купив ще 4. Скільки яблук зараз?",
    "Поясни різницю між RAM і VRAM простими словами.",
    "Скільки літер «р» у слові «трансформер»?",
]


def ask(model, q):
    r = c.chat.completions.create(model=model, messages=[{"role": "user", "content": q}],
                                  temperature=0, seed=1, max_tokens=300)
    return r.choices[0].message.content.strip()


out = ["# Порівняння якості", f"before = {a.before}", f"after = {a.after}", ""]
for model_key in ("before", "after"):
    pass
answers = {}
for key in ("before", "after"):          # спочатку одна модель, потім друга: менше перезавантажень
    m = getattr(a, key)
    answers[key] = []
    for q in PROMPTS:
        answers[key].append(ask(m, q))
        print(key, len(answers[key]), "/", len(PROMPTS))
for i, q in enumerate(PROMPTS):
    out += [f"## {i+1}. {q}", "", f"**fp16:** {answers['before'][i]}", "", f"**Q4_K_M:** {answers['after'][i]}", "",
            "Оцінка: _(однаково / fp16 краще / Q4_K_M краще)_", ""]
open("quality_compare.md", "w", encoding="utf-8").write("\n".join(out))
print("Готово: quality_compare.md")
