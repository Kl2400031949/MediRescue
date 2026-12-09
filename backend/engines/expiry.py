
from pathlib import Path
import pandas as pd

PROJECT_ROOT = Path(__file__).resolve().parents[2]
DATA_DIR = PROJECT_ROOT / "data"

INVENTORY_FILE = DATA_DIR / "fact_inventory_daily.csv"

def get_expiry_risks():
    columns = [
        "date",
        "warehouse_id",
        "sku_id",
        "closing_stock",
        "forecast_daily_demand_28d",
        "latest_batch_no",
        "latest_batch_expiry_date",
        "days_to_expiry_latest_batch"
    ]

    df = pd.read_csv(INVENTORY_FILE, usecols=columns)
    df["date"] = pd.to_datetime(df["date"])

    latest_date = df["date"].max()
    df = df[df["date"] == latest_date].copy()

    df["expiry_date"] = pd.to_datetime(
        df["latest_batch_expiry_date"], errors="coerce"
    )

    df["stock"] = pd.to_numeric(df["closing_stock"], errors="coerce").fillna(0)
    df["daily_demand"] = pd.to_numeric(
        df["forecast_daily_demand_28d"], errors="coerce"
    ).fillna(0)

    results = []

    for _, row in df.iterrows():
        if pd.isna(row["expiry_date"]):
            continue

        days_to_expiry = (row["expiry_date"] - latest_date).days

        if days_to_expiry < 0 or row["stock"] <= 0:
            continue

        daily_demand = max(row["daily_demand"], 0)
        expected_consumption = daily_demand * days_to_expiry
        potential_waste = max(
            row["stock"] - expected_consumption, 0
        )

        if days_to_expiry <= 30:
            risk = "Critical"
        elif days_to_expiry <= 60:
            risk = "High"
        elif days_to_expiry <= 90:
            risk = "Medium"
        else:
            risk = "Low"

        if potential_waste > 0 and days_to_expiry <= 90:
            action = "Prioritize FEFO distribution or redistribution"
        elif days_to_expiry <= 90:
            action = "Monitor batch and prioritize its consumption"
        else:
            action = "Continue normal inventory monitoring"

        results.append({
            "warehouse_id": row["warehouse_id"],
            "sku_id": row["sku_id"],
            "batch_number": row["latest_batch_no"],
            "stock_quantity": int(row["stock"]),
            "expiry_date": row["expiry_date"].strftime("%Y-%m-%d"),
            "days_to_expiry": int(days_to_expiry),
            "expected_consumption": round(expected_consumption),
            "potential_waste": round(potential_waste),
            "risk_level": risk,
            "recommended_action": action
        })

    results.sort(key=lambda x: x["days_to_expiry"])

    return {
        "snapshot_date": latest_date.strftime("%Y-%m-%d"),
        "total_batches": len(results),
        "at_risk": sum(
            r["risk_level"] in ["Critical", "High", "Medium"]
            for r in results
        ),
        "potential_waste_units": sum(
            r["potential_waste"] for r in results
        ),
        "risks": results
    }
