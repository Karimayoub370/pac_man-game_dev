"""Command-line entry point with clean user-facing startup errors."""

import logging
from pathlib import Path
import sys

from .config import load_config


def main() -> int:
    """Require exactly one config path and start the desktop application."""
    logging.basicConfig(level=logging.WARNING, format='%(levelname)s: %(message)s')
    if len(sys.argv) != 2:
        print('Usage: python3 pac-man.py config.json', file=sys.stderr)
        return 2
    try:
        config = load_config(Path(sys.argv[1]))
        from .engine import Engine
        from .scores import ScoreStore
        from .window import Window
        return Window(Engine(config), ScoreStore(config.highscore_filename)).run()
    except KeyboardInterrupt:
        return 0
    except Exception as exc:
        print(f'Pac-Man: {exc}', file=sys.stderr)
        return 1
