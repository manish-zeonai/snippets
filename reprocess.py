import csv
import os
import requests
from pathlib import Path

CSV_FILE = "./reprocess090326.csv"
BATCH_SIZE = 10

API_URL_TEMPLATE = (
    "https://www.ap.deepprobe.zeonai.com/iafdms-node-api/"
    "documents/postcourier/{doc_id}/reprocess"
)

HEADERS = {
    "Authorization": f"Bearer {os.environ['API_TOKEN']}"
}

def call_api(doc_id: str) -> bool:
    url = API_URL_TEMPLATE.format(doc_id=doc_id)
    try:
        response = requests.get(url, headers=HEADERS, timeout=10)
        return response.status_code == 200
    except requests.RequestException:
        return False

def process_batch():
    rows = []

    # read CSV
    with open(CSV_FILE, newline="", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        for row in reader:
            # add done column if missing
            if "done" not in row or row["done"] == "":
                row["done"] = "false"
            rows.append(row)

    # pick next 100 not done
    pending = [r for r in rows if r["done"].lower() != "true"][:BATCH_SIZE]

    if not pending:
        print("No pending document IDs left")
        return

    print(f"Processing {len(pending)} documents")

    success_ids = set()

    for row in pending:
        doc_id = row["resource_id"]
        if call_api(doc_id):
            success_ids.add(doc_id)
            print(f"SUCCESS: {doc_id}")
        else:
            print(f"FAILED : {doc_id}")

    # update status only for successful ones
    for row in rows:
        if row["resource_id"] in success_ids:
            row["done"] = "true"

    # atomic write
    tmp_file = Path(CSV_FILE + ".tmp")
    with open(tmp_file, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=["resource_id", "done"])
        writer.writeheader()
        writer.writerows(rows)

    tmp_file.replace(CSV_FILE)
    print("Batch finished, CSV updated")

if __name__ == "__main__":
    process_batch()
