import sys
import time
from typing import Callable, Dict, List, Optional, Set, Tuple

from mazegen.GENERATOR.generator import MazeGenerator, NORTH, EAST, SOUTH, WEST
from mazegen.solver import get_path_cells

RESET = "\033[0m"
BOLD = "\033[1m"
DIM = "\033[2m"
CLEAR = "\033c"

# Background colours used for special cells
BG_BLACK = "\033[40m"
BG_RED = "\033[41m"
BG_GREEN = "\033[42m"
BG_YELLOW = "\033[43m"
BG_BLUE = "\033[44m"
BG_MAGENTA = "\033[45m"
BG_CYAN = "\033[46m"
BG_WHITE = "\033[47m"
BG_GREY = "\033[100m"

FG_YELLOW = "\033[93m"


# Wall colour palette
# Each entry: (bg_code, display_name)
# The bg_code is used for corridor pixels (open passages).
# Wall segment pixels are always BG_BLACK.
# Default = olive yellow, matching the PDF sample image.
WALL_COLOURS: List[Tuple[str, str]] = [
    (BG_YELLOW, "Yellow"),  # default – olive yellow, matches PDF
    (BG_WHITE, "White"),
    (BG_GREEN, "Green"),
    (BG_CYAN, "Cyan"),
    (BG_MAGENTA, "Magenta"),
    (BG_RED, "Red"),
    (BG_BLUE, "Blue"),
]

# Path contrast table
# Maps wall bg -> path bg so path is ALWAYS visible against the wall colour.
PATH_CONTRAST: Dict[str, str] = {
    BG_YELLOW: BG_CYAN,
    BG_WHITE: BG_CYAN,
    BG_GREEN: BG_CYAN,  # cyan path avoids clashing with red exit
    BG_CYAN: BG_YELLOW,
    BG_MAGENTA: BG_CYAN,
    BG_RED: BG_CYAN,
    BG_BLUE: BG_YELLOW,
}

# Entry contrast table
# Default entry colour is bright magenta.
# When wall is magenta, fall back to bright white so entry stays visible.
ENTRY_CONTRAST: Dict[str, str] = {
    BG_YELLOW: BG_MAGENTA,
    BG_WHITE: BG_MAGENTA,
    BG_GREEN: BG_MAGENTA,
    BG_CYAN: BG_MAGENTA,
    BG_MAGENTA: BG_WHITE,  # wall=magenta → white entry
    BG_RED: BG_MAGENTA,
    BG_BLUE: BG_MAGENTA,
}

# Exit contrast table
# Default exit colour is bright red.
# When wall is red, fall back to bright white so exit stays visible.
EXIT_CONTRAST: Dict[str, str] = {
    BG_YELLOW: BG_RED,
    BG_WHITE: BG_RED,
    BG_GREEN: BG_RED,
    BG_CYAN: BG_RED,
    BG_MAGENTA: BG_RED,
    BG_RED: BG_WHITE,  # wall=red → white exit
    BG_BLUE: BG_RED,
}

# '42' pattern – fixed grey, always readable against any wall colour
PATTERN_CELL = f"{BG_GREY}  {RESET}"

# Wall segment pixel – always black (the dark maze skeleton)
WALL_PX = f"{BG_BLACK}  {RESET}"


def _corr_px() -> str:
    """
    Return 2-char corridor pixel (always black – open passage).

    Walls are coloured; corridors are the dark walkable space.

    Returns:
        2-character ANSI black corridor pixel.
    """
    return f"{BG_BLACK}  {RESET}"


def _wall_px(wall_bg: str) -> str:
    """
    Return 2-char wall pixel coloured with *wall_bg*.

    Walls are the coloured solid segments; corridors are black.

    Args:
        wall_bg: Background ANSI code for the current wall colour.

    Returns:
        2-character ANSI wall pixel.
    """
    return f"{wall_bg}  {RESET}"


def _path_px(wall_bg: str) -> str:
    """
    Return 2-char path pixel, auto-contrasting against *wall_bg*.

    Args:
        wall_bg: Background ANSI code for the current wall colour.

    Returns:
        2-character ANSI path pixel.
    """
    path_bg = PATH_CONTRAST.get(wall_bg, BG_CYAN)
    return f"{path_bg}  {RESET}"


def run_display(
    gen: MazeGenerator,
    animate: bool = False,
    on_regenerate: Optional[Callable[[], MazeGenerator]] = None,
) -> None:
    """
    Start the interactive terminal display loop.

    Renders the maze then shows a menu until the user quits.

    Args:
        gen:           Initial fully-generated maze.
        animate:       Show DFS animation on first render (backtracker).
        on_regenerate: Callback returning a new MazeGenerator, or None
                       to disable re-generation option.
    """
    wi = 0  # index into WALL_COLOURS
    show = False  # path visible?
    cur = gen
    check = 0

    while True:
        wall_bg = WALL_COLOURS[wi][0]
        _render(cur, show, wall_bg, animate)
        animate = False

        ch = _menu(
            wall_name=WALL_COLOURS[wi][1],
            wall_bg=wall_bg,
            path_bg=PATH_CONTRAST.get(wall_bg, BG_CYAN),
            path_on=show,
            can_regen=on_regenerate is not None,
        )

        if ch == "1" and on_regenerate is not None:
            cur = on_regenerate()
        elif ch == "2":
            show = not show
        elif ch == "3":
            wi = (wi + 1) % len(WALL_COLOURS)
        elif ch == "4" and on_regenerate is not None:
            cur = on_regenerate()
            if not check:
                show = not show
                check = 1
            wi = (wi + 1) % len(WALL_COLOURS)
        elif ch == "5":
            print(RESET)
            break


def _render(
    gen: MazeGenerator,
    show_path: bool,
    wall_bg: str,
    animate: bool,
) -> None:
    """
    Clear the terminal and draw the maze as a coloured pixel-grid.

    Args:
        gen:       Fully-generated maze.
        show_path: When True overlay the BFS solution.
        wall_bg:   Background colour code for corridor pixels.
        animate:   Run DFS animation before the final draw.
    """
    if animate:
        _animate(gen, wall_bg)

    path_set: Set[Tuple[int, int]] = set()
    if show_path and gen.solution is not None:
        path_set = set(get_path_cells(gen.grid, gen.entry, gen.exit_coord))

    _draw_grid(
        grid=gen.grid,
        H=gen.height,
        W=gen.width,
        entry=gen.entry,
        exit_c=gen.exit_coord,
        path_set=path_set,
        pat_set=set(gen.pattern_cells),
        wall_bg=wall_bg,
    )


def _draw_grid(
    grid: List[List[int]],
    H: int,
    W: int,
    entry: Tuple[int, int],
    exit_c: Tuple[int, int],
    path_set: Set[Tuple[int, int]],
    pat_set: Set[Tuple[int, int]],
    wall_bg: str,
    title: str = "",
) -> None:
    """
    Args:
        grid:     2-D wall bitmask list.
        H, W:     Maze dimensions.
        entry:    Entry cell (row, col).
        exit_c:   Exit  cell (row, col).
        path_set: Cells on the BFS solution path.
        pat_set:  '42' pattern cells.
        wall_bg:  Background colour code for wall pixels.
        title:    Optional string printed above the maze.
    """
    wp = _wall_px(wall_bg)
    cp = _corr_px()
    pp = _path_px(wall_bg)
    path_bg = PATH_CONTRAST.get(wall_bg, BG_CYAN)
    entry_bg = ENTRY_CONTRAST.get(wall_bg, BG_MAGENTA)
    exit_bg = EXIT_CONTRAST.get(wall_bg, BG_RED)

    lines: List[str] = []
    if title:
        lines.append(title)

    for r in range(H):
        # Top-wall row
        top: List[str] = []
        for c in range(W):
            top.append(wp)  # Left border of row

            # Cell interior: show wall or corridor/pixel based on path
            if r == 0:
                # Top row - always show wall (no row above)
                top.append(wp)
            elif grid[r][c] & NORTH:
                top.append(wp)
            else:
                above = (r - 1, c)
                if (r, c) in path_set and above in path_set:
                    top.append(pp)
                else:
                    top.append(cp)

        top.append(wp)  # Right border
        lines.append("".join(top))

        # Cell interior row
        row: List[str] = []
        for c in range(W):
            # Left wall of cell
            if c == 0:
                row.append(wp)  # Outer left border - always wall
            elif grid[r][c] & WEST:
                row.append(wp)
            else:
                left = (r, c - 1)
                if (r, c) in path_set and left in path_set:
                    row.append(pp)
                else:
                    row.append(cp)

            # Cell interior - entry/exit/path colors
            row.append(
                _cell_px(
                    r,
                    c,
                    entry,
                    exit_c,
                    path_set,
                    pat_set, path_bg,
                    entry_bg, exit_bg
                )
            )

        lc = W - 1
        # Right border
        if grid[r][lc] & EAST:
            row.append(wp)
        else:
            row.append(cp)
        lines.append("".join(row))

    # Bottom border row
    bot: List[str] = []
    lr = H - 1
    for c in range(W):
        bot.append(wp)  # Left border
        if lr > 0 and grid[lr][c] & SOUTH:
            bot.append(wp)
        else:
            bot.append(cp)
    bot.append(wp)  # Right border
    lines.append("".join(bot))

    sys.stdout.write(CLEAR)
    sys.stdout.write("\n".join(lines) + "\n")
    sys.stdout.flush()


def _cell_px(
    r: int,
    c: int,
    entry: Tuple[int, int],
    exit_c: Tuple[int, int],
    path_set: Set[Tuple[int, int]],
    pat_set: Set[Tuple[int, int]],
    path_bg: str,
    entry_bg: str,
    exit_bg: str,
) -> str:
    """
    Return the 2-char pixel for the interior of cell (r, c).

    Priority: entry > exit > '42' > path > normal (black corridor).
    Entry and exit colours are dynamically contrasted against the
    current wall colour so they are always visible.

    Args:
        r, c:      Cell position.
        entry:     Entry coordinate.
        exit_c:    Exit  coordinate.
        path_set:  BFS solution cells.
        pat_set:   '42' pattern cells.
        path_bg:   Contrasting background for path cells.
        entry_bg:  Contrasting background for the entry cell.
        exit_bg:   Contrasting background for the exit cell.

    Returns:
        2-character ANSI string.
    """
    cell = (r, c)
    if cell == entry:
        return f"{entry_bg}  {RESET}"
    if cell == exit_c:
        return f"{exit_bg}  {RESET}"
    if cell in pat_set:
        return PATTERN_CELL
    if cell in path_set:
        return f"{path_bg}  {RESET}"
    return f"{BG_BLACK}  {RESET}"


# Interactive menu


def _menu(
    wall_name: str,
    wall_bg: str,
    path_bg: str,
    path_on: bool,
    can_regen: bool,
) -> str:
    """
    Print the menu below the maze and return the user's raw input.

    Shows a live preview badge of both the current wall colour and the
    auto-selected path colour so the user always knows what to expect.

    Args:
        wall_name:  Display name of the current wall colour.
        wall_bg:    Background code for the wall colour preview badge.
        path_bg:    Background code for the path colour preview badge.
        path_on:    Whether the path is currently visible.
        can_regen:  Whether option 1 is enabled.

    Returns:
        Raw input string from the user.
    """
    ptag = (
        f"\033[42m\033[30m on  {RESET}"
        if path_on else f"{BG_GREY}\033[97m off {RESET}"
    )
    rline = (
        f"  {BOLD}1.{RESET} Re-generate a new maze"
        if can_regen
        else f"  {DIM}1. Re-generate a new maze (disabled){RESET}"
    )
    print("\n  === A-Maze-ing ===")
    print(rline)
    print(f"  {BOLD}2.{RESET} Show/Hide path from entry to exit {ptag}")
    print(f"  {BOLD}3.{RESET} Rotate maze colors")
    print(f"  {BOLD}4.{RESET} do the all features together")
    print(f"  {BOLD}5.{RESET} Quit")
    try:
        return input("  Choice? (1-5): ").strip()
    except (EOFError, KeyboardInterrupt):
        return "4"


def _animate(
    gen: MazeGenerator,
    wall_bg: str,
    delay: float = 0.005,
) -> None:
    """
    Replay maze carving steps as a live terminal animation.

    Works for ALL algorithms (backtracker, prim, kruskal) by replaying
    the ``gen.steps`` list recorded during generation.  Each step is a
    ``(r1, c1, r2, c2)`` carve event.

    Silently skipped when stdout is not a TTY or steps list is empty.

    Args:
        gen:     Fully-generated maze with ``gen.steps`` populated.
        wall_bg: Background colour code for wall pixels.
        delay:   Seconds between rendered frames (default 0.005 s).
    """
    if not sys.stdout.isatty() or not gen.steps:
        return

    H, W = gen.height, gen.width
    g: List[List[int]] = [[15] * W for _ in range(H)]
    for r, c in gen.pattern_cells:
        g[r][c] = 15

    _dir_walls = {
        (-1, 0): (NORTH, SOUTH),
        (0, 1): (EAST, WEST),
        (1, 0): (SOUTH, NORTH),
        (0, -1): (WEST, EAST),
    }

    total = len(gen.steps)
    skip = max(1, total // 300)

    for i, (r1, c1, r2, c2) in enumerate(gen.steps):
        dr, dc = r2 - r1, c2 - c1
        wf, wt = _dir_walls.get((dr, dc), (0, 0))
        g[r1][c1] &= ~wf
        g[r2][c2] &= ~wt

        if i % skip == 0:
            _draw_grid(
                g,
                H,
                W,
                gen.entry,
                gen.exit_coord,
                set(),
                set(gen.pattern_cells),
                wall_bg,
                title=f"  Generating... ({gen.algorithm})",
            )
            time.sleep(delay)


def render_plain(gen: MazeGenerator) -> str:
    """
    Return a plain ASCII maze without ANSI codes (for piped output).

    Args:
        gen: Fully-generated maze.

    Returns:
        Multi-line ASCII string.
    """
    grid = gen.grid
    H, W = gen.height, gen.width
    pset = set(gen.pattern_cells)
    lines: List[str] = []

    for r in range(H):
        top = ["+"]
        for c in range(W):
            top.append("--" if grid[r][c] & NORTH else "  ")
            top.append("+")
        lines.append("".join(top))
        row = []
        for c in range(W):
            row.append("|" if grid[r][c] & WEST else " ")
            cell = (r, c)
            if cell == gen.entry:
                row.append("EN")
            elif cell == gen.exit_coord:
                row.append("EX")
            elif cell in pset:
                row.append("42")
            else:
                row.append("  ")
        row.append("|" if grid[r][W - 1] & EAST else " ")
        lines.append("".join(row))

    bot = ["+"]
    for c in range(W):
        bot.append("--" if grid[H - 1][c] & SOUTH else "  ")
        bot.append("+")
    lines.append("".join(bot))
    return "\n".join(lines)
