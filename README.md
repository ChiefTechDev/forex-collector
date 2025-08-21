# Forex Data Collector (ECB → Supabase)

A Python service that collects **daily** exchange rates (ECB data via `CurrencyConverter`), stores them in **Supabase**, and runs on a schedule in Docker.

## What it does

- Downloads **full ECB history** once per day and caches it: `data/ecb_YYYYMMDD.zip`.
- At **16:30 CET/CEST** (Europe/Zurich by default), collects:
  - **EUR → all other currencies** (~41)
  - **USD → all other currencies** (~41) via cross rates
- If today's ECB data isn't published yet (weekends/holidays), it **falls back** to the most recent business day, **logs** the fallback, and **stores rows using today's date** so later retries can **upsert** when fresh rates appear.
- Retries at **17:30** and **18:30** local time.

## Schema

```sql
CREATE TABLE exchange_rates (
  id SERIAL PRIMARY KEY,
  date DATE NOT NULL,
  base_currency VARCHAR(3) NOT NULL,
  target_currency VARCHAR(3) NOT NULL,
  exchange_rate DECIMAL(18, 6) NOT NULL,
  created_at TIMESTAMPTZ DEFAULT NOW(),
  updated_at TIMESTAMPTZ DEFAULT NOW(),
  UNIQUE(date, base_currency, target_currency)
);
