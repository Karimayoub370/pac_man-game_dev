"""The only module importing MLX: lifecycle, callbacks and presentation."""

import logging
import os
import time
from typing import Any

from mlx import Mlx

from .canvas import Canvas
from .engine import Engine
from .renderer import Renderer
from .scores import ScoreStore

DIRECTION_KEYS = {65362: 0, 119: 0, 65363: 1, 100: 1,
                  65364: 2, 115: 2, 65361: 3, 97: 3}
CHEAT_KEYS = {99: 'toggle', 105: 'invincible', 102: 'freeze',
              110: 'skip', 108: 'life', 98: 'speed'}


def text_color(rgb: int) -> int:
    """Pack RGBA tint bytes for this version's Vulkan text shader."""
    return (0xFF000000 | ((rgb & 255) << 16)
            | (rgb & 0xFF00) | ((rgb >> 16) & 255))


class Window:
    """Run a keyboard-operated desktop game using the bundled MLX 2.2."""

    def __init__(self, engine: Engine, scores: ScoreStore) -> None:
        """Set up Python state before allocating any native resources."""
        self.engine, self.scores = engine, scores
        self.mlx: Any = None
        self.context: Any = None
        self.window: Any = None
        self.image: Any = None
        self.buffer: Any = None
        self.renderer: Renderer | None = None
        self.selection = 0
        self.view = 'menu'
        self.name = ''
        self.message = ''
        self.held: set[int] = set()
        self.animation = 0.0
        self.last = time.monotonic()
        self.failed = False

    def run(self) -> int:
        """Allocate resources, run the native loop and release in order."""
        if not os.environ.get('DISPLAY'):
            raise RuntimeError('MLX needs an X11 display (or XWayland).')
        try:
            self.mlx = Mlx()
            self.context = self.mlx.mlx_init()
            if not self.context:
                raise RuntimeError('MLX initialization failed; check X11/Vulkan.')
            self.window = self.mlx.mlx_new_window(
                self.context, 900, 720, 'PAC / MAZE - MLX 2.2')
            if not self.window:
                raise RuntimeError('Cannot create the MLX window.')
            self.image = self.mlx.mlx_new_image(self.context, 900, 720)
            if not self.image:
                raise RuntimeError('Cannot allocate the MLX framebuffer.')
            self.buffer, bpp, stride, fmt = self.mlx.mlx_get_data_addr(self.image)
            if bpp != 32 or fmt not in (0, 1):
                raise RuntimeError('Unsupported MLX image format.')
            self.renderer = Renderer(Canvas(900, 720, stride, fmt))
            self.mlx.mlx_hook(self.window, 2, 1, self._press, None)
            self.mlx.mlx_hook(self.window, 3, 2, self._release, None)
            self.mlx.mlx_hook(self.window, 17, 0, self._close, None)
            self.mlx.mlx_hook(self.window, 10, 1 << 21, self._blur, None)
            self.mlx.mlx_loop_hook(self.context, self._frame, None)
            self.last = time.monotonic()
            self.mlx.mlx_loop(self.context)
            return int(self.failed)
        finally:
            if self.image:
                self.buffer = None
                self.mlx.mlx_destroy_image(self.context, self.image)
                self.image = None
            if self.window:
                self.mlx.mlx_destroy_window(self.context, self.window)
                self.window = None
            if self.context:
                self.mlx.mlx_release(self.context)
                self.context = None

    def _close(self, param: object) -> None:
        """Request loop exit; free native objects only after it returns."""
        self.mlx.mlx_loop_exit(self.context)

    def _release(self, key: int, param: object) -> None:
        """Track releases to prevent repeated menu and cheat actions."""
        self.held.discard(key)

    def _blur(self, param: object) -> None:
        """Pause on focus loss and discard stuck held keys."""
        self.held.clear()
        self.engine.pause()

    def _press(self, key: int, param: object) -> None:
        """Keep Python exceptions from escaping a ctypes callback."""
        if key in self.held:
            return
        self.held.add(key)
        try:
            self._key(key)
        except Exception as exc:
            self.message = str(exc)
            logging.error('%s', exc)

    def _key(self, key: int) -> None:
        """Route input to the current screen before interpreting commands."""
        status = self.engine.status
        self.message = ''
        if status in ('victory', 'game_over'):
            if key == 65307:
                self.engine.return_to_menu()
                self.name = ''
            elif key == 65288:
                self.name = self.name[:-1]
            elif key == 65293:
                self.scores.add(self.name, self.engine.score)
                self.name = ''
                self.engine.return_to_menu()
            elif 32 <= key < 127 and len(self.name) < 10:
                char = chr(key)
                if char.isalnum() or char == ' ':
                    self.name += char
            return
        if status in ('playing', 'paused'):
            if key in (112, 65307) or (status == 'paused' and key == 65293):
                if status == 'playing':
                    self.engine.pause()
                else:
                    self.engine.resume()
            elif status == 'paused' and key == 109:
                self.engine.return_to_menu()
            elif key in CHEAT_KEYS:
                self.engine.apply_cheat(CHEAT_KEYS[key])
            elif key in DIRECTION_KEYS:
                self.engine.handle_input(DIRECTION_KEYS[key])
            return
        if self.view != 'menu':
            if key in (65307, 65293):
                self.view = 'menu'
            return
        if key in (65362, 119):
            self.selection = (self.selection - 1) % 4
        elif key in (65364, 115):
            self.selection = (self.selection + 1) % 4
        elif key == 65307:
            self._close(None)
        elif key == 65293:
            if self.selection == 0:
                self.engine.start_game()
            elif self.selection == 1:
                self.view = 'scores'
            elif self.selection == 2:
                self.view = 'instructions'
            else:
                self._close(None)

    def _frame(self, param: object) -> None:
        """Update at a bounded rate, synchronize the image and present it."""
        try:
            now = time.monotonic()
            elapsed = now - self.last
            if elapsed < 1 / 60:
                time.sleep(min(0.002, 1 / 60 - elapsed))
                return
            self.last = now
            try:
                self.engine.update(elapsed)
            except Exception as exc:
                self.engine.return_to_menu()
                self.message = f'Level error: {exc}'
                logging.error('%s', self.message)
            if self.engine.status == 'playing':
                self.animation += min(elapsed, 0.25)
            assert self.renderer is not None
            labels = [f'{i + 1:2}. {e.name:10} {e.score:8}'
                      for i, e in enumerate(self.scores.entries)]
            texts = self.renderer.draw(
                self.engine.get_state(), self.view, self.selection,
                self.name, labels, self.message, self.animation)
            self.mlx.mlx_sync(self.context, 1, self.image)
            self.buffer[:] = self.renderer.canvas.data
            self.mlx.mlx_put_image_to_window(
                self.context, self.window, self.image, 0, 0)
            for x, y, color, text in texts:
                self.mlx.mlx_string_put(self.context, self.window,
                                        x, y, text_color(color), text)
        except Exception as exc:
            logging.error('Rendering failed: %s', exc)
            self.failed = True
            self._close(None)
