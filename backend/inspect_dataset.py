
import csv
from pathlib import Path

DATA_DIR = Path(__file__).resolve().parent.parent / "data"

for file_path in sorted(DATA_DIR.glob("*.csv")):
    print("\n" + "=" * 70)
    print("FILE:", file_path.name)

    with open(file_path, "r", encoding="utf-8-sig", newline="") as f:
        reader = csv.DictReader(f)
        print("COLUMNS:", reader.fieldnames)

        count = 0
        for row in reader:
            if count < 3:
                print("SAMPLE:", row)
            count += 1

        print("TOTAL RECORDS:", count)

print("\nDATASET INSPECTION COMPLETE")
