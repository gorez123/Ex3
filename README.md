Ex3: Smart Elevator System (Destination Dispatch)

1. Optimization Problem Definition

The goal of this system is to design an online (real-time) allocation algorithm for a multi-elevator Destination Dispatch (DD) system that minimizes the overall waiting and travel time for all passengers.

1.1 System Model

Building: Consists of floors in the range $[F_{\min}, F_{\max}]$ and a set of $k$ smart elevators:


$$E = \{e_0, e_1, \dots, e_{k-1}\}$$

Elevator Properties: Each elevator $e_j$ is defined by its travel speed, maximum passenger capacity ($C_j$), and door open/close/stop times.

Online Requests: Passengers submit requests in real time as a sequence $R = \{r_1, r_2, \dots, r_n\}$, where each request is a tuple:


$$r_i = (t_i, s_i, d_i)$$

$t_i$: Call timestamp (when the passenger requests the elevator).

$s_i$: Source floor (where the passenger is waiting).

$d_i$: Destination floor ($s_i \neq d_i$).

Note: Because the problem is online, at time $t_i$ the system has no knowledge of future requests ($t > t_i$).

1.2 Decision Variable

Upon receiving a new request $r_i$ at time $t_i$, the allocation engine (running on the ESP32 microcontroller) must immediately assign a single elevator to handle the call:


$$a(r_i) \in E$$

1.3 Objective Function

For each passenger $i$:

Waiting Time: $w_i = t_{\text{pickup}, i} - t_i$

Total System Time: $T_i = t_{\text{dropoff}, i} - t_i$ (from calling the elevator until arriving at the destination floor).

The objective is to minimize the total system time across all requests (or equivalently, the average time per passenger):


$$\min \sum_{i=1}^{n} (t_{\text{dropoff}, i} - t_i)$$

1.4 Constraints

Single Assignment: Each request $r_i$ is assigned to exactly one elevator $e_j \in E$.

Capacity Limit: At any given time $t$, the number of passengers inside elevator $e_j$ must not exceed its maximum capacity $C_j$.

Physical Feasibility: A passenger must be picked up at $s_i$ before being dropped off at $d_i$, and elevators move continuously along their scheduled route according to their physical speed and stop times.