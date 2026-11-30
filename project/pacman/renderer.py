"""Render immutable game snapshots into a software framebuffer."""

import math

from .canvas import Canvas
from .engine import Snapshot

BG = 0x090F23
WHITE = 0xE7EEFF
YELLOW = 0xFFD84D
CYAN = 0x42E8E0
Text = tuple[int, int, int, str]


class Renderer:
    """Compose game geometry, HUD and keyboard-driven screens."""

    def __init__(self, canvas: Canvas) -> None:
        """Use an allocated canvas independent of the graphics library."""
        self.canvas = canvas

    def draw(self, state: Snapshot, view: str, selection: int,
             name: str, scores: list[str], message: str,
             animation: float) -> list[Text]:
        """Build one frame and return text for MLX's built-in font."""
        c = self.canvas
        c.rect(0, 0, c.width, c.height, BG)
        c.rect(24, 24, c.width - 48, 3, CYAN)
        text: list[Text] = [(36, 44, YELLOW, 'PAC / MAZE'),
                            (36, c.height - 28, CYAN,
                             'ARROWS / WASD   |   P pause   |   C cheats')]
        if state.status in ('playing', 'paused'):
            self._world(state, animation)
            text.append((36, 72, WHITE,
                         f'SCORE {state.score}   LIVES {state.lives}   '
                         f'LEVEL {state.level}   TIME {math.ceil(state.time_left)}'))
            if state.cheats:
                text.append((36, c.height - 52, YELLOW,
                             f'CHEATS  I god:{state.invincible}  '
                             f'F freeze:{state.frozen}  N skip  L life  '
                             f'B fast:{state.fast}'))
            elif state.power_left > 0:
                text.append((36, c.height - 52, CYAN,
                             f'POWER {state.power_left:.1f}s - chase the ghosts!'))
            if state.status == 'paused':
                c.rect(150, 210, c.width - 300, 200, 0x182343)
                text.extend([(190, 245, YELLOW, 'PAUSED'),
                             (190, 295, WHITE, 'P / Enter  Resume'),
                             (190, 335, WHITE, 'M  Return to main menu')])
        elif state.status in ('victory', 'game_over'):
            title = ('ALL LEVELS CLEAR! WELL PLAYED.'
                     if state.status == 'victory' else 'GAME OVER')
            text.extend([(80, 150, YELLOW, title),
                         (80, 200, WHITE, f'FINAL SCORE  {state.score}'),
                         (80, 260, CYAN, 'Your name (1-10 letters / digits):'),
                         (80, 310, YELLOW, name + '_'),
                         (80, 365, WHITE, 'Enter saves   Backspace edits'),
                         (80, 405, WHITE, 'Esc skips saving')])
        elif view == 'instructions':
            lines = ['HOW TO PLAY', 'Eat every dot, including all four power dots.',
                     'Arrows / WASD: move. Turns wait for an open corridor.',
                     'Power dots: ghosts flee and are edible for 8 seconds.',
                     'Ghosts return home 5 seconds after being eaten.',
                     'P / Esc: pause. Timeout ends the run.',
                     'C: enable cheats. I: invincible. F: freeze ghosts.',
                     'N: skip level. L: extra life. B: double speed.',
                     'Cheated scores are included in this local leaderboard.',
                     'Esc / Enter: back']
            text.extend((60, 120 + i * 42, WHITE, line)
                        for i, line in enumerate(lines))
        elif view == 'scores':
            text.append((60, 115, YELLOW, 'TOP TEN / LOCAL LEGENDS'))
            text.extend((80, 165 + i * 34, WHITE, line)
                        for i, line in enumerate(scores or ['No scores yet.']))
            text.append((80, 540, CYAN, 'Esc / Enter: back'))
        else:
            text.extend([(60, 110, YELLOW, 'TEN MAZES. FOUR GHOSTS. ONE RUN.'),
                         (60, 150, WHITE, 'Collect. Escape. Repeat.')])
            for i, label in enumerate(('Start game', 'View highscores',
                                       'Instructions', 'Exit')):
                y = 220 + i * 55
                if i == selection:
                    c.rect(48, y - 8, 330, 40, 0x243657)
                text.append((65, y, YELLOW if i == selection else WHITE,
                             ('> ' if i == selection else '  ') + label))
            text.append((430, 215, CYAN, 'HIGHSCORES'))
            text.extend((430, 255 + i * 27, WHITE, line)
                        for i, line in enumerate(scores or ['Be the first!']))
            text.append((60, 530, CYAN, 'Up / Down to choose. Enter to play.'))
        if message:
            text.append((36, c.height - 76, YELLOW, message[:85]))
        return text

    def _world(self, state: Snapshot, animation: float) -> None:
        """Fit rectangular mazes to the window with visible walls and actors."""
        maze = state.maze
        if maze is None:
            return
        c = self.canvas
        tile = min((c.width - 64) // maze.width,
                   (c.height - 210) // maze.height)
        ox, oy = (c.width - tile * maze.width) // 2, 110
        for y, row in enumerate(maze.grid):
            for x, mask in enumerate(row):
                px, py = ox + x * tile, oy + y * tile
                if mask == 15:
                    c.rect(px, py, tile, tile, 0x142440)
                if mask & 1 or y == 0:
                    c.rect(px, py, tile + 2, 2, 0x3688FF)
                if mask & 8 or x == 0:
                    c.rect(px, py, 2, tile + 2, 0x3688FF)
                if y == maze.height - 1:
                    c.rect(px, py + tile, tile + 2, 2, 0x3688FF)
                if x == maze.width - 1:
                    c.rect(px + tile, py, 2, tile + 2, 0x3688FF)
        for collection, radius in ((state.pellets, 2), (state.powers, 5)):
            for x, y in collection:
                c.circle(ox + x * tile + tile // 2,
                         oy + y * tile + tile // 2, radius, YELLOW)
        radius = max(3, tile // 2 - 4)
        for i, (cell, respawn) in enumerate(state.ghosts):
            if respawn > 0:
                continue
            px = ox + cell[0] * tile + tile // 2
            py = oy + cell[1] * tile + tile // 2
            color = (0xFF596E, 0xF391D4, CYAN, 0xFFAE54)[i]
            if state.power_left > 0:
                color = (WHITE if state.power_left < 2
                         and int(animation * 6) % 2 else 0x355FFF)
            c.circle(px, py - 2, radius, color)
            c.rect(px - radius, py, radius * 2 + 1, radius, color)
            for dx in (-radius // 2, radius // 2):
                c.circle(px + dx, py - 2, 2, WHITE)
                c.circle(px + dx, py - 2, 1, BG)
            if state.power_left > 0:
                c.rect(px - 3, py + 4, 6, 1, WHITE)
        x, y = state.player
        mouth = 0.15 + 0.45 * abs(math.sin(animation * 10))
        c.circle(ox + x * tile + tile // 2, oy + y * tile + tile // 2,
                 radius, YELLOW, state.heading, mouth)
