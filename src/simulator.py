from __future__ import annotations

import csv
import json
from pathlib import Path
from dataclasses import dataclass
from typing import Iterable

from .algorithms import AllocationAlgorithm
from .models import Building, Call


@dataclass
class StopLogEntry:
    elevator_id: int
    time: float
    floor: int


class Simulator:
    def __init__(self, requests: Iterable[Call], building: Building,
                 algorithm: AllocationAlgorithm, dt: float = 0.5,
                 horizon: float = 3600.0) -> None:
        self.requests = list(requests)
        self.building = building
        self.algorithm = algorithm
        self.dt = dt
        self.horizon = horizon
        self.time = 0.0
        self.stop_log: list[StopLogEntry] = []
        self.history: list[dict] = []

    def run(self) -> dict:
        pending = {call.id: call for call in self.requests if call.allocated_elevator_id is None}
        while self.time <= self.horizon:
            due = [
                call for call in pending.values()
                if call.time <= self.time and call.allocated_elevator_id is None
            ]
            due.sort(key=lambda c: c.time)
            for call in due:
                try:
                    elevator_id = self.algorithm.allocate(call, self.building.elevators, self.building)
                    elevator = self.building.elevator(elevator_id)
                    if elevator.available_capacity() > 0:
                        elevator.assign(call)
                        pending.pop(call.id, None)
                except RuntimeError:
                    continue

            for elevator in self.building.elevators:
                stopped = elevator.step(self.dt, self.time)
                for floor in stopped:
                    self.stop_log.append(StopLogEntry(elevator.id, self.time, floor))

            if int(self.time / self.dt) % 2 == 0:
                self.history.append(self.snapshot())
            if all(call.dropoff_time is not None for call in self.requests) and self.time >= max(
                c.time for c in self.requests
            ):
                break
            self.time += self.dt
        return self.metrics()

    def snapshot(self) -> dict:
        return {
            "time": self.time,
            "elevators": [
                {
                    "id": e.id,
                    "floor": e.floor,
                    "status": e.status,
                    "direction": e.direction,
                    "passengers": len(e.passengers),
                    "destinations": [c.target for c in e.passengers],
                    "assigned": [c.id for c in e.assigned_calls],
                }
                for e in self.building.elevators
            ],
        }

    def metrics(self) -> dict:
        completed = [c for c in self.requests if c.dropoff_time is not None]
        wait = [c.pickup_time - c.time for c in completed if c.pickup_time is not None]
        total = [c.dropoff_time - c.time for c in completed if c.dropoff_time is not None]
        return {
            "completed_calls": len(completed),
            "total_calls": len(self.requests),
            "avg_wait_time": sum(wait) / len(wait) if wait else 0.0,
            "avg_total_time": sum(total) / len(total) if total else 0.0,
        }

    def export_requests(self, path: str) -> None:
        path = Path(path)
        rows = [
            {
                "time": call.time,
                "src": call.src,
                "target": call.target,
                "allocated_elevator_id": call.allocated_elevator_id,
            }
            for call in sorted(self.requests, key=lambda c: c.time)
        ]
        if path.suffix.lower() == ".json":
            with open(path, "w", encoding="utf-8") as handle:
                json.dump(rows, handle, indent=2)
            return
        with open(path, "w", newline="", encoding="utf-8") as handle:
            writer = csv.DictWriter(handle, fieldnames=["time", "src", "target", "allocated_elevator_id"])
            writer.writeheader()
            writer.writerows(rows)

    def export_stop_log(self, path: str) -> None:
        path = Path(path)
        rows = [
            {"elevator_id": entry.elevator_id, "time": entry.time, "floor": entry.floor}
            for entry in self.stop_log
        ]
        if path.suffix.lower() == ".json":
            with open(path, "w", encoding="utf-8") as handle:
                json.dump(rows, handle, indent=2)
            return
        with open(path, "w", newline="", encoding="utf-8") as handle:
            writer = csv.DictWriter(handle, fieldnames=["elevator_id", "time", "floor"])
            writer.writeheader()
            writer.writerows(rows)
