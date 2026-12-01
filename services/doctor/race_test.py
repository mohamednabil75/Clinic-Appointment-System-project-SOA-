"""
Race-condition test: 10 patients press "Book" on the same slot at the same moment.
Expected result: exactly one 200 and nine 409.
Usage (service must be running):  python race_test.py 5
"""
import sys
import urllib.request
import urllib.error
from concurrent.futures import ThreadPoolExecutor

import config

SLOT_ID = int(sys.argv[1]) if len(sys.argv) > 1 else 5
URL = f"http://localhost:{config.PORT}/api/slots/{SLOT_ID}/reserve"


def reserve(_):
    req = urllib.request.Request(URL, method="PUT")
    try:
        with urllib.request.urlopen(req, timeout=5) as resp:
            return resp.status
    except urllib.error.HTTPError as e:
        return e.code


with ThreadPoolExecutor(max_workers=10) as pool:
    results = list(pool.map(reserve, range(10)))

print("Results:", results)
print("200 (booked):", results.count(200), "| 409 (already booked):", results.count(409))
print(f"Release it again with: PUT {URL.replace('reserve', 'release')}")
