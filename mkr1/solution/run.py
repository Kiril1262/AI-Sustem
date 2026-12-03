1#!/usr/bin/env python3
"""Єдина точка запуску: python run.py [файл.txt]"""
import os, pathlib, subprocess, sys

HERE = pathlib.Path(__file__).resolve().parent


def load_env():
    env = HERE / ".env"
    if env.is_file():
        for line in env.read_text(encoding="utf-8").splitlines():
            if "=" in line and not line.strip().startswith("#"):
                k, v = line.split("=", 1)
                os.environ.setdefault(k.strip(), v.strip().strip('"').strip("'"))


def ensure_sdk():
    try:
        import google.genai  # noqa: F401
        import anthropic  # noqa: F401
    except ImportError:
        print("Встановлюю залежності...")
        r = subprocess.call([sys.executable, "-m", "pip", "install", "-q", "-r", str(HERE / "requirements.txt")])
        if r != 0:
            print("Не вдалося встановити залежності автоматично: виконайте pip install -r requirements.txt. Далі — резервний режим.")


def ask_float(prompt):
    s = input(prompt).strip().replace(",", ".")
    return s if s else None


def main():
    load_env()
    ensure_sdk()
    path = sys.argv[1] if len(sys.argv) > 1 else input("Шлях до текстового файлу (.txt/.md): ").strip().strip('"')
    if not (os.getenv("GEMINI_API_KEY") or os.getenv("GOOGLE_API_KEY") or os.getenv("ANTHROPIC_API_KEY")):
        print("УВАГА: ключ API не задано (додайте GEMINI_API_KEY у solution/.env) — буде резервний режим без AI.")
    before = ask_float("Скільки хв заняв би ручний конспект? (Enter — пропустити): ")
    review = ask_float("Скільки хв пішло на перевірку результату? (Enter — 0): ") or "0"

    cmd = [sys.executable, str(HERE / "summarize.py"), path, "--review-min", review]
    if before:
        cmd += ["--before-min", before]
    if subprocess.call(cmd) != 0:
        sys.exit(1)
    print("\n=== Статистика ===")
    subprocess.call([sys.executable, str(HERE / "stats.py")])


if __name__ == "__main__":
    main()
