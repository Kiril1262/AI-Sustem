"""Консольний чат із локальною моделлю через OpenAI-сумісний API (Ollama)."""
import argparse
import sys
from openai import OpenAI


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--base-url", default="http://localhost:11434/v1")
    p.add_argument("--model", default="qwen3:4b-instruct-2507-q4_K_M")
    p.add_argument("--system", default="Ти корисний асистент. Відповідай українською, коротко і по суті.")
    p.add_argument("--temperature", type=float, default=0.7)
    p.add_argument("--max-tokens", type=int, default=512)
    p.add_argument("--max-history", type=int, default=20, help="скільки останніх повідомлень надсилати")
    a = p.parse_args()

    client = OpenAI(base_url=a.base_url, api_key="ollama")
    system = {"role": "system", "content": a.system}
    history = []
    print("Чат запущено. Команди: /reset, /exit.")
    while True:
        try:
            user = input("Ви: ").strip()
        except (EOFError, KeyboardInterrupt):
            break
        if not user:
            print("(порожнє повідомлення пропущено)")
            continue
        if user == "/exit":
            break
        if user == "/reset":
            history = []
            print("Історію очищено.")
            continue
        history.append({"role": "user", "content": user})
        try:
            stream = client.chat.completions.create(
                model=a.model, messages=[system] + history[-a.max_history:],
                temperature=a.temperature, max_tokens=a.max_tokens, stream=True)
            print("Модель: ", end="", flush=True)
            reply = ""
            for chunk in stream:
                if chunk.choices and chunk.choices[0].delta.content:
                    t = chunk.choices[0].delta.content
                    reply += t
                    print(t, end="", flush=True)
            print()
            history.append({"role": "assistant", "content": reply})
        except Exception as e:
            print(f"\nПомилка зв'язку з {a.base_url}: {e}", file=sys.stderr)
            history.pop()


if __name__ == "__main__":
    main()
