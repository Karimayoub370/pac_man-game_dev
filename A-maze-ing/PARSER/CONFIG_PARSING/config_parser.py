import os
import sys
from dataclasses import dataclass, field

from mazegen.GENERATOR.generator import ALGO


@dataclass
class MazeConfig:
    """
    Holds all validated settings parsed from the configuration file.

    Attributes:
        width:       Number of maze columns.
        height:      Number of maze rows.
        entry:       ``(row, col)`` of the entry cell.
        exit_coord:  ``(row, col)`` of the exit cell.
        output_file: Path of the hex output file.
        perfect:     Whether to generate a perfect (single-path) maze.
        seed:        Random seed (auto-generated if not in file).
        algorithm:   Generation algorithm name.
        display:     Visual display mode.
        solver:      Pathfinding algorithm to use.
        extra:       Extra keys for forward compatibility.
    """

    width: int
    height: int
    entry: tuple[int, int]
    exit_coord: tuple[int, int]
    output_file: str
    perfect: bool
    seed: int
    algorithm: str = "dfs"
    display: str = "ascii"
    solver: str = "bfs"
    extra: dict[str, str] = field(default_factory=dict)


def parse_config(filepath: str) -> MazeConfig:
    """
    Parse a maze configuration file and return a :class:`MazeConfig`.

    Lines beginning with ``#`` are treated as comments.  The parser is
    case-insensitive for keys.  Unknown keys are stored in
    :attr:`MazeConfig.extra` for forward compatibility.

    Args:
        filepath: Path to the ``.txt`` configuration file.

    Returns:
        A fully validated :class:`MazeConfig` instance.

    Raises:
        FileNotFoundError: When *filepath* does not exist.
        PermissionError:   When the file cannot be read due to permissions.
        ValueError:        On syntax errors or invalid values.
        KeyError:          When a mandatory key is missing.
    """
    if not filepath.endswith(".txt"):
        raise ValueError(f"Configuration file must be a .txt "
                         f"file, got: {filepath}")

    raw: dict[str, str] = _read_raw(filepath)
    return _build_config(raw, filepath)


def _read_raw(filepath: str) -> dict[str, str]:
    """
    Read all KEY=VALUE pairs from *filepath* into a dictionary.

    Args:
        filepath: Path to the configuration file.

    Returns:
        Dictionary mapping upper-cased keys to raw string values.

    Raises:
        FileNotFoundError: When the file cannot be opened.
        PermissionError:   When the file cannot be read.
        ValueError:        On lines that are not KEY=VALUE or comments.
    """
    if not os.path.isfile(filepath):
        raise FileNotFoundError(f"Configuration file not found: '{filepath}'")

    if not os.access(filepath, os.R_OK):
        raise PermissionError(f"Cannot read configuration file: '{filepath}'")

    pairs: dict[str, str] = {}
    try:
        with open(filepath) as fh:
            for lineno, raw_line in enumerate(fh, start=1):
                line = raw_line.strip()
                if not line or line.startswith("#"):
                    continue
                if "=" not in line:
                    raise ValueError(
                        f"{filepath}:{lineno}"
                        f"Expected 'KEY=VALUE', got: {raw_line!r}"
                    )
                key, _, value = line.partition("=")
                pairs[key.strip().upper()] = value.strip()
    except PermissionError:
        raise
    except OSError as e:
        raise PermissionError(f"Cannot read configuration file: {e}")

    return pairs


def _require(raw: dict[str, str], key: str, filepath: str) -> str:
    """
    Fetch a mandatory key from *raw*, raising a clear error if absent.

    Args:
        raw:      Dictionary of parsed key/value pairs.
        key:      Upper-cased mandatory key name.
        filepath: Config file path (for the error message).

    Returns:
        The raw string value.

    Raises:
        KeyError: When *key* is not present.
    """
    if key not in raw:
        raise KeyError(f"Mandatory key '{key}' missing in '{filepath}'.")
    return raw[key]


def _parse_int(value: str, key: str, minimum: int = 1) -> int:
    """
    Parse *value* as an integer and assert it is ≥ *minimum*.

    Args:
        value:   Raw string from the config file.
        key:     Key name (used in error messages).
        minimum: Inclusive lower bound.

    Returns:
        Parsed integer.

    Raises:
        ValueError: When conversion or bound check fails.
    """
    try:
        result = int(value)
    except ValueError:
        raise ValueError(f"Key '{key}' must be an integer, got: {value!r}.")
    if result < minimum:
        raise ValueError(f"Key '{key}' must be ≥ {minimum}, got: {result}.")
    return result


def _parse_coord(
    value: str,
    key: str,
    max_col: int,
    max_row: int,
) -> tuple[int, int]:
    """
    Parse a ``"col,row"`` coordinate string.

    Converts from the config file's ``(x=col, y=row)`` convention to the
    internal ``(row, col)`` convention used by the generator.

    Args:
        value:   Raw value string like ``"0,0"`` or ``"19,14"``.
        key:     Key name (for error messages).
        max_col: Exclusive upper bound for column index.
        max_row: Exclusive upper bound for row index.

    Returns:
        ``(row, col)`` tuple.

    Raises:
        ValueError: On syntax or bounds errors.
    """
    parts = value.split(",")
    if len(parts) != 2:
        raise ValueError(f"Key '{key}' must be 'col,row', got: {value!r}.")
    try:
        col = int(parts[0].strip())
        row = int(parts[1].strip())
    except ValueError:
        raise ValueError(f"Key '{key}' coordinates must be "
                         f"integers, got: {value!r}.")
    if not (0 <= col < max_col):
        raise ValueError(
            f"Key '{key}' column {col} is out of range " f"[0, {max_col - 1}]."
        )
    if not (0 <= row < max_row):
        raise ValueError(
            f"Key '{key}' row {row} is out of range " f"[0, {max_row - 1}]."
        )
    return (row, col)


def _parse_bool(value: str, key: str) -> bool:
    """
    Parse a boolean string (``'True'`` / ``'False'``).

    Args:
        value: Raw string value.
        key:   Key name (for error messages).

    Returns:
        Parsed boolean.

    Raises:
        ValueError: When the value is not recognisably boolean.
    """
    normalised = value.strip().lower()
    if normalised in ("true", "1", "yes"):
        return True
    if normalised in ("false", "0", "no"):
        return False
    raise ValueError(f"Key '{key}' must be True/False, got: {value!r}.")


def _build_config(
    raw: dict[str, str],
    filepath: str,
) -> MazeConfig:
    """
    Validate *raw* key/value pairs and build a :class:`MazeConfig`.

    Args:
        raw:      Dictionary from :func:`_read_raw`.
        filepath: Config path (for error messages).

    Returns:
        Validated :class:`MazeConfig`.

    Raises:
        KeyError:  When a mandatory key is absent.
        ValueError: On invalid values.
    """
    import random as _random
    import os as _os

    project_files = {
        "a_maze_ing.py",
        "Makefile",
        "README.md",
        "requirements.txt",
        "output_writer.py",
        "display.py",
        "config_parser.py",
        "__init__.py",
        "generator.py",
        "solver.py",
        "pattern42.py",
    }
    config_basename = _os.path.basename(filepath)
    if config_basename in project_files:
        raise ValueError(
            f"Cannot use project file '{config_basename}' "
            "as configuration file. "
            f"Please create a separate .txt config file."
        )

    width = _parse_int(_require(raw, "WIDTH", filepath), "WIDTH", 2)
    height = _parse_int(_require(raw, "HEIGHT", filepath), "HEIGHT", 2)

    entry = _parse_coord(
        _require(raw, "ENTRY", filepath),
        "ENTRY",
        width,
        height,
    )
    exit_coord = _parse_coord(
        _require(raw, "EXIT", filepath),
        "EXIT",
        width,
        height,
    )

    if entry == exit_coord:
        raise ValueError("ENTRY and EXIT must be different cells.")

    output_file = _require(raw, "OUTPUT_FILE", filepath)
    perfect = _parse_bool(_require(raw, "PERFECT", filepath), "PERFECT")

    output_basename = _os.path.basename(output_file)
    if output_basename in project_files:
        raise ValueError(
            f"Cannot overwrite project file '{output_basename}'. "
            f"Please use a different output filename."
        )

    seed: int
    if "SEED" in raw:
        seed = _parse_int(raw["SEED"], "SEED", 0)
    else:
        seed = _random.randint(0, 2**32 - 1)

    algorithm = raw.get("ALGORITHM", "dfs").lower()
    if algorithm not in ALGO:
        print(
            f"[Warning] Unknown ALGORITHM '{algorithm}', "
            f"using 'dfs'.  Valid: {ALGO}",
            file=sys.stderr,
        )
        algorithm = "dfs"

    display = raw.get("DISPLAY", "ascii").lower()
    if display not in ("ascii", "none"):
        print(
            f"[Warning] Unknown DISPLAY '{display}', using 'ascii'.",
            file=sys.stderr,
        )
        display = "ascii"

    solver = raw.get("SOLVER", "bfs").lower()
    valid_solvers = ("bfs", "dfs", "dijkstra")
    if solver not in valid_solvers:
        print(
            f"[Warning] Unknown SOLVER '{solver}', using 'bfs'. "
            f"Valid: {valid_solvers}",
            file=sys.stderr,
        )
        solver = "bfs"

    known = {
        "WIDTH",
        "HEIGHT",
        "ENTRY",
        "EXIT",
        "OUTPUT_FILE",
        "PERFECT",
        "SEED",
        "ALGORITHM",
        "DISPLAY",
        "SOLVER",
    }
    extra = {k: v for k, v in raw.items() if k not in known}

    return MazeConfig(
        width=width,
        height=height,
        entry=entry,
        exit_coord=exit_coord,
        output_file=output_file,
        perfect=perfect,
        seed=seed,
        algorithm=algorithm,
        display=display,
        solver=solver,
        extra=extra,
    )
