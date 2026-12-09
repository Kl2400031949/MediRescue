
from pathlib import Path
import pandas as pd

PROJECT_ROOT = Path(__file__).resolve().parents[2]
DATA_DIR = PROJECT_ROOT / "data"

INVENTORY_FILE = DATA_DIR / "fact_inventory_daily.csv"

def get_redistribution_recommendations():
    columns = [
        "date", "warehouse_id", "sku_id",
        "closing_stock", "forecast_daily_demand_28d",
        "expected_lead_time_days", "safety_stock"
    ]

    df = pd.read_csv(INVENTORY_FILE, usecols=columns)
    df["date"] = pd.to_datetime(df["date"])

    latest_date = df["date"].max()
    df = df[df["date"] == latest_date].copy()

    for col in [
        "closing_stock", "forecast_daily_demand_28d",
        "expected_lead_time_days", "safety_stock"
    ]:
        df[col] = pd.to_numeric(df[col], errors="coerce").fillna(0)

    recommendations = []

    for sku_id, group in df.groupby("sku_id"):
        donors = []
        receivers = []

        for _, row in group.iterrows():
            stock = max(row["closing_stock"], 0)
            demand = max(row["forecast_daily_demand_28d"], 0.01)
            lead_time = max(row["expected_lead_time_days"], 0)
            safety = max(row["safety_stock"], 0)

            target_stock = (demand * (lead_time + 14)) + safety

            surplus = max(stock - target_stock, 0)
            shortage = max(target_stock - stock, 0)

            if surplus > 0:
                donors.append({
                    "warehouse": row["warehouse_id"],
                    "surplus": surplus
                })

            if shortage > 0:
                receivers.append({
                    "warehouse": row["warehouse_id"],
                    "shortage": shortage
                })

        for receiver in receivers:
            for donor in donors:
                if receiver["shortage"] <= 0:
                    break

                if donor["surplus"] <= 0:
                    continue

                if donor["warehouse"] == receiver["warehouse"]:
                    continue

                transfer_qty = min(
                    donor["surplus"],
                    receiver["shortage"]
                )

                if transfer_qty <= 0:
                    continue

                recommendations.append({
                    "medicine_sku": sku_id,
                    "from_warehouse": donor["warehouse"],
                    "to_warehouse": receiver["warehouse"],
                    "recommended_quantity": int(transfer_qty),
                    "status": "Pending Human Approval",
                    "reason": "Donor surplus can help receiver shortage"
                })

                donor["surplus"] -= transfer_qty
                receiver["shortage"] -= transfer_qty

    return {
        "snapshot_date": latest_date.strftime("%Y-%m-%d"),
        "total_recommendations": len(recommendations),
        "recommendations": recommendations
    }
