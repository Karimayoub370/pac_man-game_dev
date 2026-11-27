from PARSER.CONFIG_PARSING.config_parser import MazeConfig, parse_config
from PARSER.display import run_display, render_plain
from mazegen.GENERATOR.generator import MazeGenerator
from output_writer import write_output
import os
import random
import sys


PROJECT_ROOT = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, PROJECT_ROOT)


def _build_generator(cfg: MazeConfig) -> MazeGenerator:
    """
    Construct a :class:`MazeGenerator` from a :class:`MazeConfig`.

    Args:
        cfg: Validated configuration dataclass.

    Returns:
        A newly created :class:`MazeGenerator` instance.
    """
    return MazeGenerator(
        width=cfg.width,
        height=cfg.height,
        entry=cfg.entry,
        exit_coord=cfg.exit_coord,
        seed=cfg.seed,
        perfect=cfg.perfect,
        algorithm=cfg.algorithm,
    )


def _run(config_path: str) -> int:
    """
    Parse config, generate maze, write output, and launch display.

    Args:
        config_path: Path to the configuration file.

    Returns:
        Exit code: 0 on success, 1 on error.
    """
    try:
        cfg: MazeConfig = parse_config(config_path)
    except FileNotFoundError as exc:
        print(f"[Error] {exc}", file=sys.stderr)
        return 1
    except PermissionError as exc:
        print(f"[Error] {exc}", file=sys.stderr)
        return 1
    except (KeyError, ValueError) as exc:
        print(f"[Error] Configuration problem: {exc}", file=sys.stderr)
        return 1

    print(
        f"[Info] Maze {cfg.width}×{cfg.height} | "
        f"Algorithm: {cfg.algorithm} | "
        f"Seed: {cfg.seed} | "
        f"Perfect: {cfg.perfect}"
    )

    try:
        gen: MazeGenerator = _build_generator(cfg)
        gen.generate()
    except ValueError as exc:
        print(f"[Error] Maze generation failed: {exc}", file=sys.stderr)
        return 1

    if gen.solution is None:
        print(
            "[Warning] No path found between entry and exit. "
            "The maze may be unsolvable with the chosen parameters.",
            file=sys.stderr,
        )
    else:
        print(
            f"[Info] Maze generated.  "
            f"Solution length: {len(gen.solution)} steps."
        )

    if gen.has_pattern:
        print("[Info] '42' pattern embedded successfully.")

    try:
        write_output(
            grid=gen.grid,
            entry=gen.entry,
            exit_coord=gen.exit_coord,
            solution=gen.solution,
            filepath=cfg.output_file,
        )
        print(f"[Info] Output written to '{cfg.output_file}'.")
    except OSError as exc:
        print(
            f"[Error] Cannot write output file: {exc}",
            file=sys.stderr,
        )
        return 1

    if cfg.display == "none":
        print(render_plain(gen))
        return 0

    # Detect whether we have a real TTY
    if not sys.stdout.isatty():
        print(render_plain(gen))
        return 0

    # Build a re-generate callback that bumps the seed each time
    current_seed: list[int] = [cfg.seed]

    def _regenerate() -> MazeGenerator:
        """Create and generate a new maze with an incremented seed."""
        current_seed[0] = random.randint(0, 2**32 - 1)
        new_gen = MazeGenerator(
            width=cfg.width,
            height=cfg.height,
            entry=cfg.entry,
            exit_coord=cfg.exit_coord,
            seed=current_seed[0],
            perfect=cfg.perfect,
            algorithm=cfg.algorithm,
        )
        try:
            new_gen.generate()
        except ValueError as exc:
            print(
                f"[Error] Re-generation failed: {exc}",
                file=sys.stderr,
            )
            return gen

        # Also update the output file with the new maze
        try:
            write_output(
                grid=new_gen.grid,
                entry=new_gen.entry,
                exit_coord=new_gen.exit_coord,
                solution=new_gen.solution,
                filepath=cfg.output_file,
            )
        except OSError:
            pass

        print(
            f"\n[Info] New seed: {current_seed[0]}  "
            f"Path: {len(new_gen.solution or '')} steps"
        )
        return new_gen

    # Check for ANIMATE optional key in config
    animate: bool = cfg.extra.get("ANIMATE", "False").lower() == "true"

    try:
        run_display(
            gen=gen,
            animate=animate,
            on_regenerate=_regenerate,
        )
    except KeyboardInterrupt:
        pass

    return 0


def main() -> None:
    """
    Parse CLI arguments and run the program.

    Expects exactly one positional argument: the path to the config file.
    Exits with code 0 on success, 1 on error.
    """
    args = sys.argv[1:]

    if not args or args[0] in ("-h", "--help"):
        print(
            "Usage: python3 a_maze_ing.py <config_file>\n\n"
            "  config_file   Path to the KEY=VALUE configuration file.\n\n"
            "Example:\n"
            "  python3 a_maze_ing.py config.txt\n\n"
            "See README.md for the full configuration file format."
        )
        sys.exit(0)

    if len(args) > 1:
        print(
            "[Error] Too many arguments. "
            "Usage: python3 a_maze_ing.py <config_file>",
            file=sys.stderr,
        )
        sys.exit(1)

    sys.exit(_run(args[0]))


if __name__ == "__main__":
    main()
