#!/usr/bin/env python3
"""Конспектування лекцій/текстів: підсумок + ключові терміни + питання для самоперевірки."""
import argparse, csv, json, os, re, sys, time, pathlib
from collections import Counter
from datetime import datetime

ROOT = pathlib.Path(__file__).resolve().parent
EVID = ROOT.parent / "evidence"
OUT = EVID / "outputs"
LOG = EVID / "runs.csv"
GEMINI_KEY = os.getenv("GEMINI_API_KEY") or os.getenv("GOOGLE_API_KEY")
PROVIDER = os.getenv("PROVIDER") or ("gemini" if GEMINI_KEY else "anthropic")
MODEL = os.getenv("MODEL") or ("gemini-4-hydrogen" if PROVIDER == "gemini" else "claude-haiku-5-5")
_free = PROVIDER == "gemini"  # безкоштовний рівень Google AI Studio
PRICE_IN = float(os.getenv("PRICE_IN_PER_MTOK", "0" if _free else "1.0"))
PRICE_OUT = float(os.getenv("PRICE_OUT_PER_MTOK", "0" if _free else "5.0"))
HAS_KEY = bool(GEMINI_KEY) if PROVIDER == "gemini" else bool(os.getenv("ANTHROPIC_API_KEY"))
CHUNK = 40000
FIELDS = ["timestamp", "file", "chars", "mode", "seconds", "in_tokens", "out_tokens",
          "cost_usd", "status", "flagged_terms", "before_min", "review_min"]

SYSTEM = """Ти асистент-конспектувальник. Користуйся ЛИШЕ наданим текстом, нічого не вигадуй.
Відповідай мовою тексту. Поверни ТІЛЬКИ валідний JSON без markdown-огорожі:
{"title": str,
 "summary": [str, ...],            // 5-8 тез
 "key_terms": [{"term": str, "definition": str}, ...],  // 5-10, term дослівно з тексту
 "questions": [{"q": str, "a": str}, ...]}              // 5 питань для самоперевірки"""


def validate(d):
    if not isinstance(d, dict):
        raise ValueError("not an object")
    if not isinstance(d.get("title"), str) or not d["title"].strip():
        raise ValueError("title")
    if not (isinstance(d.get("summary"), list) and d["summary"] and all(isinstance(x, str) for x in d["summary"])):
        raise ValueError("summary")
    if not (isinstance(d.get("key_terms"), list) and all(isinstance(x, dict) and {"term", "definition"} <= x.keys() for x in d["key_terms"])):
        raise ValueError("key_terms")
    if not (isinstance(d.get("questions"), list) and d["questions"] and all(isinstance(x, dict) and {"q", "a"} <= x.keys() for x in d["questions"])):
        raise ValueError("questions")
    return d


def parse_json(txt):
    txt = txt.strip()
    txt = re.sub(r"^```(?:json)?\s*|\s*```$", "", txt)
    return validate(json.loads(txt))


def chunks(text):
    parts, cur = [], ""
    for p in re.split(r"\n\s*\n", text):
        if len(cur) + len(p) > CHUNK and cur:
            parts.append(cur); cur = ""
        cur += p + "\n\n"
    if cur.strip():
        parts.append(cur)
    return parts


def ask_model(text, usage):
    if PROVIDER == "gemini":
        from google import genai
        from google.genai import types
        client = genai.Client(api_key=GEMINI_KEY)
        r = client.models.generate_content(
            model=MODEL, contents=text,
            config=types.GenerateContentConfig(system_instruction=SYSTEM, response_mime_type="application/json"))
        um = r.usage_metadata
        usage[0] += (um.prompt_token_count or 0) if um else 0
        usage[1] += (um.candidates_token_count or 0) if um else 0
        return r.text or ""
    import anthropic
    client = anthropic.Anthropic(max_retries=3, timeout=120)
    r = client.messages.create(model=MODEL, max_tokens=3000, system=SYSTEM,
                               messages=[{"role": "user", "content": text}])
    usage[0] += r.usage.input_tokens
    usage[1] += r.usage.output_tokens
    return "".join(b.text for b in r.content if b.type == "text")


def call_api(text, usage):
    last = None
    for attempt in range(3):
        try:
            return parse_json(ask_model(text, usage))
        except (ValueError, json.JSONDecodeError) as e:
            last = e
        except Exception as e:  # мережа, ліміти (429) тощо
            last = e
            time.sleep(2 * (attempt + 1))
    raise RuntimeError(f"помилка моделі: {last}")


def offline(text):
    """Резервний екстрактивний режим без AI (працює без мережі/ключа)."""
    sents = [s.strip() for s in re.split(r"(?<=[.!?])\s+", text) if len(s.strip()) > 40]
    words = Counter(w.lower() for w in re.findall(r"[\wʼ'’-]{6,}", text))
    terms = [w for w, _ in words.most_common(8)]
    pick = lambda n: sents[:: max(1, len(sents) // n)][:n] if sents else [text[:200]]
    return {"title": (sents[0][:70] if sents else "Без назви"),
            "summary": pick(6),
            "key_terms": [{"term": t, "definition": next((s for s in sents if t in s.lower()), "")} for t in terms],
            "questions": [{"q": f"Що в тексті сказано про «{t}»?", "a": next((s for s in sents if t in s.lower()), "")} for t in terms[:5]]}


def merge(parts):
    seen, terms = set(), []
    for p in parts:
        for t in p["key_terms"]:
            if t["term"].lower() not in seen:
                seen.add(t["term"].lower()); terms.append(t)
    return {"title": parts[0]["title"], "summary": [s for p in parts for s in p["summary"]],
            "key_terms": terms[:12], "questions": [q for p in parts for q in p["questions"]][:8]}


def render(d, flagged):
    o = [f"# {d['title']}", "", "## Підсумок", *[f"- {s}" for s in d["summary"]], "", "## Ключові терміни"]
    for t in d["key_terms"]:
        mark = " ⚠️ (не знайдено в тексті — перевірити)" if t["term"] in flagged else ""
        o.append(f"- **{t['term']}** — {t['definition']}{mark}")
    o += ["", "## Питання для самоперевірки"]
    for i, q in enumerate(d["questions"], 1):
        o += [f"{i}. {q['q']}", f"   - Відповідь: {q['a']}"]
    return "\n".join(o) + "\n"


def log(row):
    EVID.mkdir(parents=True, exist_ok=True)
    new = not LOG.exists()
    with open(LOG, "a", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, FIELDS)
        if new:
            w.writeheader()
        w.writerow(row)


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("input", help="шлях до .txt/.md файлу")
    ap.add_argument("--offline", action="store_true", help="без AI (екстрактивний режим)")
    ap.add_argument("--before-min", type=float, default=None, help="скільки хв заняв би ручний конспект")
    ap.add_argument("--review-min", type=float, default=0, help="скільки хв пішло на перевірку результату")
    a = ap.parse_args()

    p = pathlib.Path(a.input)
    if not p.is_file():
        sys.exit(f"Файл не знайдено: {p}")
    text = p.read_text(encoding="utf-8", errors="replace").strip()
    if len(text) < 200:
        sys.exit("Текст закороткий (<200 символів) — AI тут не потрібен.")

    usage, mode, status, t0 = [0, 0], "ai", "ok", time.time()
    if a.offline or not HAS_KEY:
        mode, data = "offline", offline(text)
        if not a.offline:
            print("API-ключ не задано — резервний режим.", file=sys.stderr)
    else:
        try:
            data = merge([call_api(c, usage) for c in chunks(text)])
        except Exception as e:
            print(f"API недоступний/помилка ({e}) — резервний режим.", file=sys.stderr)
            mode, status, data = "offline", "api_fallback", offline(text)

    low = text.lower()
    flagged = {t["term"] for t in data["key_terms"] if t["term"].lower() not in low}
    secs = time.time() - t0
    cost = usage[0] / 1e6 * PRICE_IN + usage[1] / 1e6 * PRICE_OUT

    OUT.mkdir(parents=True, exist_ok=True)
    dest = OUT / f"{p.stem}_{datetime.now():%Y%m%d_%H%M%S}.md"
    dest.write_text(render(data, flagged), encoding="utf-8")
    log({"timestamp": datetime.now().isoformat(timespec="seconds"), "file": p.name, "chars": len(text),
         "mode": mode, "seconds": round(secs, 1), "in_tokens": usage[0], "out_tokens": usage[1],
         "cost_usd": round(cost, 5), "status": status, "flagged_terms": len(flagged),
         "before_min": a.before_min if a.before_min is not None else "", "review_min": a.review_min})
    print(dest.read_text(encoding="utf-8"))
    print(f"[{mode}{'/' + PROVIDER + ':' + MODEL if mode == 'ai' else ''}] {secs:.1f}с, ${cost:.4f} → {dest}", file=sys.stderr)


if __name__ == "__main__":
    main()
