from __future__ import annotations

import argparse
import csv
import json
import random
from pathlib import Path


def generate(config_path: str, scenario: str, count: int, seed: int) -> list[tuple[float, int, int]]:
    with open(config_path, "r", encoding="utf-8") as handle:
        config = json.load(handle)
    low, high = int(config["min_floor"]), int(config["max_floor"])
    rng = random.Random(seed)
    requests: list[tuple[float, int, int]] = []
    lobby = low

    if scenario == "normal":
        start, span = 0.0, 1800.0
        for i in range(count):
            time = rng.uniform(start, span)
            if rng.random() < 0.5:
                src = rng.randint(low + 1, high)
                target = lobby
            else:
                src = lobby
                target = rng.randint(low + 1, high)
            requests.append((time, src, target))
    elif scenario == "morning_rush":
        for i in range(count):
            time = rng.gauss(600.0, 220.0)
            time = max(0.0, min(1200.0, time))
            target = rng.randint(low + 1, high)
            requests.append((time, lobby, target))
    elif scenario == "evening_rush":
        for i in range(count):
            time = rng.gauss(2400.0, 220.0)
            time = max(1800.0, min(3000.0, time))
            src = rng.randint(low + 1, high)
            requests.append((time, src, lobby))
    else:
        raise ValueError("scenario must be normal, morning_rush, or evening_rush")

    requests.sort()
    return requests


def main() -> None:
    parser = argparse.ArgumentParser(description="Generate destination-dispatch requests")
    parser.add_argument("--config", default="config/building.json")
    parser.add_argument("--scenario", choices=["normal", "morning_rush", "evening_rush"],
                        default="normal")
    parser.add_argument("--count", type=int, default=100)
    parser.add_argument("--seed", type=int, default=1)
    parser.add_argument("--output", default="data/requests.csv")
    parser.add_argument("--format", choices=["csv", "json"], help="output format (inferred from --output when omitted)")
    args = parser.parse_args()
    requests = generate(args.config, args.scenario, args.count, args.seed)
    Path(args.output).parent.mkdir(parents=True, exist_ok=True)
    output_format = args.format or ("json" if Path(args.output).suffix.lower() == ".json" else "csv")
    if output_format == "json":
        with open(args.output, "w", encoding="utf-8") as handle:
            json.dump([{"time": time, "src": src, "target": target}
                       for time, src, target in requests], handle, indent=2)
    else:
        with open(args.output, "w", newline="", encoding="utf-8") as handle:
            writer = csv.writer(handle)
            writer.writerow(["time", "src", "target"])
            writer.writerows(requests)


if __name__ == "__main__":
    main()
