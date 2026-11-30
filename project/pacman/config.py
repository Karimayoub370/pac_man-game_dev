"""Comment-aware configuration with bounded, documented defaults."""

import json
import logging
from dataclasses import dataclass
from pathlib import Path
from typing import Any


@dataclass(frozen=True)
class LevelConfig:
    """Dimensions and time budget for one level."""

    width: int = 19
    height: int = 15
    seconds: int = 180


@dataclass(frozen=True)
class Config:
    """Validated settings shared by the engine and storage."""

    levels: tuple[LevelConfig, ...]
    highscore_filename: Path
    lives: int = 3
    points_per_pacgum: int = 10
    points_per_super_pacgum: int = 50
    points_per_ghost: int = 200
    seed: int = 42


def integer(data: dict[str, Any], key: str, default: int,
            low: int, high: int) -> int:
    """Replace invalid types and clamp integers to supported limits."""
    value = data.get(key)
    if type(value) is not int:
        logging.warning('%s: using default %s', key, default)
        return default
    result = max(low, min(high, value))
    if result != value:
        logging.warning('%s: clamped to %s', key, result)
    return int(result)


def load_config(path: Path) -> Config:
    """Load UTF-8 JSON; whole lines starting with # are comments."""
    if path.suffix.lower() != '.json':
        raise ValueError('Configuration must have a .json extension.')
    with path.open(encoding='utf-8') as stream:
        text = ''.join('\n' if line.lstrip().startswith('#') else line
                       for line in stream)
    data = json.loads(text)
    if not isinstance(data, dict):
        logging.warning('Configuration must be an object; using defaults.')
        data = {}
    seconds = integer(data, 'level_max_time', 180, 10, 3600)
    raw_levels = data.get('levels', data.get('level'))
    if not isinstance(raw_levels, list):
        logging.warning('levels: using ten default levels.')
        raw_levels = []
    if not 10 <= len(raw_levels) <= 50:
        logging.warning('levels: normalizing level count to 10..50.')
    raw_levels = (raw_levels + [{}] * max(0, 10 - len(raw_levels)))[:50]
    levels = []
    for raw in raw_levels:
        if not isinstance(raw, dict):
            logging.warning('Invalid level entry; using defaults.')
            raw = {}
        levels.append(LevelConfig(
            integer(raw, 'width', 19, 10, 35),
            integer(raw, 'height', 15, 10, 25),
            integer(raw, 'level_max_time', seconds, 10, 3600)))
    filename = data.get('highscore_filename', 'highscores.json')
    if (not isinstance(filename, str) or not filename.strip()
            or '\0' in filename):
        logging.warning('highscore_filename: using highscores.json.')
        filename = 'highscores.json'
    score_path = Path(filename).expanduser()
    if not score_path.is_absolute():
        score_path = path.resolve().parent / score_path
    return Config(
        tuple(levels), score_path,
        integer(data, 'lives', 3, 1, 99),
        integer(data, 'points_per_pacgum', 10, 0, 10000),
        integer(data, 'points_per_super_pacgum', 50, 0, 10000),
        integer(data, 'points_per_ghost', 200, 0, 10000),
        integer(data, 'seed', 42, 1, 2147483647))
