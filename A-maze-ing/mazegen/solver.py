import heapq
from collections import deque
from typing import Optional, Tuple, List, Dict, Any

# Direction offsets: (name, delta_row, delta_col, wall_bit)
DIRS = [
    ("N", -1, 0, 1),
    ("E", 0, 1, 2),
    ("S", 1, 0, 4),
    ("W", 0, -1, 8),
]


def solve_bfs(
    grid: List[List[int]],
    start: Tuple[int, int],
    end: Tuple[int, int],
) -> Optional[str]:
    """BFS - finds shortest path."""
    if not grid or not grid[0]:
        return None

    rows: int = len(grid)
    cols: int = len(grid[0])
    sr, sc = start
    er, ec = end

    if not (0 <= sr < rows and 0 <= sc < cols):
        return None
    if not (0 <= er < rows and 0 <= ec < cols):
        return None
    if start == end:
        return ""

    queue: deque[Tuple[int, int]] = deque([(sr, sc)])
    parent: Dict[Tuple[int, int], Any] = {start: None}

    while queue:
        r, c = queue.popleft()

        if (r, c) == (er, ec):
            return _reconstruct(parent, (er, ec))

        for name, dr, dc, wall in DIRS:
            if grid[r][c] & wall:
                continue
            nr, nc = r + dr, c + dc
            if 0 <= nr < rows and 0 <= nc < cols and (nr, nc) not in parent:
                parent[(nr, nc)] = (r, c, name)
                queue.append((nr, nc))

    return None


def solve_dfs(
    grid: List[List[int]],
    start: Tuple[int, int],
    end: Tuple[int, int],
) -> Optional[str]:
    """DFS - finds any path (not shortest)."""
    if not grid or not grid[0]:
        return None

    rows: int = len(grid)
    cols: int = len(grid[0])
    sr, sc = start
    er, ec = end

    if not (0 <= sr < rows and 0 <= sc < cols):
        return None
    if not (0 <= er < rows and 0 <= ec < cols):
        return None
    if start == end:
        return ""

    stack: List[Tuple[int, int]] = [start]
    parent: Dict[Tuple[int, int], Any] = {start: None}

    while stack:
        r, c = stack.pop()

        if (r, c) == (er, ec):
            return _reconstruct(parent, (er, ec))

        for name, dr, dc, wall in DIRS:
            if grid[r][c] & wall:
                continue
            nr, nc = r + dr, c + dc
            if 0 <= nr < rows and 0 <= nc < cols and (nr, nc) not in parent:
                parent[(nr, nc)] = (r, c, name)
                stack.append((nr, nc))

    return None


def solve_dijkstra(
    grid: List[List[int]],
    start: Tuple[int, int],
    end: Tuple[int, int],
) -> Optional[str]:
    """Dijkstra - shortest path with priority queue."""
    if not grid or not grid[0]:
        return None

    rows: int = len(grid)
    cols: int = len(grid[0])
    sr, sc = start
    er, ec = end

    if not (0 <= sr < rows and 0 <= sc < cols):
        return None
    if not (0 <= er < rows and 0 <= ec < cols):
        return None
    if start == end:
        return ""

    dist: Dict[Tuple[int, int], float] = {start: 0}
    parent: Dict[Tuple[int, int], Any] = {start: None}
    heap: List[Tuple[float, int, int]] = [(0, sr, sc)]

    while heap:
        d, r, c = heapq.heappop(heap)

        if (r, c) == (er, ec):
            return _reconstruct(parent, (er, ec))

        if d > dist.get((r, c), float("inf")):
            continue

        for name, dr, dc, wall in DIRS:
            if grid[r][c] & wall:
                continue
            nr, nc = r + dr, c + dc
            if 0 <= nr < rows and 0 <= nc < cols:
                nd = d + 1
                if nd < dist.get((nr, nc), float("inf")):
                    dist[(nr, nc)] = nd
                    parent[(nr, nc)] = (r, c, name)
                    heapq.heappush(heap, (nd, nr, nc))

    return None


def _reconstruct(
    parent: Dict[Tuple[int, int], Any], goal: Tuple[int, int]
) -> str:
    """Build path string from parent map."""
    path: List[str] = []
    current = goal

    while parent[current]:
        prev = parent[current]
        path.append(prev[2])
        current = (prev[0], prev[1])

    path.reverse()
    return "".join(path)


def get_path_cells(
    grid: List[List[int]],
    start: Tuple[int, int],
    end: Tuple[int, int],
) -> List[Tuple[int, int]]:
    """Get list of cells on path."""
    path = solve_bfs(grid, start, end)
    if not path:
        return []

    cells: List[Tuple[int, int]] = [start]
    r, c = start
    for ch in path:
        for name, dr, dc, _ in DIRS:
            if name == ch:
                r, c = r + dr, c + dc
                cells.append((r, c))
                break
    return cells
