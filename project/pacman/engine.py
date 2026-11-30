"""Display-independent, fixed-step game rules and state transitions."""

from dataclasses import dataclass
import math
import random
from typing import Callable

from .config import Config
from .maze import Cell, DIRECTIONS, Maze, generate


@dataclass
class Ghost:
    """A ghost's current cell, home corner and respawn timer."""

    cell: Cell
    home: Cell
    respawn: float = 0.0


@dataclass(frozen=True)
class Snapshot:
    """Detached immutable data consumed by the renderer."""

    status: str
    maze: Maze | None
    player: Cell
    heading: int
    ghosts: tuple[tuple[Cell, float], ...]
    pellets: frozenset[Cell]
    powers: frozenset[Cell]
    score: int
    lives: int
    level: int
    time_left: float
    power_left: float
    cheats: bool
    invincible: bool
    frozen: bool
    fast: bool


class Engine:
    """Own gameplay; graphics and wall-clock access stay outside this class."""

    def __init__(self, config: Config,
                 provider: Callable[[int, int, int], Maze] = generate) -> None:
        """Inject configuration and an optional fixture maze provider."""
        self.config = config
        self.provider = provider
        self.rng = random.Random()
        self.status = 'menu'
        self.maze: Maze | None = None
        self.player: Cell = (0, 0)
        self.heading = 1
        self.requested = 1
        self.ghosts: list[Ghost] = []
        self.pellets: set[Cell] = set()
        self.powers: set[Cell] = set()
        self.score = 0
        self.lives = config.lives
        self.level = 0
        self.time_left = 0.0
        self.power_left = 0.0
        self.grace = 0.0
        self.cheats = False
        self.invincible = False
        self.frozen = False
        self.fast = False
        self.accumulator = 0.0
        self.player_clock = 0.0
        self.ghost_clock = 0.0

    def start_game(self) -> None:
        """Reset a run; failed generation leaves the main menu usable."""
        self.status = 'menu'
        self.score, self.lives, self.level = 0, self.config.lives, 0
        self.cheats = self.invincible = self.frozen = self.fast = False
        self._load_level()

    def _load_level(self) -> None:
        """Assemble a level transactionally from the external provider."""
        config = self.config.levels[self.level]
        seed = (self.config.seed if self.level == 0
                else self.rng.randint(1, 2147483647))
        maze = self.provider(config.width, config.height, seed)
        self.maze = maze
        self.powers = set(maze.corners)
        self.pellets = set(maze.cells) - self.powers - {maze.spawn}
        self.time_left = float(config.seconds)
        self.accumulator = 0.0
        self._respawn()
        self.status = 'playing'

    def _respawn(self) -> None:
        """Restore actors and give brief protection without restoring dots."""
        assert self.maze is not None
        self.player = self.maze.spawn
        self.ghosts = [Ghost(corner, corner) for corner in self.maze.corners]
        self.heading = self.requested = 1
        self.power_left = 0.0
        self.grace = 2.0
        self.player_clock = self.ghost_clock = 0.0

    def handle_input(self, direction: int) -> None:
        """Buffer a turn until its passage becomes available."""
        if self.status == 'playing' and 0 <= direction < 4:
            self.requested = direction

    def pause(self) -> None:
        """Freeze all simulation clocks."""
        if self.status == 'playing':
            self.status = 'paused'

    def resume(self) -> None:
        """Resume without consuming time spent paused."""
        if self.status == 'paused':
            self.status = 'playing'

    def return_to_menu(self) -> None:
        """Abandon an active run or leave a terminal screen."""
        self.status = 'menu'
        self.accumulator = 0.0

    def advance(self) -> None:
        """Keep score and lives, advancing or finishing the final level."""
        if self.level + 1 == len(self.config.levels):
            self.status = 'victory'
            return
        self.level += 1
        try:
            self._load_level()
        except Exception:
            self.status = 'menu'
            raise

    def apply_cheat(self, action: str) -> None:
        """Gate evaluation controls behind a visible cheat toggle."""
        if self.status not in ('playing', 'paused'):
            return
        if action == 'toggle':
            self.cheats = not self.cheats
            if not self.cheats:
                self.invincible = self.frozen = self.fast = False
        elif self.cheats:
            if action == 'invincible':
                self.invincible = not self.invincible
            elif action == 'freeze':
                self.frozen = not self.frozen
            elif action == 'speed':
                self.fast = not self.fast
            elif action == 'life':
                self.lives += 1
            elif action == 'skip':
                self.advance()

    def update(self, delta_time: float) -> None:
        """Advance in 1/60-second steps, capping long stalls to 250 ms."""
        if self.status != 'playing' or not math.isfinite(delta_time):
            return
        self.accumulator += max(0.0, min(delta_time, 0.25))
        while self.accumulator + 1e-9 >= 1 / 60:
            self.accumulator -= 1 / 60
            self._step(1 / 60)
            if self.status != 'playing' or self.accumulator < 0:
                break

    def _step(self, dt: float) -> None:
        """Resolve timers, movement, pickups, contact, then completion."""
        assert self.maze is not None
        self.time_left = max(0.0, self.time_left - dt)
        if self.time_left <= 1e-9:
            self.status = 'game_over'
            return
        self.power_left = max(0.0, self.power_left - dt)
        self.grace = max(0.0, self.grace - dt)
        for ghost in self.ghosts:
            ghost.respawn = max(0.0, ghost.respawn - dt)
        previous = self.player
        self.player_clock += dt
        if self.player_clock + 1e-9 >= (0.075 if self.fast else 0.15):
            self.player_clock = 0.0
            self._move_player()
        self._collect()
        old_ghosts = [ghost.cell for ghost in self.ghosts]
        if not self.frozen:
            self.ghost_clock += dt
            if self.ghost_clock + 1e-9 >= 0.23:
                self.ghost_clock = 0.0
                self._move_ghosts()
        for ghost, old in zip(self.ghosts, old_ghosts):
            contact = (ghost.cell == self.player
                       or (old == self.player and ghost.cell == previous))
            if ghost.respawn > 0 or not contact:
                continue
            if self.power_left > 0:
                self.score += self.config.points_per_ghost
                ghost.cell, ghost.respawn = ghost.home, 5.0
            elif not self.invincible and self.grace <= 0:
                self.lives -= 1
                if self.lives == 0:
                    self.status = 'game_over'
                else:
                    self._respawn()
                return
        if not self.pellets and not self.powers:
            self.advance()

    def _move_player(self) -> None:
        """Use the queued turn if legal; otherwise keep the old heading."""
        assert self.maze is not None
        neighbors = self.maze.neighbors(self.player)
        for direction in (self.requested, self.heading):
            dx, dy, _, _ = DIRECTIONS[direction]
            target = (self.player[0] + dx, self.player[1] + dy)
            if target in neighbors:
                self.player, self.heading = target, direction
                return

    def _collect(self) -> None:
        """Consume each dot once; another power pellet refreshes 8 seconds."""
        if self.player in self.pellets:
            self.pellets.remove(self.player)
            self.score += self.config.points_per_pacgum
        if self.player in self.powers:
            self.powers.remove(self.player)
            self.score += self.config.points_per_super_pacgum
            self.power_left = 8.0

    def _move_ghosts(self) -> None:
        """Chase by graph distance, flee while edible, vary equal choices."""
        assert self.maze is not None
        distances = self.maze.distances(self.player)
        for ghost in self.ghosts:
            if ghost.respawn > 0:
                continue
            choices = self.maze.neighbors(ghost.cell)
            self.rng.shuffle(choices)
            ghost.cell = sorted(choices, key=lambda c: distances[c],
                                reverse=self.power_left > 0)[0]

    def get_state(self) -> Snapshot:
        """Return an immutable snapshot with no mutable engine containers."""
        return Snapshot(
            self.status, self.maze, self.player, self.heading,
            tuple((g.cell, g.respawn) for g in self.ghosts),
            frozenset(self.pellets), frozenset(self.powers), self.score,
            self.lives, self.level + 1, self.time_left, self.power_left,
            self.cheats, self.invincible, self.frozen, self.fast)
