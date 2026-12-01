"""A deterministic neighborhood commute and road-queue simulation."""

from collections import Counter, deque
from dataclasses import dataclass, field
from heapq import heappop, heappush
from random import Random


DAY = 48
WIDTH, HEIGHT = 13, 11
ROADS = frozenset(
    (x, y) for x in range(WIDTH) for y in range(HEIGHT)
    if x in (2, 6, 10) or y in (2, 5, 8)
)
NEIGHBORS = {
    (x, y): tuple(point for point in ((x-1, y), (x+1, y), (x, y-1), (x, y+1))
                  if point in ROADS)
    for x, y in ROADS
}
HOMES = ((1, 1), (1, 4), (1, 7), (3, 9), (5, 9), (7, 9))
WORKPLACES = ((5, 1), (7, 1), (9, 1), (11, 3), (11, 6), (11, 9))
CURBS = {(x, y): (min((2, 6, 10), key=lambda street: abs(street - x)), y)
         for x, y in (*HOMES, *WORKPLACES)}
MAP = tuple("".join(
    "H" if (x, y) in HOMES else "W" if (x, y) in WORKPLACES
    else "+" if (x, y) in ROADS else "P" if (x, y) in ((4, 3), (4, 4), (8, 6), (8, 7))
    else "." for x in range(WIDTH)
) for y in range(HEIGHT))


@dataclass(frozen=True)
class Policy:
    households: int = 48
    capacity: int = 2
    stagger: int = 8

    def __post_init__(self):
        for name, value, lower, upper in (
            ("households", self.households, 1, 160),
            ("capacity", self.capacity, 1, 12),
            ("stagger", self.stagger, 1, 20),
        ):
            if type(value) is not int or not lower <= value <= upper:
                raise ValueError(f"{name} must be an integer from {lower} to {upper}")


@dataclass
class Commuter:
    home: tuple
    job: tuple
    departure: int
    due: int
    point: tuple
    phase: str = "home"
    started: int = 0
    route: deque = field(default_factory=deque)


def route_between(start, goal, pressure):
    """Dijkstra search. Crowded street cells add to the travel cost."""
    candidates = [(0, start)]
    costs = {start: 0}
    previous = {}
    while candidates:
        cost, point = heappop(candidates)
        if costs[point] != cost:
            continue
        if point == goal:
            route = deque()
            while point != start:
                route.appendleft(point)
                point = previous[point]
            return route
        for neighbor in NEIGHBORS[point]:
            trial = cost + 1 + pressure.get(neighbor, 0)
            if neighbor not in costs or trial < costs[neighbor]:
                costs[neighbor] = trial
                previous[neighbor] = point
                heappush(candidates, (trial, neighbor))
    raise ValueError("Street network has no route between the selected curbs")


def make_commuters(seed, policy):
    rng = Random(seed)
    commuters = []
    for _ in range(policy.households):
        home = rng.choice(HOMES)
        job = rng.choice([point for point in WORKPLACES if CURBS[point] != CURBS[home]])
        departure = int(rng.random() * policy.stagger)
        commuters.append(Commuter(home, job, departure, 1 + departure, CURBS[home]))
    return commuters


def run(seed, steps=96, policy=Policy()):
    if type(steps) is not int or not 1 <= steps <= 240:
        raise ValueError("steps must be an integer from 1 to 240")
    commuters = make_commuters(seed, policy)
    balance = 200
    completed = travel_ticks = work_arrivals = 0
    frames = []

    def snapshot(tick, admitted, waiting):
        counts = Counter(person.phase for person in commuters)
        street_load = Counter(person.point for person in commuters if person.route)
        frames.append({
            "tick": tick, "on_road": counts["outbound"] + counts["return"],
            "at_work": counts["work"], "at_home": counts["home"],
            "moved": sum(admitted.values()), "queued": sum(waiting.values()),
            "trips": completed, "work_arrivals": work_arrivals,
            "travel_ticks": travel_ticks, "budget": balance,
            "traffic": [[*point, count, waiting[point]] for point, count in sorted(street_load.items())],
        })

    snapshot(0, Counter(), Counter())
    for tick in range(1, steps + 1):
        pressure = Counter(person.point for person in commuters if person.route)
        for person in commuters:
            if person.route or tick < person.due:
                continue
            outbound = person.phase == "home"
            target = CURBS[person.job if outbound else person.home]
            person.route = route_between(person.point, target, pressure)
            person.phase = "outbound" if outbound else "return"
            person.started = tick
        admitted, waiting = Counter(), Counter()
        for person in sorted(commuters, key=lambda item: item.started):
            if not person.route:
                continue
            next_point = person.route[0]
            if admitted[next_point] >= policy.capacity:
                waiting[person.point] += 1
                continue
            admitted[next_point] += 1
            person.point = person.route.popleft()
            if person.route:
                continue
            completed += 1
            travel_ticks += tick - person.started + 1
            if person.phase == "outbound":
                person.phase = "work"
                person.due = max(tick + 3, tick // DAY * DAY + DAY // 2 + person.departure)
                balance += 4
                work_arrivals += 1
            else:
                person.phase = "home"
                person.due = (tick // DAY + 1) * DAY + 1 + person.departure
        if tick % DAY == 0:
            balance -= 6 * policy.capacity
        snapshot(tick, admitted, waiting)

    return {
        "seed": seed, "steps": steps, "day_length": DAY, "map": MAP,
        "policy": {"households": policy.households, "capacity": policy.capacity, "stagger": policy.stagger},
        "buildings": [
            {"x": x, "y": y, "curb": CURBS[x, y], "assigned": sum(
                (person.home if (x, y) in HOMES else person.job) == (x, y) for person in commuters
            )} for x, y in (*HOMES, *WORKPLACES)
        ],
        "frames": frames,
    }


def summary(result):
    frames = result["frames"]
    end = frames[-1]
    return {
        "trips": end["trips"], "peak_queue": max(frame["queued"] for frame in frames),
        "average_trip_ticks": round(end["travel_ticks"] / end["trips"], 2) if end["trips"] else None,
        "budget": end["budget"],
    }
