"""Adapt the assigned, unmodified mazegenerator 2.1.0 wheel."""

from collections import deque
from dataclasses import dataclass
import random

from mazegenerator import MazeGenerator

Cell = tuple[int, int]
# dx, dy, wall, reciprocal wall: north, east, south, west.
DIRECTIONS = ((0, -1, 1, 4), (1, 0, 2, 8),
              (0, 1, 4, 1), (-1, 0, 8, 2))


@dataclass(frozen=True)
class Maze:
    """Immutable wall grid and reachable corridor graph."""

    grid: tuple[tuple[int, ...], ...]
    cells: frozenset[Cell]
    spawn: Cell
    corners: tuple[Cell, ...]

    @property
    def width(self) -> int:
        """Return the column count."""
        return len(self.grid[0])

    @property
    def height(self) -> int:
        """Return the row count."""
        return len(self.grid)

    def neighbors(self, cell: Cell) -> list[Cell]:
        """Return only in-bounds, mutually open passages."""
        x, y = cell
        result = []
        for dx, dy, wall, opposite in DIRECTIONS:
            nx, ny = x + dx, y + dy
            if (0 <= nx < self.width and 0 <= ny < self.height
                    and not self.grid[y][x] & wall
                    and not self.grid[ny][nx] & opposite):
                result.append((nx, ny))
        return result

    def distances(self, start: Cell) -> dict[Cell, int]:
        """Find shortest corridor distances using breadth-first search."""
        result = {start: 0}
        queue = deque([start])
        while queue:
            current = queue.popleft()
            for neighbor in self.neighbors(current):
                if neighbor not in result:
                    result[neighbor] = result[current] + 1
                    queue.append(neighbor)
        return result


def generate(width: int, height: int, seed: int) -> Maze:
    """Generate once with PERFECT=False, then validate without altering it."""
    state = random.getstate()
    try:
        raw = MazeGenerator(size=(width, height), perfect=False, seed=seed).maze
    except Exception as exc:
        raise ValueError(f'Maze generator failed: {exc}') from exc
    finally:
        random.setstate(state)
    if (len(raw) != height or any(len(row) != width for row in raw)
            or any(type(v) is not int or not 0 <= v <= 15
                   for row in raw for v in row)):
        raise ValueError('Maze generator returned an invalid grid.')
    grid = tuple(tuple(row) for row in raw)
    corners = ((0, 0), (width - 1, 0),
               (0, height - 1), (width - 1, height - 1))
    maze = Maze(grid, frozenset(), (0, 0), corners)
    for y, row in enumerate(grid):
        for x, mask in enumerate(row):
            for dx, dy, wall, opposite in DIRECTIONS:
                nx, ny = x + dx, y + dy
                if 0 <= nx < width and 0 <= ny < height:
                    if bool(mask & wall) != bool(grid[ny][nx] & opposite):
                        raise ValueError('Maze has inconsistent shared walls.')
    cells = frozenset(maze.distances((0, 0)))
    walkable = {(x, y) for y in range(height) for x in range(width)
                if grid[y][x] != 15}
    if not set(corners) <= cells or cells != walkable:
        raise ValueError('Maze corridors or corners are disconnected.')
    spawn = min(cells, key=lambda p: (
        abs(p[0] - width // 2) + abs(p[1] - height // 2), p))
    return Maze(grid, cells, spawn, corners)
