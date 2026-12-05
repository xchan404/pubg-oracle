#!/usr/bin/env python3
"""Fetch Azure Retail Prices for the resources used by the bonus.

Usage: python scripts/azure/fetch_prices.py
Writes docs/azure-evidence/step1/retail-prices-<date>.json and prints a compact table.
No authentication required (public API).
"""
import json
import urllib.parse
import urllib.request
from datetime import date
from pathlib import Path

API = "https://prices.azure.com/api/retail/prices"
REGION = "spaincentral"

QUERIES = {
    "vm_b2als_v2": f"serviceName eq 'Virtual Machines' and armRegionName eq '{REGION}' and armSkuName eq 'Standard_B2als_v2'",
    "ssd_managed": f"serviceName eq 'Storage' and armRegionName eq '{REGION}' and productName eq 'Standard SSD Managed Disks'",
    "hdd_managed": f"serviceName eq 'Storage' and armRegionName eq '{REGION}' and productName eq 'Standard HDD Managed Disks'",
    "snapshots": f"serviceName eq 'Storage' and armRegionName eq '{REGION}' and contains(productName, 'Snapshot')",
    "public_ip": f"serviceName eq 'Virtual Network' and armRegionName eq '{REGION}' and contains(productName, 'IP Address')",
    "blob": f"serviceName eq 'Storage' and armRegionName eq '{REGION}' and contains(productName, 'Blob')",
}


def fetch(flt):
    items = []
    url = f"{API}?$filter={urllib.parse.quote(flt)}"
    while url:
        with urllib.request.urlopen(url, timeout=60) as r:
            data = json.load(r)
        items.extend(data.get("Items", []))
        url = data.get("NextPageLink")
    return items


def main():
    out = {"fetch_date_utc": date.today().isoformat(), "region": REGION, "queries": {}}
    for name, flt in QUERIES.items():
        try:
            items = fetch(flt)
        except Exception as e:  # noqa: BLE001
            print(f"{name}: ERROR {e}")
            items = []
        out["queries"][name] = items
        print(f"\n== {name} ({len(items)}) ==")
        for it in items:
            print(" | ".join(str(it.get(k, "")) for k in
                             ("skuName", "productName", "meterName", "retailPrice",
                              "unitOfMeasure", "type", "reservationTerm")))

    path = Path("docs/azure-evidence/step1") / f"retail-prices-{out['fetch_date_utc']}.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(out, indent=2), encoding="utf-8")
    print(f"\nwrote {path}")


if __name__ == "__main__":
    main()
