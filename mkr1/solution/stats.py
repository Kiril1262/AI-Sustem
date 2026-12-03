#!/usr/bin/env python3
"""Таблиця «до / після» з evidence/runs.csv (економія рахується лише за запусками з AI)."""
import csv, pathlib
LOG = pathlib.Path(__file__).resolve().parent.parent / "evidence" / "runs.csv"
rows = list(csv.DictReader(open(LOG, encoding="utf-8")))
if not rows:
    raise SystemExit("runs.csv порожній")
f = lambda r, k: float(r[k]) if r[k] != "" else None
ai = [r for r in rows if r["mode"] == "ai" and r["status"] == "ok"]
fb = [r for r in rows if r not in ai]
mean = lambda xs: sum(xs) / len(xs)
print(f"Запусків: {len(rows)} (AI успішно: {len(ai)}, резервний режим/помилки: {len(fb)}), "
      f"позначених термінів: {sum(int(r['flagged_terms']) for r in rows)}")
print("\n| Файл | Режим | Ручний, хв | AI, с | Перевірка, хв | Після AI, хв |\n|---|---|---|---|---|---|")
for r in rows:
    b = f(r, "before_min"); a = f(r, "seconds") / 60 + f(r, "review_min")
    print(f"| {r['file']} | {r['mode']} ({r['status']}) | {b if b is not None else '—'} | {r['seconds']} | {r['review_min']} | {a:.1f} |")
meas = [r for r in ai if f(r, "before_min") is not None]
if meas:
    b = mean([f(r, "before_min") for r in meas])
    gen = mean([f(r, "seconds") for r in meas]) / 60
    rev = mean([f(r, "review_min") for r in meas])
    a = gen + rev
    print(f"\nСередні значення за {len(meas)} успішними AI-запусками:")
    print("\n| Показник | До AI | Після AI |\n|---|---|---|")
    print(f"| Час на 1 конспект, хв | {b:.1f} | {a:.1f} |")
    print(f"| з них генерація AI, хв | — | {gen:.1f} |")
    print(f"| з них перевірка результату, хв | — | {rev:.1f} |")
    print(f"| Економія часу | — | {(1 - a / b) * 100:.0f}% |")
    print(f"| Токени (вхід / вихід) | — | {mean([int(r['in_tokens']) for r in meas]):.0f} / {mean([int(r['out_tokens']) for r in meas]):.0f} |")
    print(f"| Вартість одного прогону | 0 | ${mean([f(r, 'cost_usd') for r in meas]):.4f} |")
