"""Audit direct ferry travel times for a regular Saturday timetable."""

import argparse
from bisect import bisect_left
from datetime import time
import json
from math import ceil
from pathlib import Path
from statistics import median
import tomllib


def clock_minutes(value):
    clock = time.fromisoformat(value)
    if clock.second or clock.microsecond or clock.tzinfo is not None:
        raise ValueError("use a minute-resolution local time")
    return clock.hour * 60 + clock.minute


def departures(service):
    if "departures" in service:
        times = [clock_minutes(value) for value in service["departures"]]
    else:
        first = clock_minutes(service["first_departure"])
        last = clock_minutes(service["last_departure"])
        step = service["headway_minutes"]
        if step <= 0 or first > last or (last - first) % step:
            raise ValueError("invalid terminal departure interval")
        times = list(range(first, last + 1, step))
    if not times or times != sorted(set(times)):
        raise ValueError("departures must be unique and in time order")
    return times


def next_departure(times, ready_at, boarding_minutes=0):
    index = bisect_left(times, ready_at + boarding_minutes)
    return times[index] if index < len(times) else None


def audit(settings):
    start = clock_minutes(settings["ready_from"])
    end = clock_minutes(settings["ready_until"])
    ready_times = range(start, end, settings["sample_step_minutes"])
    if not ready_times:
        raise ValueError("expected a nonempty morning readiness window")
    rows = []
    for service in settings["service"]:
        times = departures(service)
        crossing = service["published_upper_crossing_minutes"]
        for buffer in settings["boarding_buffer_minutes"]:
            if buffer < 0:
                raise ValueError("boarding buffer must be nonnegative")
            waits = []
            for ready_at in ready_times:
                depart_at = next_departure(times, ready_at, buffer)
                if depart_at is None:
                    raise ValueError(f"schedule does not cover the readiness window for {service['id']}")
                waits.append(depart_at - ready_at)
            elapsed = sorted(wait + crossing for wait in waits)
            rows.append({
                "service_id": service["id"], "origin": service["origin"],
                "destination": service["destination"], "source": service["source"],
                "boarding_buffer_minutes": buffer, "sample_count": len(ready_times),
                "wait_min_minutes": min(waits), "wait_max_minutes": max(waits),
                "wait_median_minutes": median(waits),
                "terminal_to_terminal_median_minutes": median(elapsed),
                "terminal_to_terminal_p90_minutes": elapsed[ceil(0.9 * len(elapsed)) - 1],
                "published_upper_crossing_minutes": crossing,
                "full_fare_centavos_one_way": service["full_fare_centavos"],
                "within_threshold_minutes": {
                    str(t): sum(value <= t for value in elapsed) / len(elapsed)
                    for t in settings["threshold_minutes"]
                },
            })
    return {
        "review_date": settings["review_date"].isoformat(),
        "time_zone": settings["time_zone"],
        "service_pattern": "regular Saturday",
        "ready_window_local": [settings["ready_from"], settings["ready_until"]],
        "scope": "terminal-to-terminal; equal weights for readiness times; published upper crossing duration",
        "services": rows,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=Path("data/derived/ferry-saturday-audit.json"))
    args = parser.parse_args()
    settings = tomllib.loads(Path("config/ferry-saturday.toml").read_text(encoding="utf-8"))
    result = audit(settings)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
