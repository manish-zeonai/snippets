import os
import requests

API_URL = "https://ap.deepprobe.zeonai.com/iafdms-node-api/user/action/folder/create"
API_TOKEN = os.environ["API_TOKEN"]
PARENT_RESOURCE_ID = os.getenv("PARENT_RESOURCE_ID", "812e846e-fb1a-41e5-9dd0-faf560804ded")

headers = {
    "Authorization": f"Bearer {API_TOKEN}",
    "Content-Type": "application/json"
}

months = [
    "12", "11", "10", "09", "08", "07",
    "06", "05", "04", "03", "02", "01"
]

for year in range(2029, 2019, -1):
    # Create year folder
    year_payload = {
        "resourceId": PARENT_RESOURCE_ID,
        "folder_name": str(year)
    }
    year_res = requests.post(API_URL, json=year_payload, headers=headers)
    
    try:
        year_json = year_res.json()
    except Exception:
        print(f"Could not parse response for {year}: {year_res.text}")
        continue

    # Check if folder created successfully
    if str(year_json.get("code")) != "200":
        print(f"Failed to create {year}: {year_res.text}")
        continue

    # Extract new resource_id
    year_resource_id = year_json["data"]["resource_id"]
    print(f"Created year {year} → resource_id: {year_resource_id}")

    # Create month folders inside this year folder
    for month in months:
        month_payload = {
            "resourceId": year_resource_id,
            "folder_name": month
        }
        month_res = requests.post(API_URL, json=month_payload, headers=headers)
        try:
            month_json = month_res.json()
        except Exception:
            print(f"Could not parse response for {year}/{month}: {month_res.text}")
            continue

        if str(month_json.get("code")) == "200":
            print(f"  └─ {month}")
        else:
            print(f"  └─ Failed {month}: {month_res.text}")
