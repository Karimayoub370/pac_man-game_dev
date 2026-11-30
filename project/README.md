*This project has been created as part of the 42 curriculum by aykarim and Salah (42 login to confirm).*

# PAC / MAZE

## Description

A desktop Pac-Man game in Python 3.10+, built with the supplied **MLX 2.2**
graphics library and the assigned **mazegenerator 2.1.0** package. Clear ten
mazes, evade four pursuing ghosts, collect power pellets, and save a local
highscore. The first maze is reproducible; later mazes use fresh random seeds.

All game code, tooling, documentation, tests and build output live in this
`project/` directory. The pre-existing sibling `../pac_man/` and
`../A-maze-ing/` directories remain historical prototypes/reference work and are
not imported by this game. The subject is `../design/en.subject.pdf`, version 1.5.

## Instructions

Supported supplied binary target: **Linux x86_64**, Python 3.10+, X11 or
XWayland, a Vulkan driver, and the native MLX dependencies listed in [mlx.md](mlx.md).

From the repository root, first enter `project/`:

```sh
cd project
make install                 # offline; creates .venv from the supplied wheels
make run                     # uses config.json
# Equivalent, with the venv activated:
. .venv/bin/activate
python3 pac-man.py config.json
```

For the Fedora MLX binary use `MLX_DISTRO=fedora make install`. The offline
installer reads the original wheels from `../maze/` in the repository (or
`maze/` in an extracted release). It does not require pip or network access. It preserves the original
wheel contents. With pip available, normal wheel installation is also supported:

```sh
.venv/bin/python -m pip install ../maze/mazegenerator-2.1.0-py3-none-any.whl
.venv/bin/python -m pip install ../maze/mlx-2.2/ubuntu/mlx-2.2-py3-none-any.whl
```

The command accepts exactly one `.json` file. Unreadable/malformed files produce
a short error and nonzero exit, without a Python traceback. Recoverable invalid
values are replaced/clamped with warnings.

### Controls

| Screen | Controls |
| --- | --- |
| Main menu | Up/Down or W/S to choose; Enter to select; Escape to exit |
| Game | Arrows or WASD to move; P or Escape to pause |
| Pause | P/Enter/Escape to resume; M to abandon and return to menu |
| Highscores / instructions | Enter or Escape to go back |
| Victory / defeat | Type name; Backspace to edit; Enter to save; Escape to skip |
| Evaluation | C toggles cheats; I invincibility; F freeze; N skip; L extra life; B speed |

Eat all normal **and** power pellets to advance. Power lasts eight simulation
seconds and refreshes on another power pellet. Eaten ghosts return to their
corners after five seconds. Contact costs one life; respawn grants two seconds
of protection. Timeout ends the run. Score and lives persist across levels.
Losing focus pauses the game. Movement is discrete cell-by-cell with queued
turns; the player mouth animates while playing.

### Development and packaging

```sh
make debug                   # pdb with the configured JSON file
make clean                   # generated caches only
# In an environment with pip:
.venv/bin/python -m pip install -r requirements-dev.txt
. .venv/bin/activate
make lint
make lint-strict
make test                    # retained 28-test regression suite
make package
```

Lint includes the game and packaging/install tooling in this directory. It
excludes vendor code, environments, distributions and the retained verification
harnesses (which are run separately by `make test`).
`make lint` runs the exact commands requested in the subject.

`make package` creates `dist/pac-maze-linux-x86_64.tar.gz`, containing source,
original dependency wheels, default config, instructions and `play.sh`. Extract
it into a writable directory and run `./play.sh`; first launch installs offline.
This is an installable Python distribution, **not** a standalone binary: the
recipient needs Python and the listed native libraries. No pip/network is
needed to launch it.

Publishing and a clean-machine download test remain release tasks. No itch.io
or Steam upload has been made. See [release checklist](project_management/STATUS.md).

## Configuration

JSON supports whole-line comments beginning with `#` after optional whitespace.
A literal `#` inside a JSON string is preserved. Unknown keys are ignored.
`levels` is an array of objects; `level` is accepted as an alias. Missing levels
are padded with defaults to ten; more than fifty are truncated. Missing or
invalid known numeric values produce warnings. Boolean values are not integers
for validation purposes.

| Key | Default | Accepted values / behavior |
| --- | --- | --- |
| `highscore_filename` | `highscores.json` | Nonempty path; relative to config's directory; `~` expanded |
| `levels` | ten default levels | 10–50 entries after normalization |
| `levels[].width` | 19 | Integer clamped to 10–35 cells |
| `levels[].height` | 15 | Integer clamped to 10–25 cells |
| `level_max_time` | 180 | Integer clamped to 10–3600 seconds |
| `levels[].level_max_time` | global time | Same range; per-level override |
| `lives` | 3 | Integer clamped to 1–99 |
| `points_per_pacgum` | 10 | Integer clamped to 0–10000 |
| `points_per_super_pacgum` | 50 | Integer clamped to 0–10000 |
| `points_per_ghost` | 200 | Integer clamped to 0–10000 |
| `seed` | 42 | Integer clamped to 1–2147483647; first level only |

All reachable corridor cells except the starting cell and four power corners
receive normal pellets. The subject's suggested `pacgum` count is deliberately
not used, so sparse configurations cannot make most corridors empty. A valid
JSON document with a non-object root falls back to defaults; malformed JSON
cannot be recovered and stops startup.

## Highscore

`ScoreStore` loads a JSON list at startup and keeps the top ten by descending
score. Names contain 1–10 ASCII letters, digits or spaces and cannot be blank.
Scores must be non-negative integers. Equal scores retain insertion order.
Missing files yield an empty board; corrupt data is warned about and invalid
rows are ignored. New results are written to a temporary sibling, flushed, and
atomically replaced. A failed write preserves the previous board and the UI
allows retrying. This small local format is inspectable and requires no server.

A terminal screen accepts a score once, then returns to the menu. Abandoned
runs and explicit skips are not saved. Cheat-assisted scores are included in
this local evaluation leaderboard. MLX's column-zero keysym lookup means names
typed in the UI are normally lowercase; this is not an IME text editor.

## Maze Generation

Only `pacman/maze.py` imports the assigned `mazegenerator` wheel.
It calls `MazeGenerator(size=(width, height), perfect=False, seed=seed)` and
reads `.maze`. The constructor already generates a maze. The unrelated
`A-maze-ing/mazegen` implementation is never used.

Walls are N=1, E=2, S=4, W=8 in `maze[y][x]`. The adapter copies the grid into
immutable tuples and validates dimensions, masks, shared walls, connected
corridors and four reachable corners. All movement requires mutually open,
in-bounds edges. Decorative mask-15 cells are excluded; the player starts at
the reachable cell nearest the center. The generator's global random state is
saved/restored; the engine uses a private RNG. Positive seeds avoid the wheel's
zero/negative-seed nondeterminism. The supplied package is not patched.

## Implementation

The engine updates in fixed 1/60-second steps, capped at 250 ms per rendered
frame after a stall. Player movement is approximately 6.7 cells/second, ghost
movement approximately 4.3 cells/second. Requested directions are buffered
until legal. A BFS distance field drives ghost chasing/fleeing. Timed respawn
removes captured ghosts from collisions.

Per-step order: timeout, timer decrement, player move, pellet collection,
ghost movement, contact, completion. This permits a power pellet to protect the
player on the same step. Shared destinations and opposite edge crossings count
as contact. Only one life is lost in a step. Pause stops all simulation timers.

MLX presents an opaque framebuffer, generated with a small Python rasterizer.
The renderer draws walls, pellets, animated Pac-Man, four colored ghosts,
edible/expiry cues and screen overlays. MLX draws the text. No external art
assets or unsupported graphics functions are required.

## General Software Architecture

| Module | Responsibility |
| --- | --- |
| `app.py` | Argument validation, startup and error boundary |
| `config.py` | Comment-aware parsing, safe defaults, immutable settings |
| `maze.py` | External generator adapter, graph and BFS |
| `engine.py` | Actors, items, collisions, states, cheats, immutable snapshots |
| `scores.py` | Validation, persistence, atomic leaderboard replacement |
| `canvas.py` | Clipped rectangles/disks and negotiated pixel format |
| `renderer.py` | Maze layout, HUD, menus and terminal screens |
| `window.py` | MLX allocation, callbacks, input routing, clock and cleanup |

The engine has no graphics imports and accepts a maze provider for headless
testing. The UI consumes detached `Snapshot` objects. `Window` owns native
pointers and destroys them after the event loop exits. `mlx.md` explains the
binding and the source-level details behind these choices.

## Project Management

The design folder proposes Ayoub/backend and Salah/frontend roles over six
weeks. [Project status and acceptance evidence](project_management/STATUS.md)
maps this implementation to the subject and records tests, choices and remaining
work. Those planned roles are not presented as historical human contributions
to code generated during this session. Salah's exact 42 login still needs to be
filled in on this README's first line; `aykarim` comes from the existing repo.

## Resources

Primary local references:

- `../design/en.subject.pdf`: Pacman subject v1.5.
- `../design/explain.pdf`, `../design/ayoub.md`, `../design/salah.md`: learning/implementation guides.
- `../design/task_division.excalidraw`, design weekly-plan screenshot: proposed team organization.
- MLX's supplied `src/mlx.h`, ctypes wrapper, C source, manuals and samples.
- The assigned generator wheel's implementation (its actual constructor takes `size`).

Further study: Python's standard-library documentation for `json`, `dataclasses`,
`collections.deque`, `time`, `tempfile` and `os.replace`. The supplied MLX source
is the reference for this binding, since older MiniLibX examples differ.

AI was used in this session to inspect the specification and dependencies,
implement the new game/tooling, write documentation, and run automated checks.
The team must review, understand and take responsibility for generated code;
human peer review and defense rehearsal are still pending.
