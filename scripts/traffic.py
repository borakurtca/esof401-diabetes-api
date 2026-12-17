"""Generate demo traffic: normal predictions, invalid inputs, errors and slow requests.

Uses only the Python standard library, so it works on Windows, macOS and Linux.
    python scripts/traffic.py                 # 200 requests against localhost:8000
    python scripts/traffic.py --count 500 --url http://localhost:8000
"""
import argparse
import json
import random
import time
import urllib.error
import urllib.request


def call(method: str, url: str, body: dict | None = None) -> int:
    data = json.dumps(body).encode() if body is not None else None
    req = urllib.request.Request(url, data=data, method=method,
                                 headers={"Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=10) as r:
            return r.status
    except urllib.error.HTTPError as e:
        return e.code
    except urllib.error.URLError as e:
        print("connection failed:", e.reason)
        return 0


def random_patient() -> dict:
    return {
        "pregnancies": random.randint(0, 10),
        "glucose": round(random.uniform(70, 199), 1),
        "blood_pressure": round(random.uniform(55, 100), 1),
        "skin_thickness": random.choice([0, round(random.uniform(10, 50), 1)]),
        "insulin": random.choice([0, round(random.uniform(15, 300), 1)]),
        "bmi": round(random.uniform(18, 48), 1),
        "diabetes_pedigree": round(random.uniform(0.08, 2.0), 3),
        "age": random.randint(21, 80),
    }


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--url", default="http://localhost:8000")
    ap.add_argument("--count", type=int, default=200)
    args = ap.parse_args()

    stats: dict[int, int] = {}
    for i in range(args.count):
        r = random.random()
        if r < 0.75:                       # 75% normal predictions
            code = call("POST", f"{args.url}/predict", random_patient())
        elif r < 0.83:                     # 8% invalid input -> 422 + WARNING log
            bad = random_patient()
            bad["glucose"] = -10
            code = call("POST", f"{args.url}/predict", bad)
        elif r < 0.88:                     # 5% very high glucose -> WARNING log
            p = random_patient()
            p["glucose"] = 240
            code = call("POST", f"{args.url}/predict", p)
        elif r < 0.93:                     # 5% simulated server error -> 500 + ERROR log
            code = call("GET", f"{args.url}/simulate/error")
        elif r < 0.95:                     # 2% slow request (1-2.5 s)
            code = call("GET", f"{args.url}/simulate/slow")
        else:                              # health / model-info / 404
            code = call("GET", f"{args.url}{random.choice(['/health', '/model-info', '/does-not-exist'])}")
        stats[code] = stats.get(code, 0) + 1
        if (i + 1) % 50 == 0:
            print(f"{i + 1}/{args.count} requests sent - status counts: {dict(sorted(stats.items()))}")
        time.sleep(random.uniform(0.05, 0.3))

    print("done:", dict(sorted(stats.items())))


if __name__ == "__main__":
    main()
