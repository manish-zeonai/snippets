"""Look up storages_version rows for every doc_id in an xlsx and dump a CSV.

Usage:
    ./myenv/bin/python version_ids.py [--dry-run]

Fill in DB_CONFIG below before running.

Input : merged_null_version_id.xlsx  (sheet with a "doc_id" column)
Output: doc_version_ids.csv
"""

import csv
import sys
from datetime import datetime

import openpyxl
import mysql.connector

# ========================
# CONFIG
# ========================

DB_CONFIG = {
    "host": "10.3.208.3",
    "port": 3306,
    "user": "default",
    "password": "dyzrj0rLVqfhJLe6xGATzwdtg0KL7v9c",
    "database": "iaf_dms",
}

XLSX_FILE = "merged_null_version_id.xlsx"
OUTPUT_FILE = "doc_version_ids.csv"
BATCH_SIZE = 500

DRY_RUN = "--dry-run" in sys.argv

# ========================
# READ DOC IDS FROM XLSX
# ========================

wb = openpyxl.load_workbook(XLSX_FILE, read_only=True, data_only=True)
ws = wb.worksheets[0]

rows = ws.iter_rows(values_only=True)
header = [str(c).strip().lower() if c is not None else "" for c in next(rows)]

for col in ("doc_id", "collection", "file_name"):
    if col not in header:
        print(f"Column '{col}' not found in {XLSX_FILE}. Header: {header}")
        sys.exit(1)

i_doc, i_coll, i_name = (header.index(c) for c in ("doc_id", "collection", "file_name"))

docs = []          # ordered, deduped [(doc_id, collection, file_name)]
seen = set()

for row in rows:
    doc_id = str(row[i_doc]).strip() if row[i_doc] else ""
    if not doc_id or doc_id in seen:
        continue
    seen.add(doc_id)
    docs.append((doc_id, row[i_coll], row[i_name]))

wb.close()

if not docs:
    print("No doc_ids found.")
    sys.exit(1)

print(f"Unique doc_ids loaded: {len(docs)}")

if DRY_RUN:
    for d in docs[:5]:
        print(" ", d)
    sys.exit(0)

# ========================
# CONNECT TO DB
# ========================

conn = mysql.connector.connect(**DB_CONFIG)
cursor = conn.cursor(dictionary=True)

resources = {}     # resource_id -> row from resources
versions = {}      # item_id -> list of storages_version rows (ordered by id)

doc_ids = [d[0] for d in docs]

for start in range(0, len(doc_ids), BATCH_SIZE):
    batch = doc_ids[start:start + BATCH_SIZE]
    placeholders = ",".join(["%s"] * len(batch))

    cursor.execute(
        f"""
        SELECT resource_id, name, org_id, resource_type, file_status, deleted,
               created_at, updated_at
        FROM resources
        WHERE resource_id IN ({placeholders})
        """,
        batch,
    )
    for row in cursor.fetchall():
        resources[row["resource_id"]] = row

    cursor.execute(
        f"""
        SELECT id, item_id, version_id, org_id, user_id, restored_from
        FROM storages_version
        WHERE item_id IN ({placeholders})
        ORDER BY item_id, id
        """,
        batch,
    )
    for row in cursor.fetchall():
        versions.setdefault(row["item_id"], []).append(row)

    print(f"  fetched {min(start + BATCH_SIZE, len(doc_ids))}/{len(doc_ids)}")

cursor.close()
conn.close()

# ========================
# WRITE OUTPUT CSV
# ========================

FIELDS = [
    "doc_id",
    "created_at",
    "collection",
    "file_name",
    "resource_name",
    "org_id",
    "updated_at",
    "latest_version_id",
    "version_count",
    "all_version_ids",
    "file_status",
    "deleted",
    "status",
]

counts = {"ok": 0, "no_version_row": 0, "resource_not_found": 0}


def fmt_dt(value):
    """resources.created_at / updated_at -> 'YYYY-MM-DD HH:MM:SS' (blank if NULL)."""
    return value.strftime("%Y-%m-%d %H:%M:%S") if value else ""

out_rows = []      # [(created_at sort key, row dict)]

for doc_id, collection, file_name in docs:
    res = resources.get(doc_id)
    vers = versions.get(doc_id, [])

    if vers:
        status = "ok"
    elif res is None:
        status = "resource_not_found"
    else:
        status = "no_version_row"
    counts[status] += 1

    # storages_version.id is auto-increment, so the last row is the latest version
    latest = vers[-1] if vers else None
    created = res["created_at"] if res else None

    out_rows.append((created or datetime.min, {
        "doc_id": doc_id,
        "created_at": fmt_dt(created),
        "collection": collection,
        "file_name": file_name,
        "resource_name": res["name"] if res else "",
        "org_id": (res["org_id"] if res else None) or (latest["org_id"] if latest else "") or "",
        "updated_at": fmt_dt(res["updated_at"]) if res else "",
        "latest_version_id": latest["version_id"] if latest else "",
        "version_count": len(vers),
        "all_version_ids": "|".join(v["version_id"] for v in vers),
        "file_status": res["file_status"] if res else "",
        "deleted": res["deleted"] if res else "",
        "status": status,
    }))

# newest first; rows with no created_at (missing resource) fall to the bottom
out_rows.sort(key=lambda item: item[0], reverse=True)

with open(OUTPUT_FILE, mode="w", newline="", encoding="utf-8") as f:
    writer = csv.DictWriter(f, fieldnames=FIELDS)
    writer.writeheader()

    for _, row in out_rows:
        writer.writerow(row)

print("CSV written:", OUTPUT_FILE)
print("  with version_id   :", counts["ok"])
print("  no version row    :", counts["no_version_row"])
print("  resource not found:", counts["resource_not_found"])
