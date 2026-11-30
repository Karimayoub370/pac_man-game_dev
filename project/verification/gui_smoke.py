from pathlib import Path
import sys
import time
sys.path.insert(0, str(Path.cwd()))
from pacman.config import load_config
from pacman.engine import Engine
from pacman.scores import ScoreStore
from pacman.window import Window

ARTIFACTS = Path('dist/verification')
ARTIFACTS.mkdir(parents=True, exist_ok=True)

class Smoke(Window):
    def __init__(self):
        super().__init__(Engine(load_config(Path('config.json'))), ScoreStore(ARTIFACTS / 'smoke-scores.json'))
        self.started = time.monotonic()
        self.stage = 0
    def _frame(self, param):
        elapsed = time.monotonic() - self.started
        if elapsed > 0.4 and self.stage == 0:
            from pac_capture import capture
            capture(ARTIFACTS / 'menu.png')
            self._key(65293)
            self.stage = 1
        if elapsed > 1.0 and self.stage == 1:
            self.engine.apply_cheat('toggle')
            self.engine.apply_cheat('freeze')
            self.stage = 2
        if elapsed > 2.0 and self.stage == 2:
            from pac_capture import capture
            capture(ARTIFACTS / 'game.png')
            self._key(112)
            assert self.engine.status == 'paused'
            self.stage = 3
        if elapsed > 2.5 and self.stage == 3:
            self._key(65293)
            self.stage = 4
        if elapsed > 3 and self.stage == 4:
            for _ in range(10): self.engine.apply_cheat('skip')
            assert self.engine.status == 'victory'
            for char in 'smoke': self._key(ord(char))
            self._key(65293)
            assert self.engine.status == 'menu'
            assert self.scores.entries[0].name == 'smoke'
            self.stage = 5
        if elapsed > 4:
            print('GUI loop / gameplay / pause / victory / save / cleanup smoke passed')
            self._close(None)
            return
        super()._frame(param)

raise SystemExit(Smoke().run())
