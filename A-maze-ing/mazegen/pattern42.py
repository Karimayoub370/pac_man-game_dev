from typing import List, Tuple

# Pixel art for digit "4"  (4 cols × 5 rows)
DIGIT_4: List[List[int]] = [
    [1, 0, 0, 1],
    [1, 0, 0, 1],
    [1, 1, 1, 1],
    [0, 0, 0, 1],
    [0, 0, 0, 1],
]

# Pixel art for digit "2"  (4 cols × 5 rows)
DIGIT_2: List[List[int]] = [
    [1, 1, 1, 1],
    [0, 0, 0, 1],
    [1, 1, 1, 1],
    [1, 0, 0, 0],
    [1, 1, 1, 1],
]

# Gap (in cells) between the two digits
DIGIT_GAP: int = 1

# Total bounding box of the "42" pattern
PATTERN_HEIGHT: int = len(DIGIT_4)  # 5
PATTERN_WIDTH: int = len(DIGIT_4[0]) + DIGIT_GAP + len(DIGIT_2[0])  # 4+1+4 = 9

# Minimum maze dimensions that can host the pattern
# (1-cell margin on every side)
MIN_MAZE_WIDTH: int = PATTERN_WIDTH + 2  # 11
MIN_MAZE_HEIGHT: int = PATTERN_HEIGHT + 2  # 7


def get_pattern_origin(width: int, height: int) -> Tuple[int, int]:
    """
    Compute the top-left (row, col) to centre the '42' pattern.

    The pattern is placed in the upper-centre third of the maze so that
    it does not interfere with typical entry/exit placements at corners.

    Args:
        width:  Maze width  in cells.
        height: Maze height in cells.

    Returns:
        ``(row, col)`` of the top-left corner of the pattern.
        Both values are clamped to at least 1 so the pattern never
        touches the outer border.
    """
    row: int = max(1, (height - PATTERN_HEIGHT) // 2)
    col: int = max(1, (width - PATTERN_WIDTH) // 2)
    return (row, col)


def get_pattern_cells(
    origin_row: int,
    origin_col: int,
) -> List[Tuple[int, int]]:
    """
    Return every (row, col) that belongs to a filled '42' cell.

    Iterates over both digit grids and translates local pixel
    coordinates to absolute maze coordinates using *origin_row* and
    *origin_col*.

    Args:
        origin_row: Top row of the pattern inside the maze grid.
        origin_col: Left column of the pattern inside the maze grid.

    Returns:
        Sorted list of ``(row, col)`` tuples for every filled pixel.
    """
    cells: List[Tuple[int, int]] = []

    for r, row_data in enumerate(DIGIT_4):
        for c, filled in enumerate(row_data):
            if filled:
                cells.append((origin_row + r, origin_col + c))

    col_offset: int = len(DIGIT_4[0]) + DIGIT_GAP
    for r, row_data in enumerate(DIGIT_2):
        for c, filled in enumerate(row_data):
            if filled:
                cells.append(
                    (
                        origin_row + r,
                        origin_col + col_offset + c,
                    )
                )

    return sorted(cells)


def pattern_fits(width: int, height: int) -> bool:
    """
    Return ``True`` if the maze is large enough to host the '42' pattern.

    Args:
        width:  Maze width  in cells.
        height: Maze height in cells.

    Returns:
        ``True`` when *width* >= :data:`MIN_MAZE_WIDTH` and
        *height* >= :data:`MIN_MAZE_HEIGHT`.
    """
    return width >= MIN_MAZE_WIDTH and height >= MIN_MAZE_HEIGHT
