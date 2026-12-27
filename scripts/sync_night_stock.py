"""Run from repository root as python -m scripts.sync_night_stock once per minute."""
import httpx
import os
from services import whop_billing as billing


def sync():
    plan = billing.PLANS[billing.NIGHT][0]
    url = billing.API + "/variants/" + plan
    headers = {"Authorization": "Bearer " + os.environ["SXF_WHOP_API_KEY"],
               "Api-Version-Date": billing.VERSION}
    with httpx.Client(headers=headers, timeout=8) as client:
        current = client.get(url).raise_for_status().json()
        if current["id"] != plan or current["account"]["id"] != billing.ACCOUNT:
            raise RuntimeError("Night Pass identity mismatch")
        opened = (billing.night_enabled() and billing.night_window()
                  and current["currency"] == "eur" and current["billing_period"] == 3
                  and current["renewal_price"] == 3.99 and current["billing_type"] == "renewal"
                  and current["product"]["id"] == billing.PLANS[billing.NIGHT][1]
                  and current["visibility"] == "hidden")
        target = {"unlimited_stock": True} if opened else {"unlimited_stock": False, "stock": 0}
        if any(current.get(k) != v for k, v in target.items()):
            updated = client.patch(url, json=target).raise_for_status().json()
            if any(updated.get(k) != v for k, v in target.items()):
                raise RuntimeError("Night Pass stock not confirmed")


if __name__ == "__main__":
    sync()
