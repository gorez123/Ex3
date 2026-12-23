from __future__ import annotations

import json
from abc import ABC, abstractmethod
from typing import Iterable
from urllib import request

from .models import Building, Call, Elevator


class AllocationAlgorithm(ABC):
    @abstractmethod
    def allocate(self, call: Call, elevators: Iterable[Elevator], building: Building) -> int:
        """Assign call to an elevator and return its id."""


def _with_capacity(elevators: Iterable[Elevator]) -> list[Elevator]:
    return [e for e in elevators if e.available_capacity() > 0]


class FCFSAlgorithm(AllocationAlgorithm):
    def allocate(self, call: Call, elevators: Iterable[Elevator], building: Building) -> int:
        eligible = _with_capacity(elevators)
        if not eligible:
            raise RuntimeError("no elevator has available capacity")
        elevator = min(eligible, key=lambda e: (e.get_eta(call.src), abs(e.floor - call.src), e.id))
        return elevator.id


class SCANAlgorithm(AllocationAlgorithm):
    def allocate(self, call: Call, elevators: Iterable[Elevator], building: Building) -> int:
        eligible = _with_capacity(elevators)
        if not eligible:
            raise RuntimeError("no elevator has available capacity")

        def score(elevator: Elevator) -> tuple[float, float, int]:
            toward = (
                elevator.direction == 1 and call.src >= elevator.floor
                or elevator.direction == -1 and call.src <= elevator.floor
            )
            compatible = toward or elevator.direction == 0
            return (0.0 if compatible else 1.0, eget(elevator, call), elevator.id)

        def eget(elevator: Elevator, call: Call) -> float:
            return elevator.get_eta(call.src)

        return min(eligible, key=lambda e: score(e)).id


class SmartDDAlgorithm(AllocationAlgorithm):
    def allocate(self, call: Call, elevators: Iterable[Elevator], building: Building) -> int:
        eligible = _with_capacity(elevators)
        if not eligible:
            raise RuntimeError("no elevator has available capacity")

        call_direction = 1 if call.target > call.src else -1

        def score(elevator: Elevator) -> tuple[float, float, int]:
            eta = elevator.get_eta(call.src)
            compatible = elevator.direction == 0 or elevator.direction == call_direction
            direction_penalty = 0.0 if compatible else 0.5
            grouped = sum(
                1.0 for floor in elevator.stop_queue
                if abs(floor - call.target) <= 2
            )
            return eta + direction_penalty - 0.1 * grouped, eta, elevator.id

        return min(eligible, key=score).id


class ESP32RemoteAlgorithm(AllocationAlgorithm):
    def __init__(self, base_url: str = "http://192.168.4.1", timeout: float = 1.0,
                 fallback: AllocationAlgorithm | None = None) -> None:
        self.base_url = base_url.rstrip("/")
        self.timeout = timeout
        self.fallback = fallback or SmartDDAlgorithm()

    def allocate(self, call: Call, elevators: Iterable[Elevator], building: Building) -> int:
        elevator_list = list(elevators)
        payload = {
            "call": {"src": call.src, "target": call.target},
            "elevators": [
                {
                    "id": e.id,
                    "floor": e.floor,
                    "direction": e.direction,
                    "capacity": e.capacity,
                    "load": e.load,
                    "stop_queue": e.stop_queue,
                    "sensors": e.sensor_snapshot(),
                }
                for e in elevator_list
            ],
        }
        try:
            req = request.Request(
                self.base_url + "/allocate",
                data=json.dumps(payload).encode("utf-8"),
                headers={"Content-Type": "application/json"},
                method="POST",
            )
            with request.urlopen(req, timeout=self.timeout) as response:
                data = json.loads(response.read().decode("utf-8"))
            elevator_id = int(data["elevator_id"])
            valid = {e.id for e in elevator_list}
            if elevator_id not in valid:
                raise ValueError("ESP32 returned invalid elevator id")
            if building.elevator(elevator_id).available_capacity() <= 0:
                raise ValueError("ESP32 selected full elevator")
            return elevator_id
        except (Exception, KeyboardInterrupt):
            return self.fallback.allocate(call, elevator_list, building)
