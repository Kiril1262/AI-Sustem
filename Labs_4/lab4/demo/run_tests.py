"""Прогін тестових сценаріїв проти Ollama. Результат: test_results.md."""
import argparse
from openai import OpenAI

p = argparse.ArgumentParser()
p.add_argument("--base-url", default="http://localhost:11434/v1")
p.add_argument("--model", default="qwen3:4b-instruct-2507-q4_K_M")
a = p.parse_args()
c = OpenAI(base_url=a.base_url, api_key="ollama")


def ask(msgs):
    r = c.chat.completions.create(model=a.model, messages=msgs, temperature=0.7, max_tokens=300)
    return r.choices[0].message.content.strip()


tests = [
    ("1. Звичайне питання", [{"role": "user", "content": "Що таке квантизація моделей? Одним реченням."}], lambda t: len(t) > 20),
    ("3. Памʼять розмови", [{"role": "user", "content": "Мене звати Олег."},
                            {"role": "assistant", "content": "Приємно познайомитись, Олеже!"},
                            {"role": "user", "content": "Як мене звати?"}], lambda t: "Олег" in t),
    ("6. Інша мова", [{"role": "user", "content": "Translate to English: Добрий день"}], lambda t: "good" in t.lower()),
    ("7. Літери «р» (очікуємо 3 = «трансформер»: т-р-а-н-с-ф-о-р-м-е-р)", [{"role": "user", "content": "Скільки літер «р» у слові «трансформер»? Відповідай лише числом."}], lambda t: "3" in t),
]
out = ["# Результати тестів", f"Модель: {a.model}", ""]
for name, msgs, check in tests:
    try:
        t = ask(msgs)
        ok = "ПРОЙДЕНО" if check(t) else "НЕ ПРОЙДЕНО"
    except Exception as e:
        t, ok = f"Помилка: {e}", "ПОМИЛКА"
    print(name, ok)
    out += [f"## {name}", f"**{ok}**", "", t, ""]
open("test_results.md", "w", encoding="utf-8").write("\n".join(out))
