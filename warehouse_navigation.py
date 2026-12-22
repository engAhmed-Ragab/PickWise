"""Discrete warehouse navigation for the optional dashboard.

This model plans routes AFTER the game selects tasks. It doesn't change game
actions, rewards, beliefs or the original experiment data. Coordinates, unit
costs, service dwell and priority are illustrative engineering assumptions.
"""
from dataclasses import dataclass
from heapq import heappop, heappush
from itertools import count

WIDTH, HEIGHT = 13, 10
DOCKS = ((2, 0), (10, 0))
DESTINATIONS = {"A": (1, 8), "B": (11, 8)}
# Each tuple specifies a shelf block: inclusive x0, x1, y0, y1.
SHELVES = ((3, 4, 2, 4), (6, 7, 2, 4), (9, 10, 2, 4),
           (3, 4, 6, 7), (6, 7, 6, 7), (9, 10, 6, 7))
OBSTACLES = frozenset((x, y) for x0, x1, y0, y1 in SHELVES
                      for x in range(x0, x1 + 1) for y in range(y0, y1 + 1))
Cell = tuple[int, int]


def distance(a: Cell, b: Cell) -> int:
    """Manhattan distance for 4-connected grid motion."""
    return abs(a[0] - b[0]) + abs(a[1] - b[1])


def valid(cell: Cell, blocked=OBSTACLES) -> bool:
    x, y = cell
    return 0 <= x < WIDTH and 0 <= y < HEIGHT and cell not in blocked


def neighbors(cell: Cell, blocked=OBSTACLES):
    x, y = cell
    for p in ((x, y + 1), (x + 1, y), (x, y - 1), (x - 1, y)):
        if valid(p, blocked):
            yield p


def astar(start: Cell, end: Cell, blocked=OBSTACLES) -> list[Cell]:
    """Shortest 4-connected obstacle-free path with Manhattan heuristic."""
    if not valid(start, blocked) or not valid(end, blocked):
        raise ValueError("Start or destination is not navigable")
    tie = count()
    heap = [(distance(start, end), next(tie), 0, start)]
    parent = {start: None}
    costs = {start: 0}
    while heap:
        _, _, g, cell = heappop(heap)
        if g != costs[cell]:
            continue
        if cell == end:
            path = []
            while cell is not None:
                path.append(cell)
                cell = parent[cell]
            return path[::-1]
        for nxt in neighbors(cell, blocked):
            if g + 1 < costs.get(nxt, float("inf")):
                costs[nxt] = g + 1
                parent[nxt] = cell
                heappush(heap, (g + 1 + distance(nxt, end), next(tie), g + 1, nxt))
    raise ValueError("No obstacle-free path exists")


def position(path, tick: int) -> Cell:
    """A robot holds its final dock after its planned trip ends."""
    return path[min(tick, len(path)-1)]


def safe_step(previous: Cell, current: Cell, reserved, tick: int) -> bool:
    """Reject both vertex conflicts and opposite-direction edge swaps."""
    if current == position(reserved, tick):
        return False
    return not (previous == position(reserved, tick) and current == position(reserved, tick-1))


def timed_astar(start: Cell, goal: Cell, reserved, blocked) -> list[Cell]:
    """Prioritized space-time A*: reach goal, dwell one tick, return to dock.

    Search state = (cell, time, stage): outbound(0), service(1), return(2).
    R1's planned route (including held final dock) is a reservation table.
    A one-tick wait is allowed on a free cell. This is not a dynamics model.
    """
    initial = (start, 0, 0)
    parent = {initial: None}
    tie = count()

    def h(cell, stage):
        if stage == 0:
            return distance(cell, goal) + 1 + distance(goal, start)
        if stage == 1:
            return 1 + distance(cell, start)
        return distance(cell, start)

    heap = [(h(start, 0), next(tie), initial)]
    horizon = WIDTH * HEIGHT * 4
    while heap:
        _, _, state = heappop(heap)
        cell, tick, stage = state
        if stage == 2 and cell == start:
            path = []
            while state is not None:
                path.append(state[0])
                state = parent[state]
            return path[::-1]
        if tick >= horizon:
            continue
        # Service requires one additional tick at the target; no teleportation.
        options = [cell] if stage == 1 else [*neighbors(cell, blocked), cell]
        for nxt in options:
            if not safe_step(cell, nxt, reserved, tick + 1):
                continue
            next_stage = 1 if stage == 0 and nxt == goal else 2 if stage == 1 else stage
            new_state = (nxt, tick + 1, next_stage)
            if new_state in parent:
                continue
            parent[new_state] = state
            heappush(heap, (tick + 1 + h(nxt, next_stage), next(tie), new_state))
    raise RuntimeError("No collision-free scheduled route within the planning horizon")


@dataclass(frozen=True)
class Route:
    action: str
    cells: tuple[Cell, ...]

    @property
    def finish_tick(self):
        return len(self.cells)-1

    @property
    def arrival_tick(self):
        return self.cells.index(DESTINATIONS[self.action]) if self.action != "W" else None

    @property
    def moves(self):
        return sum(a != b for a, b in zip(self.cells, self.cells[1:]))

    @property
    def wait_ticks(self):
        # One stationary tick at the goal is a service dwell, not a traffic wait.
        return self.finish_tick-self.moves-(self.action != "W")

    def status_at(self, tick):
        if self.action == "W":
            return "Waiting at dock"
        if tick >= self.finish_tick:
            return "Returned to dock"
        if tick == self.arrival_tick:
            return "Reached service cell"
        if tick == self.arrival_tick + 1:
            return "Service dwell"
        if tick > 0 and position(self.cells,tick) == position(self.cells,tick-1):
            return "Scheduled traffic wait"
        return "Outbound" if tick < self.arrival_tick else "Returning"


@dataclass(frozen=True)
class Navigation:
    routes: tuple[Route, Route]

    @property
    def horizon(self):
        return max(r.finish_tick for r in self.routes)


def validate_navigation(result: Navigation) -> None:
    """Check every planned cell, move, target visit, return and joint tick."""
    for rid, route in enumerate(result.routes):
        if route.cells[0] != DOCKS[rid] or route.cells[-1] != DOCKS[rid]:
            raise ValueError("A trip must begin and end at its own dock")
        if route.action == "W" and len(route.cells) != 1:
            raise ValueError("Waiting robot must stay at dock")
        if route.action != "W":
            target=DESTINATIONS[route.action]
            if target not in route.cells:
                raise ValueError("Assigned target not visited")
            t=route.arrival_tick
            if route.cells[t+1] != target:
                raise ValueError("Service dwell is missing")
        if any(not valid(c) for c in route.cells):
            raise ValueError("Route enters obstacle or leaves grid")
        if any(distance(a,b)>1 for a,b in zip(route.cells,route.cells[1:])):
            raise ValueError("Route contains a teleport or diagonal move")
    first, second = (r.cells for r in result.routes)
    if first[0] == second[0]:
        raise ValueError("Initial vertex conflict")
    for t in range(1, result.horizon+1):
        if not safe_step(position(second,t-1), position(second,t), first,t):
            raise ValueError(f"Unsafe navigation at tick {t}")


def plan_navigation(x: str, y: str) -> Navigation:
    """Schedule the two existing game actions; R1 has navigation priority."""
    if x not in ("A","B","W") or y not in ("A","B","W"):
        raise ValueError("Actions must be A, B or W")
    if x == "W":
        route1 = Route(x, (DOCKS[0],))
    else:
        out = astar(DOCKS[0], DESTINATIONS[x], OBSTACLES | {DOCKS[1]})
        route1 = Route(x, tuple(out + [out[-1]] + out[-2::-1]))
    if y == "W":
        route2 = Route(y, (DOCKS[1],))
    else:
        path = timed_astar(DOCKS[1], DESTINATIONS[y], route1.cells, OBSTACLES | {DOCKS[0]})
        route2 = Route(y, tuple(path))
    result = Navigation((route1, route2))
    validate_navigation(result)
    return result


def unsafe_ticks(result: Navigation) -> tuple[int, ...]:
    first, second = (r.cells for r in result.routes)
    return tuple(t for t in range(1, result.horizon + 1)
                 if not safe_step(position(second,t-1), position(second,t), first,t))


def independent_conflict_ticks(y: str, result: Navigation) -> tuple[int, ...]:
    """Compare against R2's independent static A* return trip (not a game policy)."""
    if y == "W":
        independent = [DOCKS[1]]
    else:
        outbound = astar(DOCKS[1], DESTINATIONS[y], OBSTACLES | {DOCKS[0]})
        independent = outbound + [outbound[-1]] + outbound[-2::-1]
    first = result.routes[0].cells
    return tuple(t for t in range(1, max(len(first), len(independent)))
                 if not safe_step(position(independent,t-1), position(independent,t), first,t))
