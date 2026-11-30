"""Validated top-ten storage with atomic replacement."""

from dataclasses import asdict, dataclass
import json
import logging
import os
from pathlib import Path
import tempfile


@dataclass(frozen=True)
class Entry:
    """One validated leaderboard row."""

    name: str
    score: int


def valid_name(name: str) -> bool:
    """Accept one to ten ASCII letters, digits and spaces, not blank."""
    return (1 <= len(name) <= 10 and bool(name.strip())
            and all(c.isascii() and (c.isalnum() or c == ' ') for c in name))


class ScoreStore:
    """Load at startup and commit only successfully saved leaderboards."""

    def __init__(self, path: Path) -> None:
        """Read existing scores, recovering from missing or corrupt files."""
        self.path = path
        self.entries: tuple[Entry, ...] = ()
        try:
            with path.open(encoding='utf-8') as stream:
                data = json.load(stream)
            if not isinstance(data, list):
                raise ValueError('Expected a list of scores.')
            entries = []
            for row in data:
                if (isinstance(row, dict)
                        and isinstance(row.get('name'), str)
                        and valid_name(row['name'])
                        and type(row.get('score')) is int and row['score'] >= 0):
                    entries.append(Entry(row['name'], row['score']))
                else:
                    logging.warning('Ignoring invalid highscore row.')
            self.entries = tuple(sorted(entries, key=lambda e: -e.score)[:10])
        except FileNotFoundError:
            pass
        except (OSError, ValueError, UnicodeError) as exc:
            logging.warning('Cannot load highscores: %s', exc)

    def add(self, name: str, score: int) -> None:
        """Save a score or raise a retryable validation/file error."""
        if not valid_name(name):
            raise ValueError('Use 1-10 letters, digits or spaces.')
        if type(score) is not int or score < 0:
            raise ValueError('Score must be a non-negative integer.')
        entries = sorted((*self.entries, Entry(name.strip(), score)),
                         key=lambda e: -e.score)[:10]
        temporary: Path | None = None
        try:
            self.path.parent.mkdir(parents=True, exist_ok=True)
            with tempfile.NamedTemporaryFile(
                    mode='w', encoding='utf-8', dir=self.path.parent,
                    prefix='.scores-', delete=False) as stream:
                temporary = Path(stream.name)
                json.dump([asdict(e) for e in entries], stream, indent=2)
                stream.flush()
                os.fsync(stream.fileno())
            os.replace(temporary, self.path)
            self.entries = tuple(entries)
        finally:
            if temporary is not None:
                temporary.unlink(missing_ok=True)
