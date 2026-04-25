import csv
import os
import mysql.connector

# ========================
# DB CONFIG
# ========================

DB_CONFIG = {
    "host": os.getenv("DB_HOST", "10.3.208.3"),
    "port": int(os.getenv("DB_PORT", "3306")),
    "user": os.getenv("DB_USER", "default"),
    "password": os.environ["DB_PASSWORD"],
    "database": os.getenv("DB_NAME", "iaf_dms"),
}

CSV_FILE = "docs_intersection.csv"

# ========================
# READ IDS FROM CSV
# ========================

ids = []

with open(CSV_FILE, mode="r", newline="", encoding="utf-8") as f:
    reader = csv.DictReader(f)
    for row in reader:
        ids.append(row["resource_id"].strip())

if not ids:
    print("No IDs found.")
    exit()

print(f"Total IDs loaded: {len(ids)}")

# ========================
# CONNECT TO DB
# ========================

conn = mysql.connector.connect(**DB_CONFIG)
cursor = conn.cursor()

# ========================
# BUILD UPDATE QUERY
# ========================

placeholders = ",".join(["%s"] * len(ids))

query = f"""
UPDATE resources
SET file_status = %s
WHERE org_id = %s
  AND file_status = %s
  AND resource_id IN ({placeholders})
"""

params = ["indexed", 24, "failed"] + ids

cursor.execute(query, params)
conn.commit()

print("Rows updated:", cursor.rowcount)

cursor.close()
conn.close()

print("Done.")