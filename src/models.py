from __future__ import annotations

from dataclasses import dataclass, field
from typing import Optional


@dataclass
class Call:
    id: int
    time: float
    src: int
    target: int
    allocated_elevator_id: Optional[int] = None
    pickup_time: Optional[float] = None
    dropoff_time: Optional[float] = None

    def __post_init__(self) -> None:
        if self.time < 0:
            raise ValueError("call time must be non-negative")
        if self.src == self.target:
            raise ValueError("source and target must differ")


@dataclass
class Elevator:
    id: int
    floor: float
    speed: float
    capacity: int
    open_time: float
    close_time: float
    min_floor: int
    max_floor: int
    start_floor: float = 1.0
    start_time: float = 0.0
    stop_time: float = 3600.0
    passengers: list[Call] = field(default_factory=list)
    assigned_calls: list[Call] = field(default_factory=list)
    stop_queue: list[int] = field(default_factory=list)
    direction: int = 0
    status: str = "idle"
    door_timer: float = 0.0
    weight_load: float = 0.0
    vibration: float = 0.0
    door_obstruction: bool = False

    def __post_init__(self) -> None:
        if self.speed <= 0:
            raise ValueError("speed must be positive")
        if self.capacity <= 0:
            raise ValueError("capacity must be positive")
        if not self.min_floor <= self.floor <= self.max_floor:
            raise ValueError("initial floor outside building")
        if self.stop_time < self.start_time:
            raise ValueError("stop_time must not precede start_time")

    @property
    def load(self) -> int:
        return len(self.passengers) + len(self.assigned_calls)

    def available_capacity(self) -> int:
        return max(0, self.capacity - self.load)

    def assign(self, call: Call) -> None:
        if self.load >= self.capacity:
            raise ValueError("elevator is at capacity")
        if call.allocated_elevator_id not in (None, self.id):
            raise ValueError("call is assigned to another elevator")
        call.allocated_elevator_id = self.id
        self.assigned_calls.append(call)
        self.add_stop(call.src)

    def add_stop(self, floor: int) -> None:
        floor = int(floor)
        if not self.min_floor <= floor <= self.max_floor:
            raise ValueError("stop outside building")
        if floor not in self.stop_queue:
            self.stop_queue.append(floor)

    def get_eta(self, target_floor: int) -> float:
        travel = abs(float(target_floor) - self.floor) / self.speed
        door_cost = len(self.stop_queue) * (self.open_time + self.close_time)
        return travel + door_cost

    def sensor_snapshot(self) -> dict:
        """Return the telemetry consumed by monitoring/remote diagnostic layers."""
        return {
            "position": self.floor,
            "speed": 0.0 if self.status != "moving" else self.speed,
            "weight_load": self.weight_load,
            "vibration": self.vibration,
            "door_obstruction": self.door_obstruction,
        }

    def step(self, dt: float, now: float) -> list[int]:
        """Advance one interval and return floors stopped at."""
        if dt < 0:
            raise ValueError("dt must be non-negative")
        stopped: list[int] = []
        if self.status == "doors":
            self.door_timer -= dt
            if self.door_timer <= 0:
                self.status = "idle"
                self.door_timer = 0.0
            return stopped

        if not self.stop_queue:
            self.direction = 0
            self.status = "idle"
            return stopped

        target = self.stop_queue[0]
        delta = float(target) - self.floor
        if abs(delta) <= 1e-9:
            stopped.append(target)
            self.stop_queue.pop(0)
            self._service_floor(target, now)
            self.status = "doors"
            self.door_timer = self.open_time + self.close_time
            self.direction = 0
            return stopped

        self.direction = 1 if delta > 0 else -1
        self.status = "moving"
        distance = self.speed * dt
        if abs(delta) <= distance:
            self.floor = float(target)
            stopped.append(target)
            self.stop_queue.pop(0)
            self._service_floor(target, now)
            self.status = "doors"
            self.door_timer = self.open_time + self.close_time
            self.direction = 0
        else:
            self.floor += self.direction * distance
        return stopped

    def _service_floor(self, floor: int, now: float) -> None:
        picked = [call for call in self.assigned_calls if call.src == floor]
        for call in picked:
            self.assigned_calls.remove(call)
            self.passengers.append(call)
            call.pickup_time = now
            if call.target != floor:
                self.add_stop(call.target)

        dropped = [call for call in self.passengers if call.target == floor]
        for call in dropped:
            self.passengers.remove(call)
            call.dropoff_time = now


@dataclass
class Building:
    min_floor: int
    max_floor: int
    elevators: list[Elevator]

    def __post_init__(self) -> None:
        if self.min_floor >= self.max_floor:
            raise ValueError("invalid floor range")
        ids = [e.id for e in self.elevators]
        if len(ids) != len(set(ids)):
            raise ValueError("elevator ids must be unique")

    def elevator(self, elevator_id: int) -> Elevator:
        for elevator in self.elevators:
            if elevator.id == elevator_id:
                return elevator
        raise KeyError(f"unknown elevator id {elevator_id}")
