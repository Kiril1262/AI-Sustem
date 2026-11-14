"""Запасний вимірювач (TTFT, tokens/s), якщо немає офіційного bench.py з лекції 5.
Приклад: python bench_fallback.py --model qwen3:4b-instruct-2507-fp16 --label before
Дописує рядки у ../bench_results.csv."""
import argparse, csv, os, time
from openai import OpenAI

p = argparse.ArgumentParser()
p.add_argument("--base-url", default="http://localhost:11434/v1")
p.add_argument("--model", required=True)
p.add_argument("--label", required=True, choices=["before", "after"])
p.add_argument("--runs", type=int, default=5)
p.add_argument("--out", default=os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "bench_results.csv"))
a = p.parse_args()
c = OpenAI(base_url=a.base_url, api_key="ollama")
PROMPT = "Поясни простими словами, як працює KV-кеш у трансформерах. Напиши близько 200 слів."
new = not os.path.exists(a.out)
with open(a.out, "a", newline="", encoding="utf-8") as f:
    w = csv.writer(f)
    if new:
        w.writerow(["label", "model", "run", "ttft_s", "total_s", "completion_tokens", "tokens_per_s"])
    for i in range(a.runs + 1):  # перший прогін — прогрів, не пишемо
        t0 = time.perf_counter(); first = None; n = 0
        for ch in c.chat.completions.create(model=a.model, messages=[{"role": "user", "content": PROMPT}],
                                            temperature=0, max_tokens=300, stream=True,
                                            stream_options={"include_usage": True}):
            if ch.choices and ch.choices[0].delta.content and first is None:
                first = time.perf_counter() - t0
            if ch.usage:
                n = ch.usage.completion_tokens
        total = time.perf_counter() - t0
        tps = n / (total - first) if first and total > first else 0
        if i:
            w.writerow([a.label, a.model, i, round(first, 3), round(total, 3), n, round(tps, 2)])
            print(f"run {i}: ttft={first:.2f}s tokens={n} {tps:.1f} tok/s")
