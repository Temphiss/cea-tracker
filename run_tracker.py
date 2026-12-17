"""CLI entry point for CEA Tracker (Catch 'Em All)."""

import argparse
import os
from dotenv import load_dotenv

from src.database import init_db, seed_demo_assets, fetch_all_assets
from src.inventory_agent import run_inventory_audit
from src.sheets_sync import push_assets_to_sheet
from src.rag_reporter import generate_business_report

load_dotenv()


def main():
    parser = argparse.ArgumentParser(description="Run CEA Tracker inventory agent, Sheets sync & RAG reporting.")
    parser.add_argument("--seed", action="store_true", help="Seed 105 demo assets into SQLite.")
    parser.add_argument("--sync-sheets", action="store_true", help="Sync inventory table to Google Sheets.")
    parser.add_argument("--report", action="store_true", help="Generate an executive Markdown report.")
    args = parser.parse_args()

    init_db()
    if args.seed:
        added = seed_demo_assets(105)
        print(f"Seeded {added} sample assets into SQLite.")

    audit = run_inventory_audit()
    print(f"Audit complete: {audit['total_assets']} assets checked | {audit['alerts_generated']} alerts logged.")

    if args.sync_sheets:
        sheet_id = os.getenv("GOOGLE_SHEET_ID")
        sa_path = os.getenv("GOOGLE_SERVICE_ACCOUNT_JSON", "service_account.json")
        if not sheet_id:
            raise ValueError("Set GOOGLE_SHEET_ID in .env to sync with Google Sheets.")
        count = push_assets_to_sheet(fetch_all_assets(), sheet_id=sheet_id, service_account_path=sa_path)
        print(f"Synced {count} assets to Google Sheets.")

    if args.report:
        report_path = generate_business_report(audit)
        print(f"Generated business report: {report_path}")


if __name__ == "__main__":
    main()
