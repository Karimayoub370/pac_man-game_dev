import random
import heapq
from collections import deque
from typing import List, Tuple, Set, Optional

# Wall bits
N, E, S, W = 1, 2, 4, 8
NORTH, EAST, SOUTH, WEST = N, E, S, W
ALL = 15

# Directions
DIRS = [
    ("N", -1, 0, N, S),
    ("E", 0, 1, E, W),
    ("S", 1, 0, S, N),
    ("W", 0, -1, W, E),
]

ALGO = ("dfs", "bfs", "dijkstra")

MAX_WIDTH = 1000
MAX_HEIGHT = 1000


class MazeGenerator:
    """Generate maze with different algorithms (DFS, BFS, Dijkstra)."""

    def __init__(
        self,
        width: int,
        height: int,
        entry: Tuple[int, int] = (0, 0),
        exit_coord: Tuple[int, int] = (0, 0),
        seed: Optional[int] = None,
        perfect: bool = True,
        algorithm: str = "dfs",
    ) -> None:
        self.width = width
        self.height = height
        self.entry = entry
        self.exit_coord = exit_coord
        self.seed = seed if seed is not None else random.randint(0, 2**32 - 1)
        self.perfect = perfect
        self.algorithm = algorithm

        self.grid: List[List[int]] = []
        self.solution: Optional[str] = None
        self.pattern_cells: List[Tuple[int, int]] = []
        self.has_pattern = False
        self.steps: List[Tuple[int, int, int, int]] = []

        self._validate()

    def _validate(self) -> None:
        """Check inputs."""
        if self.width < 3 or self.height < 3:
            raise ValueError("Size must be >= 3")

        if self.width > MAX_WIDTH or self.height > MAX_HEIGHT:
            max_allowed = f"{MAX_WIDTH}x{MAX_HEIGHT}"
            raise ValueError(f"Size too large. Maximum: {max_allowed}")

        er, ec = self.entry
        xr, xc = self.exit_coord

        if not (0 <= er < self.height and 0 <= ec < self.width):
            raise ValueError("Entry out of bounds")
        if not (0 <= xr < self.height and 0 <= xc < self.width):
            raise ValueError("Exit out of bounds")
        if self.entry == self.exit_coord:
            raise ValueError("Entry and exit must be different")
        if self.algorithm not in ALGO:
            raise ValueError(f"Algorithm must be: {ALGO}")

        # Check if entry/exit would be on 42 pattern area
        from mazegen.pattern42 import (
            pattern_fits,
            get_pattern_origin,
            get_pattern_cells,
        )

        if pattern_fits(self.width, self.height):
            pr, pc = get_pattern_origin(self.width, self.height)
            pattern_set = set(get_pattern_cells(pr, pc))
            if self.entry in pattern_set:
                msg = f"Entry {self.entry} cannot be on the 42 pattern"
                raise ValueError(msg)
            if self.exit_coord in pattern_set:
                msg = f"Exit {self.exit_coord} cannot be on the 42 pattern"
                raise ValueError(msg)

    def generate(self) -> None:
        """Generate the maze."""
        rng = random.Random(self.seed)
        import time
        # Init grid
        self.grid = [[ALL] * self.width for _ in range(self.height)]
        self.steps = []

        # Add 42 pattern
        self._add_pattern()
        closed = set(self.pattern_cells)
        if not closed:
            print("[Warning] the 42 logo will not be showed cuz of the size")
            time.sleep(2)
        # Generate
        if self.algorithm == "dfs":
            self._gen_dfs(rng, closed)
        elif self.algorithm == "bfs":
            self._gen_bfs(rng, closed)
        else:
            self._gen_dijkstra(rng, closed)

        # Extra passages
        if not self.perfect:
            self._add_loops(rng, closed)

        # Solve
        from mazegen.solver import solve_bfs

        path = solve_bfs(self.grid, self.entry, self.exit_coord)
        self.solution = path if path else ""

    def _add_pattern(self) -> None:
        """Add 42 pattern."""
        from mazegen.pattern42 import (
            pattern_fits,
            get_pattern_origin,
            get_pattern_cells,
        )

        if not pattern_fits(self.width, self.height):
            return

        r, c = get_pattern_origin(self.width, self.height)
        cells = get_pattern_cells(r, c)

        valid: List[Tuple[int, int]] = []
        for cr, cc in cells:
            if 0 <= cr < self.height and 0 <= cc < self.width:
                if (cr, cc) != self.entry and (cr, cc) != self.exit_coord:
                    valid.append((cr, cc))
                    self.grid[cr][cc] = ALL

        self.pattern_cells = valid
        self.has_pattern = len(valid) > 0

    def _carve(
        self, r1: int, c1: int, r2: int, c2: int, wf: int, wt: int
    ) -> None:
        """Remove wall between cells."""
        self.grid[r1][c1] &= ~wf
        self.grid[r2][c2] &= ~wt
        self.steps.append((r1, c1, r2, c2))

    def _neighbors(
        self, r: int, c: int, closed: Set[Tuple[int, int]]
    ) -> List[Tuple[int, int, int, int]]:
        """Get valid neighbors."""
        result: List[Tuple[int, int, int, int]] = []
        for _, dr, dc, wf, wt in DIRS:
            nr, nc = r + dr, c + dc
            if 0 <= nr < self.height and 0 <= nc < self.width:
                if (nr, nc) not in closed:
                    result.append((nr, nc, wf, wt))
        return result

    def _gen_dfs(
        self, rng: random.Random, closed: Set[Tuple[int, int]]
    ) -> None:
        """DFS maze generation."""
        visited: Set[Tuple[int, int]] = set(closed)
        visited.add(self.entry)
        stack: List[Tuple[int, int]] = [self.entry]

        while stack:
            r, c = stack[-1]
            neighbors = [
                n for n in self._neighbors(r, c, closed)
                if (n[0], n[1]) not in visited
            ]

            if neighbors:
                nr, nc, wf, wt = rng.choice(neighbors)
                self._carve(r, c, nr, nc, wf, wt)
                visited.add((nr, nc))
                stack.append((nr, nc))
            else:
                stack.pop()

        self._connect_rest(rng, closed)

    def _gen_bfs(
        self, rng: random.Random, closed: Set[Tuple[int, int]]
    ) -> None:
        """BFS maze generation."""
        visited: Set[Tuple[int, int]] = set(closed)
        visited.add(self.entry)
        queue: deque[Tuple[int, int]] = deque([self.entry])

        while queue:
            r, c = queue.popleft()
            neighbors = [
                n for n in self._neighbors(r, c, closed)
                if (n[0], n[1]) not in visited
            ]

            if neighbors:
                rng.shuffle(neighbors)
                for nr, nc, wf, wt in neighbors:
                    if (nr, nc) not in visited:
                        self._carve(r, c, nr, nc, wf, wt)
                        visited.add((nr, nc))
                        queue.append((nr, nc))

        self._connect_rest(rng, closed)

    def _gen_dijkstra(
        self, rng: random.Random, closed: Set[Tuple[int, int]]
    ) -> None:
        """Dijkstra maze generation."""
        visited: Set[Tuple[int, int]] = set(closed)
        visited.add(self.entry)
        heap: List[Tuple[float, int, int, int, int, int, int]] = []

        for nr, nc, wf, wt in self._neighbors(*self.entry, closed):
            weight = rng.random()
            heap.append((weight, nr, nc, self.entry[0], self.entry[1], wf, wt))

        while heap:
            weight, r, c, pr, pc, wf, wt = heapq.heappop(heap)

            if (r, c) in visited:
                continue

            self._carve(pr, pc, r, c, wf, wt)
            visited.add((r, c))

            for nr, nc, nwf, nwt in self._neighbors(r, c, closed):
                if (nr, nc) not in visited:
                    new_weight = weight + rng.random()
                    heapq.heappush(heap, (new_weight, nr, nc, r, c, nwf, nwt))

        self._connect_rest(rng, closed)

    def _connect_rest(
        self, rng: random.Random, closed: Set[Tuple[int, int]]
    ) -> None:
        """Connect disconnected cells."""
        reachable: Set[Tuple[int, int]] = {self.entry}
        queue: List[Tuple[int, int]] = [self.entry]

        while queue:
            r, c = queue.pop()
            for _, dr, dc, bit, _ in DIRS:
                if not self.grid[r][c] & bit:
                    nr, nc = r + dr, c + dc
                    in_bounds = 0 <= nr < self.height and 0 <= nc < self.width
                    if in_bounds and (nr, nc) not in reachable:
                        reachable.add((nr, nc))
                        queue.append((nr, nc))

        for r in range(self.height):
            for c in range(self.width):
                if (r, c) in closed or (r, c) in reachable:
                    continue
                for nr, nc, wf, wt in self._neighbors(r, c, closed):
                    if (nr, nc) in reachable:
                        self._carve(r, c, nr, nc, wf, wt)
                        reachable.add((r, c))
                        break

    def _add_loops(
        self, rng: random.Random, closed: Set[Tuple[int, int]]
    ) -> None:
        """Add extra passages."""
        candidates: List[Tuple[int, int, int, int, int, int]] = []
        for r in range(self.height):
            for c in range(self.width):
                if (r, c) in closed:
                    continue
                if c + 1 < self.width and (r, c + 1) not in closed:
                    if self.grid[r][c] & E:
                        candidates.append((r, c, r, c + 1, E, W))
                if r + 1 < self.height and (r + 1, c) not in closed:
                    if self.grid[r][c] & S:
                        candidates.append((r, c, r + 1, c, S, N))

        rng.shuffle(candidates)
        target = max(1, len(candidates) // 7)

        for r1, c1, r2, c2, wf, wt in candidates:
            if target <= 0:
                break
            self.grid[r1][c1] &= ~wf
            self.grid[r2][c2] &= ~wt
            if self._has_3x3(r1, c1):
                self.grid[r1][c1] |= wf
                self.grid[r2][c2] |= wt
            else:
                target -= 1

    def _has_3x3(self, r: int, c: int) -> bool:
        """Check for 3x3 open area."""
        for rr in range(max(0, r - 2), min(self.height - 2, r + 1)):
            for cc in range(max(0, c - 2), min(self.width - 2, c + 1)):
                ok = True
                for dr in range(3):
                    for dc in range(3):
                        nr, nc = rr + dr, cc + dc
                        if dc < 2 and (self.grid[nr][nc] & E):
                            ok = False
                        if dr < 2 and (self.grid[nr][nc] & S):
                            ok = False
                if ok:
                    return True
        return False
