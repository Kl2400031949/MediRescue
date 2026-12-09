
from pathlib import Path
import pandas as pd

PROJECT_ROOT = Path(__file__).resolve().parents[2]
DATA_DIR = PROJECT_ROOT / "data"

INVENTORY_FILE = DATA_DIR / "fact_inventory_daily.csv"
SKU_FILE = DATA_DIR / "dim_sku.csv"
WAREHOUSE_FILE = DATA_DIR / "dim_warehouse.csv"

def get_stockout_risks():
    columns = [
        "date", "warehouse_id", "sku_id", "supplier_id",
        "closing_stock", "on_order_qty",
        "forecast_daily_demand_28d",
        "expected_lead_time_days", "safety_stock",
        "outbreak_flag", "supplier_disruption_flag"
    ]

    df = pd.read_csv(INVENTORY_FILE, usecols=columns)
    df["date"] = pd.to_datetime(df["date"])

    # Use the latest historical inventory snapshot
    latest_date = df["date"].max()
    df = df[df["date"] == latest_date].copy()

    # Load medicine and warehouse information
    medicines = pd.read_csv(SKU_FILE)
    warehouses = pd.read_csv(WAREHOUSE_FILE)

    df = df.merge(
        medicines[["sku_id", "product_name", "category"]],
        on="sku_id",
        how="left"
    )

    # Calculate inventory risk independently
    results = []

    for _, row in df.iterrows():
        stock = max(float(row["closing_stock"]), 0)
        incoming = max(float(row["on_order_qty"]), 0)
        demand = max(float(row["forecast_daily_demand_28d"]), 0.01)
        lead_time = max(float(row["expected_lead_time_days"]), 0)
        safety_stock = max(float(row["safety_stock"]), 0)

        days_cover = stock / demand
        available_stock = stock + incoming
        lead_time_demand = demand * lead_time
        required_stock = lead_time_demand + safety_stock

        shortage = max(required_stock - available_stock, 0)

        # Transparent heuristic risk score, not a calibrated probability
        risk_score = min(
            100,
            max(0, (lead_time + 14 - days_cover) / 14 * 70)
            + (20 if int(row["outbreak_flag"]) == 1 else 0)
            + (10 if int(row["supplier_disruption_flag"]) == 1 else 0)
        )

        if days_cover <= lead_time:
            risk_level = "Critical"
            action = "Urgent replenishment or redistribution required"
        elif days_cover <= lead_time + 7:
            risk_level = "High"
            action = "Place priority purchase order"
        elif days_cover <= lead_time + 14:
            risk_level = "Medium"
            action = "Monitor stock and prepare replenishment"
        else:
            risk_level = "Low"
            action = "Continue routine monitoring"

        results.append({
            "medicine": row["product_name"],
            "category": row["category"],
            "sku_id": row["sku_id"],
            "warehouse_id": row["warehouse_id"],
            "supplier_id": row["supplier_id"],
            "stock": round(stock),
            "incoming_stock": round(incoming),
            "daily_demand": round(demand, 2),
            "days_of_cover": round(days_cover, 1),
            "lead_time_days": round(lead_time, 1),
            "safety_stock": round(safety_stock),
            "shortage_quantity": round(shortage),
            "risk_score": round(risk_score, 1),
            "risk_level": risk_level,
            "recommended_action": action
        })

    results.sort(key=lambda x: x["risk_score"], reverse=True)

    return {
        "snapshot_date": latest_date.strftime("%Y-%m-%d"),
        "total_products": len(results),
        "critical": sum(r["risk_level"] == "Critical" for r in results),
        "high": sum(r["risk_level"] == "High" for r in results),
        "medium": sum(r["risk_level"] == "Medium" for r in results),
        "low": sum(r["risk_level"] == "Low" for r in results),
        "risks": results
    }
