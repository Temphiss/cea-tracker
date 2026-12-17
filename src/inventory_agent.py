"""Automated inventory monitoring agent for stockouts, restocks, and margin alerts."""

import os
from typing import Dict, List
import requests
from src.database import get_connection, fetch_all_assets


def run_inventory_audit() -> Dict:
    """Audit all SQL assets, log alerts, and optionally dispatch Discord notifications."""
    assets = fetch_all_assets()
    alerts: List[Dict] = []

    for a in assets:
        margin_pct = ((a["market_price"] - a["cost_basis"]) / max(a["cost_basis"], 0.01)) * 100
        if a["quantity"] == 0:
            alerts.append({
                "sku": a["sku"],
                "alert_type": "OUT_OF_STOCK",
                "severity": "HIGH",
                "message": f"{a['name']} ({a['channel']}) is OUT OF STOCK. Market price: ${a['market_price']:.2f}.",
            })
        elif a["quantity"] <= a["reorder_point"]:
            alerts.append({
                "sku": a["sku"],
                "alert_type": "LOW_STOCK",
                "severity": "MEDIUM",
                "message": f"{a['name']} has {a['quantity']} units left (reorder threshold: {a['reorder_point']}).",
            })
        if margin_pct >= 45.0 and a["quantity"] > 0:
            alerts.append({
                "sku": a["sku"],
                "alert_type": "HIGH_MARGIN",
                "severity": "INFO",
                "message": f"{a['name']} carries a {margin_pct:.1f}% margin (${a['cost_basis']:.2f} -> ${a['market_price']:.2f}).",
            })

    with get_connection() as conn:
        conn.executemany(
            "INSERT INTO inventory_alerts (sku, alert_type, severity, message) VALUES (:sku, :alert_type, :severity, :message)",
            alerts,
        )
        conn.commit()

    webhook_url = os.getenv("DISCORD_WEBHOOK_URL")
    if webhook_url and alerts:
        high_alerts = [a for a in alerts if a["severity"] == "HIGH"][:5]
        if high_alerts:
            content = "**CEA Tracker High-Priority Inventory Alerts**\n" + "\n".join(
                f"- `{a['sku']}`: {a['message']}" for a in high_alerts
            )
            try:
                requests.post(webhook_url, json={"content": content}, timeout=8)
            except Exception:
                pass

    return {"total_assets": len(assets), "alerts_generated": len(alerts), "alerts": alerts}
