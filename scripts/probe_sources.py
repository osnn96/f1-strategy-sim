"""One-off live probe to verify V-05..V-08 (free OpenF1 & FastF1 schemas).

Run manually via: `make probe` (never invoked by default pytest suite).
"""

from __future__ import annotations

import json

import fastf1
import httpx

OPENF1_BASE = "https://api.openf1.org/v1"


def probe_openf1() -> None:
    print("=== OpenF1 Free Tier Probe (V-05, V-06, V-07) ===")
    with httpx.Client(timeout=15.0) as client:
        for year in (2025, 2026):
            r = client.get(f"{OPENF1_BASE}/sessions", params={"year": year, "session_name": "Race"})
            print(f"sessions year={year}: status={r.status_code}")
            if r.status_code == 200 and r.json():
                sample = r.json()[0]
                session_key = sample.get("session_key")
                print(f"  sample session_key={session_key}, date_start={sample.get('date_start')}")
                rp = client.get(f"{OPENF1_BASE}/pit", params={"session_key": session_key})
                pit_sample = (
                    json.dumps(rp.json()[:1]) if rp.status_code == 200 else rp.text[:120]
                )
                print(f"  pit status={rp.status_code}, sample={pit_sample}")
                ri = client.get(f"{OPENF1_BASE}/intervals", params={"session_key": session_key})
                int_count = len(ri.json()) if ri.status_code == 200 else 0
                print(f"  intervals status={ri.status_code}, count={int_count}")


def probe_fastf1() -> None:
    print("\n=== FastF1 Schema Probe (V-08) ===")
    print(f"fastf1 version={fastf1.__version__}")
    for year in (2025, 2026):
        try:
            sched = fastf1.get_event_schedule(year, include_testing=False)
            print(f"schedule year={year}: rows={len(sched)}")
        except Exception as exc:
            print(f"schedule year={year}: FAILED -> {exc}")


if __name__ == "__main__":
    probe_openf1()
    probe_fastf1()