from datetime import date, timedelta
import random

from database import Base, engine, SessionLocal
from models import Facility, Medicine, Inventory, Consumption

# Reset and recreate the demo database
Base.metadata.drop_all(bind=engine)
Base.metadata.create_all(bind=engine)

db = SessionLocal()
random.seed(42)

try:
    # 1. Facilities
    facilities = [
        Facility(name="City General Hospital", location="Guntur", transport_days=1),
        Facility(name="North Community Health Centre", location="Guntur", transport_days=2),
        Facility(name="South District Medical Centre", location="Guntur", transport_days=1.5),
    ]

    db.add_all(facilities)

    # 2. Medicines
    medicines = [
        Medicine(name="Medicine X", category="Essential", unit="units"),
        Medicine(name="Medicine Y", category="Antibiotic", unit="units"),
        Medicine(name="Medicine Z", category="Emergency", unit="units"),
    ]

    db.add_all(medicines)
    db.commit()

    # 3. Inventory
    # Facility A has a shortage of Medicine X.
    # Facility B has surplus Medicine X, including a batch nearing expiry.
    inventory = [
        # City General Hospital
        Inventory(facility_id=1, medicine_id=1, batch_number="X-A101",
                  quantity=8, daily_consumption=2, safety_stock=5,
                  expiry_date=date.today() + timedelta(days=180)),
        Inventory(facility_id=1, medicine_id=2, batch_number="Y-A101",
                  quantity=80, daily_consumption=3, safety_stock=15,
                  expiry_date=date.today() + timedelta(days=150)),
        Inventory(facility_id=1, medicine_id=3, batch_number="Z-A101",
                  quantity=20, daily_consumption=1, safety_stock=5,
                  expiry_date=date.today() + timedelta(days=120)),

        # North Community Health Centre
        Inventory(facility_id=2, medicine_id=1, batch_number="X-B201",
                  quantity=40, daily_consumption=1, safety_stock=10,
                  expiry_date=date.today() + timedelta(days=12)),
        Inventory(facility_id=2, medicine_id=1, batch_number="X-B202",
                  quantity=60, daily_consumption=1, safety_stock=10,
                  expiry_date=date.today() + timedelta(days=180)),
        Inventory(facility_id=2, medicine_id=2, batch_number="Y-B201",
                  quantity=10, daily_consumption=2, safety_stock=5,
                  expiry_date=date.today() + timedelta(days=90)),
        Inventory(facility_id=2, medicine_id=3, batch_number="Z-B201",
                  quantity=15, daily_consumption=1, safety_stock=5,
                  expiry_date=date.today() + timedelta(days=100)),

        # South District Medical Centre
        Inventory(facility_id=3, medicine_id=1, batch_number="X-C301",
                  quantity=20, daily_consumption=1, safety_stock=5,
                  expiry_date=date.today() + timedelta(days=150)),
        Inventory(facility_id=3, medicine_id=2, batch_number="Y-C301",
                  quantity=15, daily_consumption=1, safety_stock=5,
                  expiry_date=date.today() + timedelta(days=100)),
        Inventory(facility_id=3, medicine_id=3, batch_number="Z-C301",
                  quantity=120, daily_consumption=2, safety_stock=15,
                  expiry_date=date.today() + timedelta(days=200)),
    ]

    db.add_all(inventory)
    db.commit()

    # 4. Simulated consumption history (last 14 days)
    consumption_records = []

    for facility_id in range(1, 4):
        for medicine_id in range(1, 4):
            matching_rows = [
                item for item in inventory
                if item.facility_id == facility_id
                and item.medicine_id == medicine_id
            ]

            if not matching_rows:
                continue

            daily_rate = matching_rows[0].daily_consumption

            for days_ago in range(14, 0, -1):
                used = max(0, round(daily_rate + random.uniform(-0.5, 0.5)))

                consumption_records.append(
                    Consumption(
                        facility_id=facility_id,
                        medicine_id=medicine_id,
                        date=date.today() - timedelta(days=days_ago),
                        quantity_used=used
                    )
                )

    db.add_all(consumption_records)
    db.commit()

    print("MediRescue AI demo database seeded successfully!")
    print(f"Facilities: {db.query(Facility).count()}")
    print(f"Medicines: {db.query(Medicine).count()}")
    print(f"Inventory batches: {db.query(Inventory).count()}")
    print(f"Consumption records: {db.query(Consumption).count()}")

finally:
    db.close()