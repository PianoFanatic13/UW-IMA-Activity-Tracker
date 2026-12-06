"""Poll the IMA live facility counts and append new readings to data/counts.csv.

Only rows whose LastUpdatedDateAndTime is new for that location are written,
so running this every few minutes doesn't create duplicates.
"""
import csv
import json
import os
import urllib.request
from datetime import datetime, timezone

API = ("https://goboardapi.azurewebsites.net/api/FacilityCount/GetCountsByAccount"
       "?AccountAPIKey=6ac4de4c-f493-4637-9087-0b3f633ac7ec")
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data", "counts.csv")
FIELDS = ["fetched_utc", "updated_local", "location_id", "location", "count",
          "capacity", "is_closed"]


def seen_keys():
    if not os.path.exists(OUT):
        return set()
    with open(OUT, newline="", encoding="utf-8") as f:
        return {(r["location_id"], r["updated_local"]) for r in csv.DictReader(f)}


def main():
    req = urllib.request.Request(API, headers={"User-Agent": "rec-capacity-tracker"})
    with urllib.request.urlopen(req, timeout=30) as resp:
        data = json.load(resp)

    now = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    seen = seen_keys()
    new_rows = []
    for loc in data:
        key = (str(loc["LocationId"]), loc["LastUpdatedDateAndTime"])
        if key in seen:
            continue
        new_rows.append({
            "fetched_utc": now,
            "updated_local": loc["LastUpdatedDateAndTime"],
            "location_id": loc["LocationId"],
            "location": loc["LocationName"],
            "count": loc["LastCount"],
            "capacity": loc["TotalCapacity"],
            "is_closed": loc["IsClosed"],
        })

    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    write_header = not os.path.exists(OUT)
    with open(OUT, "a", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=FIELDS)
        if write_header:
            w.writeheader()
        w.writerows(new_rows)
    print(f"{len(new_rows)} new rows ({len(data)} locations)")


if __name__ == "__main__":
    main()
