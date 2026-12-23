# Ex3: End-to-End Smart Elevator System (Destination Dispatch)

This repository implements a Destination Dispatch elevator study: a typed Python simulator, several allocation policies, a Tkinter visualizer, request generator, and ESP32 firmware.

## 1. Formal Problem Definition

Let `F` be `[F_min, F_max]`, `E={e_0,...,e_(k-1)}`, and calls `r_i=(t_i,s_i,d_i)`, with release time, source and destination `d_i != s_i`. Calls arrive online; at time `t_i` only calls with release time `<=t_i` are known.

Decision variable: `a_i in E` for every call `r_i`.

Let `p_i` be pickup time and `q_i` dropoff time. Waiting and total time are `w_i=p_i-t_i` and `T_i=q_i-t_i`.

Primary objective: `minimize sum_i(q_i-t_i)`.

Constraints include exactly one assignment per call; valid source/destination floors; floor boundaries; capacity; pickup before dropoff; and modeled movement/door timing.

This is an online combinatorial routing problem. A policy cannot know future calls and cannot guarantee a global offline optimum.

## 2. High-Level Design

```text
+----------------------+  HTTP/BLE-agnostic interface  +--------------------+
| Python PC simulator  | <----------------------------> | ESP32 DD engine    |
| generator | Tkinter  |       WiFi REST / JSON        | SmartDD / route    |
+----------+-----------+                              +---------+----------+
           |                                                    |
           v                                                    v
+----------------------+       AllocationAlgorithm API  +--------------------+
| models / Building    | <----------------------------> | HTTP /allocate     |
| discrete-time engine |                                | JSON response      |
+----------------------+
```

The PC can use FCFS, SCAN, or SmartDD directly. `ESP32RemoteAlgorithm` sends a snapshot to `/allocate`; if HTTP is unavailable it falls back to local SmartDD.

## 3. Low-Level Design

- `src.models.Call(id,time,src,target,allocated_elevator_id=None,pickup_time=None,dropoff_time=None)`: request dataclass.
- `Elevator(id,floor,speed,capacity,open_time,close_time,min_floor,max_floor)`: state, passengers, assigned calls, stops, `step(dt)`, `assign(call)`, `get_eta(target_floor)`, `load`.
- `Building(min_floor,max_floor,elevators)`: validation and lookup.
- `src.algorithms.AllocationAlgorithm`: `allocate(call,elevators,building)`.
- `FCFSAlgorithm`: earliest estimated pickup ETA subject to capacity.
- `SCANAlgorithm`: sweep-compatible stop selection.
- `SmartDDAlgorithm`: marginal ETA, direction compatibility and stop grouping.
- `ESP32RemoteAlgorithm`: POST snapshot, valid-ID response, SmartDD fallback.
- `src.simulator.Simulator`: discrete-time allocation, call release, stopping, metrics and export.

## 4. Build and Run

Python 3.10+ is recommended.

```powershell
cd C:\Users\Admin\Desktop\studies\programing\Ex3
py -m venv .venv
. .\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
pip install pytest

py generator/generate_requests.py --config config/building.json --scenario morning_rush --count 100 --seed 7 --output data/morning.csv
py -m src.cli --config config/building.json --requests data/morning.csv --algorithm smartdd --output data/morning_smartdd.csv --stop-log data/morning_stops.csv
py -m pytest
py gui/elevator_gui.py --config config/building.json --requests data/morning.csv --algorithm smartdd
```

CLI algorithms: `fcfs`, `scan`, `smartdd`, `esp32`.

## 5. Algorithms

**FCFS:** assigns to the elevator with smallest estimated pickup ETA among those with effective capacity.

**SCAN:** favors an elevator already moving toward the call and compatible with its sweep direction, then ETA.

**SmartDD:** estimates source and marginal route cost, penalizes opposite-direction detours, rewards compatibility/existing stops and chooses lowest cost.

Pending assignments are included in effective load, preventing over-allocation.

## 6. Output

The request exporter writes input-shaped records plus `allocated_elevator_id,pickup_time,dropoff_time`. Stop events are written separately with `elevator_id,time,floor`.

## 7. Conclusion

FCFS is predictable but ignores routes. SCAN reduces reversing in unidirectional traffic but can be poor in mixed streams. SmartDD normally matches or improves baselines in rush scenarios by using marginal ETA and stop grouping. Results depend on traffic, seed, capacity and physical timing.

## 8. ESP32

See [esp32/README.md](esp32/README.md). Firmware is `esp32/src/main.cpp` and PlatformIO configuration is `esp32/platformio.ini`.
