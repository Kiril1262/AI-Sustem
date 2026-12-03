# Конспектування лекцій з AI

## Швидкий запуск
```bash
cd solution
cp .env.example .env   # вставте ключ API у .env (Windows: copy .env.example .env)
python run.py ../lecture.txt
```
`run.py` сам встановить залежності, прочитає `.env`, запитає час «до» і час перевірки та покаже статистику.

## Запуск вручну
```bash
cd solution
pip install -r requirements.txt
export GEMINI_API_KEY=...               # Windows: set GEMINI_API_KEY=...
python summarize.py ../lecture.txt --before-min 40 --review-min 3
python stats.py                          # таблиця «до / після» з ../evidence/runs.csv
```
- Без ключа або при збої API автоматично вмикається резервний режим (без AI); примусово: `--offline`.
- Провайдер: Gemini (`GEMINI_API_KEY`, безкоштовний рівень Google AI Studio) або Claude (`ANTHROPIC_API_KEY`, `PROVIDER=anthropic`). Модель: змінна `MODEL`. Ціни: `PRICE_IN_PER_MTOK`, `PRICE_OUT_PER_MTOK` (для Gemini за замовчуванням 0).
- Результати: `../evidence/outputs/*.md`, журнал запусків: `../evidence/runs.csv`.
