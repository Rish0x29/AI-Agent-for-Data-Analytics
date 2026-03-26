"""Generate sample datasets for the analytics agent demo."""
import csv
import json
import sqlite3
import random
from datetime import date, timedelta
from pathlib import Path

random.seed(42)
OUT = Path(__file__).parent

# ── sales_data.csv ───────────────────────────────────────────────────────────
regions = ["West", "East", "Central"]
products = {
    "P001": ("Widget Pro",   29.99, 18.00),
    "P002": ("DataSync",     49.99, 30.00),
    "P003": ("CloudKit",     99.99, 60.00),
    "P004": ("MicroModule",  14.99,  8.00),
    "P005": ("HyperLink Pro",79.99, 50.00),
}
reps = {
    "West":    ["Alice", "Frank"],
    "East":    ["Bob", "Grace"],
    "Central": ["Carol", "Hank"],
}

rows = []
start = date(2024, 1, 1)
for i in range(180):
    d = start + timedelta(days=i // 3)
    region = regions[i % 3]
    pid = random.choice(list(products))
    name, price, cost = products[pid]
    rep = random.choice(reps[region])
    units = random.randint(50, 300)
    discount = random.choice([0, 0, 0, 0.05, 0.10])
    revenue = round(units * price * (1 - discount), 2)
    total_cost = round(units * cost, 2)
    rows.append([
        d.isoformat(), region, pid, rep, units,
        price, discount, revenue, total_cost,
    ])

with open(OUT / "sales_data.csv", "w", newline="") as f:
    w = csv.writer(f)
    w.writerow(["date", "region", "product_id", "sales_rep",
                "units_sold", "unit_price", "discount", "revenue", "cost"])
    w.writerows(rows)

# ── products.json ─────────────────────────────────────────────────────────────
categories = {"P001": "Hardware", "P002": "Software", "P003": "Cloud",
              "P004": "Hardware", "P005": "Software"}
suppliers  = {"P001": "AcmeCorp", "P002": "TechBase", "P003": "SkyVault",
              "P004": "AcmeCorp", "P005": "TechBase"}

records = []
for pid, (pname, price, cost) in products.items():
    records.append({
        "product_id":    pid,
        "name":          pname,
        "category":      categories[pid],
        "supplier":      suppliers[pid],
        "unit_price":    price,
        "unit_cost":     cost,
        "margin_pct":    round((price - cost) / price * 100, 1),
        "reorder_level": random.randint(20, 80),
        "weight_kg":     round(random.uniform(0.2, 5.0), 2),
    })

with open(OUT / "products.json", "w") as f:
    json.dump(records, f, indent=2)

# ── analytics.db (SQLite) ─────────────────────────────────────────────────────
db_path = OUT / "analytics.db"
db_path.unlink(missing_ok=True)
conn = sqlite3.connect(db_path)
cur = conn.cursor()

cur.execute("""
    CREATE TABLE monthly_targets (
        region TEXT, month TEXT, target_revenue REAL
    )
""")
months = ["2024-01", "2024-02", "2024-03", "2024-04", "2024-05", "2024-06"]
for region in regions:
    for month in months:
        cur.execute("INSERT INTO monthly_targets VALUES (?,?,?)",
                    (region, month, round(random.uniform(15000, 40000), 2)))

cur.execute("""
    CREATE TABLE rep_performance (
        sales_rep TEXT, quarter TEXT, quota REAL, achieved REAL
    )
""")
all_reps = [r for v in reps.values() for r in v]
for rep in all_reps:
    for q in ["Q1-2024", "Q2-2024"]:
        quota = round(random.uniform(20000, 60000), 2)
        achieved = round(quota * random.uniform(0.7, 1.3), 2)
        cur.execute("INSERT INTO rep_performance VALUES (?,?,?,?)",
                    (rep, q, quota, achieved))

conn.commit()
conn.close()

print("Sample data generated in:", OUT)
for f in sorted(OUT.iterdir()):
    if f.suffix in (".csv", ".json", ".db"):
        print(f"  {f.name}  ({f.stat().st_size:,} bytes)")
