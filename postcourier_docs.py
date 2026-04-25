import csv

# File paths
all_ids_file = "all_postcourier_ids.csv"
docs_file = "postcourier_doc_ids.csv"
output_file = "postcourier_full_status.csv"

# Step 1: Read the 1000 "true" IDs into a set
done_ids = set()

with open(docs_file, mode="r", newline="", encoding="utf-8") as f:
    reader = csv.DictReader(f)
    for row in reader:
        done_ids.add(row["resource_id"].strip())

# Step 2: Read all 3008 IDs and write output with true/false
with open(all_ids_file, mode="r", newline="", encoding="utf-8") as f_in, \
     open(output_file, mode="w", newline="", encoding="utf-8") as f_out:

    reader = csv.DictReader(f_in)
    fieldnames = ["resource_id", "done"]
    writer = csv.DictWriter(f_out, fieldnames=fieldnames)

    writer.writeheader()

    for row in reader:
        resource_id = row["resource_id"].strip()
        is_done = resource_id in done_ids
        writer.writerow({
            "resource_id": resource_id,
            "done": str(is_done).lower()  # writes true/false
        })

print("Output file created:", output_file)
