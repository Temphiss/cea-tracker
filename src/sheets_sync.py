"""Google Sheets API two-way sync for CEA Tracker."""

import os
from typing import List, Dict
import gspread
from google.oauth2.service_account import Credentials

SCOPES = [
    "https://www.googleapis.com/auth/spreadsheets",
    "https://www.googleapis.com/auth/drive",
]


def _get_client(service_account_path: str) -> gspread.Client:
    if not os.path.exists(service_account_path):
        raise FileNotFoundError(
            f"Missing Google service account file: {service_account_path}. Set GOOGLE_SERVICE_ACCOUNT_JSON in .env."
        )
    creds = Credentials.from_service_account_file(service_account_path, scopes=SCOPES)
    return gspread.authorize(creds)


def push_assets_to_sheet(
    assets: List[Dict],
    sheet_id: str,
    worksheet_name: str = "Inventory",
    service_account_path: str = "service_account.json",
) -> int:
    """Push SQL asset records to a Google Sheets tab with live margin columns."""
    client = _get_client(service_account_path)
    spreadsheet = client.open_by_key(sheet_id)
    try:
        ws = spreadsheet.worksheet(worksheet_name)
    except gspread.WorksheetNotFound:
        ws = spreadsheet.add_worksheet(title=worksheet_name, rows=max(len(assets) + 10, 100), cols=12)

    headers = ["SKU", "Name", "Category", "Channel", "Qty", "Reorder Point", "Cost Basis", "Market Price", "Margin %", "Status"]
    values = [headers]
    for a in assets:
        margin_pct = round(((a["market_price"] - a["cost_basis"]) / max(a["cost_basis"], 0.01)) * 100, 1)
        values.append([
            a["sku"], a["name"], a["category"], a["channel"], a["quantity"],
            a["reorder_point"], a["cost_basis"], a["market_price"], margin_pct, a["status"]
        ])

    ws.clear()
    ws.update(values, value_input_option="USER_ENTERED")
    return len(assets)
