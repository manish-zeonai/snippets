import csv

file_a = "failed_final090326.csv"          # contains only resource_id
file_b = "postcourier_final.csv"         # contains resource_id,done
output_file = "docs_intersection.csv"

# Step 1: Read resource_ids from File A into a set
ids_a = set()

with open(file_a, mode="r", newline="", encoding="utf-8") as f:
    reader = csv.reader(f)
    header = next(reader, None)  # skip header if present

    for row in reader:
        if row:
            ids_a.add(row[0].strip())

# Step 2: Find intersection with File B
intersection_ids = []

with open(file_b, mode="r", newline="", encoding="utf-8") as f:
    reader = csv.DictReader(f)

    for row in reader:
        resource_id = row["resource_id"].strip()
        if resource_id in ids_a:
            intersection_ids.append(resource_id)

# Step 3: Write output CSV
with open(output_file, mode="w", newline="", encoding="utf-8") as f:
    writer = csv.writer(f)
    writer.writerow(["resource_id"])  # header

    for resource_id in intersection_ids:
        writer.writerow([resource_id])

print("Intersection file created:", output_file)
print("Total matched:", len(intersection_ids))