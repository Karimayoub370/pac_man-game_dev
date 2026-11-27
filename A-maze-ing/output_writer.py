import os
from typing import Dict, List, Optional, Tuple


def write_output(
    grid: List[List[int]],
    entry: Tuple[int, int],
    exit_coord: Tuple[int, int],
    solution: Optional[str],
    filepath: str,
) -> None:
    """Write maze to hex file."""
    dest_dir = os.path.dirname(filepath)
    if dest_dir:
        os.makedirs(dest_dir, exist_ok=True)

    entry_row, entry_col = entry
    exit_row, exit_col = exit_coord
    path_str = solution if solution is not None else "NO_PATH"

    lines: List[str] = []

    for row in grid:
        lines.append("".join(f"{cell:X}" for cell in row))

    lines.append("")
    lines.append(f"{entry_col},{entry_row}")
    lines.append(f"{exit_col},{exit_row}")
    lines.append(path_str)

    with open(filepath, "w", encoding="utf-8", newline="\n") as fh:
        for line in lines:
            fh.write(line + "\n")


def read_output(filepath: str) -> Dict[str, object]:
    """Read and parse maze output file."""
    with open(filepath, "r", encoding="utf-8") as fh:
        content = fh.read()

    sections = content.split("\n\n", maxsplit=1)
    if len(sections) != 2:
        raise ValueError("Missing blank-line separator")

    hex_section, meta_section = sections

    grid: List[List[int]] = []
    for line in hex_section.splitlines():
        if line:
            try:
                row = [int(ch, 16) for ch in line]
            except ValueError:
                raise ValueError(f"Invalid hex: {line!r}")
            grid.append(row)

    if not grid:
        raise ValueError("Grid section is empty")

    meta_lines = [ln for ln in meta_section.splitlines() if ln.strip()]
    if len(meta_lines) < 3:
        raise ValueError("Need at least 3 metadata lines")

    def _parse_coord(line: str, label: str) -> Tuple[int, int]:
        parts = line.strip().split(",")
        if len(parts) != 2:
            raise ValueError(f"{label} must be 'col,row'")
        return (int(parts[1]), int(parts[0]))

    entry_coord = _parse_coord(meta_lines[0], "ENTRY")
    exit_coord = _parse_coord(meta_lines[1], "EXIT")
    solution_raw = meta_lines[2].strip()
    solution = None if solution_raw == "NO_PATH" else solution_raw

    return {
        "grid": grid,
        "entry": entry_coord,
        "exit": exit_coord,
        "solution": solution,
    }
