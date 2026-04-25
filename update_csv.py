import csv
import os

file_path = "/home/localadmin/Downloads/postcourier_doc_ids.csv"
temp_file = "postcourier_doc_ids_temp.csv"

with open(file_path, "r", newline="", encoding="utf-8") as infile, \
     open(temp_file, "w", newline="", encoding="utf-8") as outfile:

    reader = csv.reader(infile)
    writer = csv.writer(outfile)

    header = next(reader)
    writer.writerow(header)

    done_index = header.index("done")

    for i, row in enumerate(reader):
        if i >= 354:   # after 354th row
            row[done_index] = "false"  # or "False" if needed
        writer.writerow(row)

# Replace original file
os.replace(temp_file, file_path)

print("File updated successfully.")