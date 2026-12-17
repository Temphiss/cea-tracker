"""RAG + LLM executive business report generator for CEA Tracker."""

import os
from datetime import datetime
from pathlib import Path
from typing import Dict
import pandas as pd

from src.database import fetch_all_assets, get_connection

try:
    from google import genai
except ImportError:
    genai = None


def generate_business_report(audit_summary: Dict, output_dir: str = "reports") -> str:
    """Aggregate SQL metrics + audit alerts and synthesize an executive Markdown report."""
    assets = fetch_all_assets()
    df = pd.DataFrame(assets)
    if df.empty:
        raise ValueError("No assets found in SQL database. Run with --seed first.")

    df["inventory_value"] = df["quantity"] * df["market_price"]
    df["total_cost"] = df["quantity"] * df["cost_basis"]
    df["margin_pct"] = ((df["market_price"] - df["cost_basis"]) / df["cost_basis"].clip(lower=0.01)) * 100

    total_value = df["inventory_value"].sum()
    total_cost = df["total_cost"].sum()
    avg_margin = df["margin_pct"].mean()
    out_of_stock = int((df["quantity"] == 0).sum())
    low_stock = int(((df["quantity"] > 0) & (df["quantity"] <= df["reorder_point"])).sum())

    by_category = df.groupby("category").agg(
        skus=("sku", "count"),
        units=("quantity", "sum"),
        market_value=("inventory_value", "sum"),
        avg_margin_pct=("margin_pct", "mean"),
    ).round(2)

    retrieved_context = (
        f"Total Tracked Assets: {len(df)}\n"
        f"Total Market Value: ${total_value:,.2f} (Cost Basis: ${total_cost:,.2f})\n"
        f"Average Unit Margin: {avg_margin:.1f}%\n"
        f"Out of Stock SKUs: {out_of_stock} | Low Stock SKUs: {low_stock}\n\n"
        f"Category Breakdown:\n{by_category.to_markdown()}\n\n"
        f"Top Priority Alerts:\n"
        + "\n".join(f"- [{a['severity']}] {a['sku']}: {a['message']}" for a in audit_summary["alerts"][:12])
    )

    report_md = _synthesize_with_llm(retrieved_context)
    if not report_md:
        report_md = (
            f"# CEA Tracker Weekly Inventory Report ({datetime.now().strftime('%Y-%m-%d')})\n\n"
            f"## Executive KPIs\n"
            f"- **Tracked Assets:** {len(df)} SKUs\n"
            f"- **Total Portfolio Market Value:** ${total_value:,.2f}\n"
            f"- **Estimated Gross Margin:** {avg_margin:.1f}%\n"
            f"- **Action Needed:** {out_of_stock} Out of Stock, {low_stock} Low Stock\n\n"
            f"## Category Performance\n{by_category.to_markdown()}\n\n"
            f"## Priority Restock & Margin Alerts\n"
            + "\n".join(f"- **{a['sku']}** ({a['alert_type']}): {a['message']}" for a in audit_summary["alerts"][:15])
        )

    Path(output_dir).mkdir(parents=True, exist_ok=True)
    filename = f"cea_report_{datetime.now().strftime('%Y%m%d_%H%M%S')}.md"
    out_path = str(Path(output_dir) / filename)
    Path(out_path).write_text(report_md, encoding="utf-8")

    with get_connection() as conn:
        conn.execute(
            "INSERT INTO generated_reports (report_title, file_path, summary) VALUES (?, ?, ?)",
            (filename, out_path, f"Tracked {len(df)} assets | Value ${total_value:,.2f}"),
        )
        conn.commit()

    return out_path


def _synthesize_with_llm(context: str) -> str:
    api_key = os.getenv("GEMINI_API_KEY")
    if not api_key or genai is None:
        return ""
    try:
        client = genai.Client(api_key=api_key)
        prompt = (
            "You are an e-commerce operations analyst. Using the retrieved SQL inventory metrics and alerts below, "
            "write a concise, executive-ready Markdown report with: Executive Summary, Category Breakdown, "
            "Urgent Restock Actions, and Margin Optimization Recommendations.\n\n"
            + context
        )
        response = client.models.generate_content(model="gemini-2.5-flash", contents=prompt)
        return response.text or ""
    except Exception:
        return ""
