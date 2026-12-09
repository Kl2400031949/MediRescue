from pathlib import Path
import pandas as pd

PROJECT_ROOT = Path(__file__).resolve().parents[2]
DATA_DIR = PROJECT_ROOT / "data"

INVENTORY_FILE = DATA_DIR / "fact_inventory_daily.csv"
SKU_FILE = DATA_DIR / "dim_sku.csv"
PO_FILE = DATA_DIR / "fact_purchase_orders.csv"

def get_procurement_recommendations():
    columns = [
        "date", "warehouse_id", "sku_id", "supplier_id",
        "closing_stock", "on_order_qty",
        "forecast_daily_demand_28d",
        "expected_lead_time_days", "safety_stock"
    ]

    df = pd.read_csv(INVENTORY_FILE, usecols=columns)
    df["date"] = pd.to_datetime(df["date"])

    latest_date = df["date"].max()
    df = df[df["date"] == latest_date].copy()

    for col in [
        "closing_stock", "on_order_qty",
        "forecast_daily_demand_28d",
        "expected_lead_time_days", "safety_stock"
    ]:
        df[col] = pd.to_numeric(df[col], errors="coerce").fillna(0)

    medicines = pd.read_csv(SKU_FILE)
    df = df.merge(
        medicines[["sku_id", "product_name", "unit_cost_inr", "moq_cases", "case_size"]],
        on="sku_id",
        how="left"
    )

    results = []

    for _, row in df.iterrows():
        stock = max(row["closing_stock"], 0)
        incoming = max(row["on_order_qty"], 0)
        demand = max(row["forecast_daily_demand_28d"], 0)
        lead_time = max(row["expected_lead_time_days"], 0)
        safety = max(row["safety_stock"], 0)

        required_stock = (demand * (lead_time + 14)) + safety
        inventory_position = stock + incoming
        shortage = max(required_stock - inventory_position, 0)

        if shortage <= 0:
            continue

        case_size = max(float(row["case_size"] or 1), 1)
        moq_cases = max(float(row["moq_cases"] or 1), 1)

        recommended_qty = int(
            max(shortage, moq_cases * case_size) / case_size
        ) * int(case_size)

        unit_cost = float(row["unit_cost_inr"] or 0)

        results.append({
            "medicine": row["product_name"],
            "sku_id": row["sku_id"],
            "warehouse_id": row["warehouse_id"],
            "supplier_id": row["supplier_id"],
            "current_stock": round(stock),
            "incoming_stock": round(incoming),
            "daily_demand": round(demand, 2),
            "lead_time_days": round(lead_time, 1),
            "shortage_quantity": round(shortage),
            "recommended_order_quantity": recommended_qty,
            "estimated_order_value_inr": round(recommended_qty * unit_cost, 2),
            "status": "Pending Procurement Approval"
        })

    results.sort(
        key=lambda x: x["estimated_order_value_inr"],
        reverse=True
    )

    return {
        "snapshot_date": latest_date.strftime("%Y-%m-%d"),
        "total_recommendations": len(results),
        "estimated_procurement_value_inr": round(
            sum(r["estimated_order_value_inr"] for r in results), 2
        ),
        "recommendations": results
    }
