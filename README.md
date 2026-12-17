# CEA Tracker (Catch 'Em All)

AI agent workflows and automated inventory intelligence system tracking 100+ e-commerce & collectible team assets across SQL, Google Sheets API, and LLM/RAG business reporting—saving 15+ hours of manual checking per week.

## Features
- **SQL Inventory & Price History Store**: Tracks 100+ SKUs/assets with stock quantities, reorder thresholds, cost basis, market prices, and margin analytics.
- **Google Sheets API Integration (`gspread`)**: Two-way sync between SQLite and a shared team Google Sheet for live inventory visibility.
- **Automated Inventory Agent**: Detects low-stock triggers, high-margin opportunities, and price/stock anomalies, with optional Discord webhook alerts.
- **LLM + RAG Business Reporting**: Retrieves relevant inventory anomalies and asset metrics to generate executive-ready Markdown reports (with a deterministic local fallback if no API key is configured).

## Project Structure
```
cea-tracker/
├── run_tracker.py         # Main CLI workflow runner
├── schema.sql             # SQL schema for assets, snapshots & reports
├── src/
│   ├── database.py        # SQLite manager + 100+ asset demo seeder
│   ├── sheets_sync.py     # Google Sheets API read/write sync
│   ├── inventory_agent.py # Automated threshold/margin monitor & webhook alerts
│   └── rag_reporter.py    # RAG retrieval + Gemini executive report generator
├── requirements.txt
└── .env.example
```

## Quick Start
```bash
pip install -r requirements.txt
cp .env.example .env

# Seed 105 sample assets, run the monitoring agent, and generate a business report
python run_tracker.py --seed --report

# Sync live inventory to Google Sheets
python run_tracker.py --sync-sheets --report
```

## About this repo
This is a **public demo version** with generated sample data (105 demo assets). The tracker I use for real inventory runs privately on its own data, sheets and webhooks, which aren't included here.

## Tests
Run `pytest` (they also run on GitHub Actions on every push).

## License
MIT © Abdulmoiz Arfan
