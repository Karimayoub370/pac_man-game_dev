# Ayoub · Backend learning and implementation guide

Use [the project subject, v1.5](en.subject.pdf) as the specification. Read III for quality rules, V for inputs and storage, and VI for gameplay. The current launcher checks argument count and calls a parser that prints filtered text. Start by returning validated configuration to the launcher, then build a headless engine. Use the [Salah guide](salah.md) to plan the handoff.

## Phase 1 · Architecture and shared interface

### BE-01 · Project architecture

**Learn.** Read “A First Look at Classes” in the Python tutorial, then study dataclass fields, `frozen=True`, and `default_factory`. Use a dataclass for structured values and classes with methods for objects that own behavior. [Python classes](https://docs.python.org/3.10/tutorial/classes.html#a-first-look-at-classes) · [dataclasses](https://docs.python.org/3.10/library/dataclasses.html)

**Apply.** Keep the CLI in `pac-man.py`. Give configuration, maze adaptation, simulation and score storage distinct boundaries. The engine owns mutable gameplay and delivers detached snapshots. A frozen dataclass can still contain a mutable list, so build snapshots from immutable values or copy collections. Pass config, a maze provider and a score store into the engine so tests can use a tiny fixture maze and a temporary score file.

**Check.** Import and exercise the engine with no display initialized. The same fake engine contract lets Salah prototype while maze integration is in progress.

### Shared · Agree on the engine contract

This is a proposed contract to review together before implementation. See the [frontend integration checklist](salah.md#phase-1--contract-and-graphics-approval).

| Method | Behavior |
| --- | --- |
| `start_game() -> None` | Start a fresh run from the menu. Report loading failures through a user-facing error path. |
| `update(delta_time: float) -> None` | Advance active simulation by elapsed seconds. Ignore elapsed time while paused or on a menu. |
| `handle_input(direction: Direction) -> None` | Queue one of `up`, `down`, `left`, `right` while playing. |
| `get_state() -> GameSnapshot` | Return a detached, read-only view for rendering and tests. |
| `pause() -> None`, `resume() -> None` | Transition between playing and paused. |
| `return_to_menu() -> None` | Leave a paused or terminal run. Allow a terminal run to exit after save or explicit skip. |
| `get_highscores() -> tuple[ScoreEntry, ...]` | Return up to ten entries in display order. |
| `submit_score(name: str) -> ActionResult` | Validate and save one score per completed run. Return success or a displayable message. |
| `apply_cheat(action: CheatAction) -> ActionResult` | Toggle cheat mode or apply one enabled cheat. |

A snapshot contains `status` (`menu`, `playing`, `paused`, `victory`, `game_over`), `score`, `lives`, one-based `level`, `time_left` in seconds, maze dimensions and wall geometry, player pose, ghost records, both pellet collections, and active cheat flags. Give ghosts stable IDs and modes (`chase`, `edible`, `respawning`). Keep menu subviews, selection and name drafts in the UI. Agree on a typed result for recoverable errors and share sample snapshots covering normal, paused and terminal states.

Coordinates are zero-based `(x, y)`, with x right and y down. Each cell occupies `[x, x + 1] × [y, y + 1]`. Pellets and actor poses use cell indices, where integer positions mark cell centers for rendering. Wall endpoints use grid intersections, so a cell’s top wall runs from `(x, y)` to `(x + 1, y)`. If you later expose fractional actor poses or a movement fraction, agree on how respawns and level transitions reset interpolation.

## Phase 2 · Configuration and maze

### BE-02 · Configuration parser

**Learn.** Read `Path.open`, `json.loads`, `JSONDecodeError` and Python’s exception handling tutorial. The JSON decoder takes a string and returns Python values. It rejects malformed JSON, and its error can locate a line and column. [pathlib](https://docs.python.org/3.10/library/pathlib.html#pathlib.Path.open) · [json](https://docs.python.org/3.10/library/json.html#json.loads) · [Handling exceptions](https://docs.python.org/3.10/tutorial/errors.html#handling-exceptions)

**Apply.** Keep exactly one JSON path argument to `python3 pac-man.py config.json`. Read UTF-8 inside a context manager. Replace lines whose first non-whitespace character is `#` with blank lines to preserve error positions. A string such as `"scores#1.json"` must survive unchanged. Parse once and pass the result to validation. Treat unreadable or malformed files as startup errors with a clear message and nonzero exit. Keep process exit decisions in the launcher.

**Check.** Exercise no argument, extra arguments, missing and unreadable files, invalid encoding, bad JSON, and a valid file containing a comment line and a literal hash.

### BE-03 · Configuration validation

**Learn.** Study JSON-to-Python type conversion and `isinstance`. Python booleans are a subtype of integers, so reject `true` explicitly when an integer is required. [JSON decoding conversions](https://docs.python.org/3.10/library/json.html#encoders-and-decoders) · [Numeric types](https://docs.python.org/3.10/library/stdtypes.html#numeric-types-int-float-complex)

**Apply.** Require a JSON object as the configuration shape and define a recovery policy for a valid JSON document with the wrong root type, such as warning and using defaults. Normalize known keys into typed settings. Supply defaults for missing or invalid fields, clamp supported numeric ranges, ignore unknown keys and log a useful message with the field and replacement. Validate dimensions against real wheel runs and reject non-finite timer values. Keep at least ten levels after normalization. Document units, defaults and how relative score paths resolve. Section V’s names and example values are suggestions. VI specifies three starting lives as the default behavior.

**Check.** Try an empty object, bad nested level data, too few levels, booleans in numeric fields and negative point values. Change the configuration without editing code, as evaluators will.

### BE-04 · Assigned maze package

**Learn.** Read pip’s local archive install instructions, then inspect the wheel’s `mazegenerator/mazegenerator.py` and its dist-info metadata. The source is the reliable API reference when the metadata examples disagree. [pip install](https://pip.pypa.io/en/stable/cli/pip_install/#examples) · [Assigned wheel archive](mazegenerator-00001.zip)

**Apply.** Extract and install `mazegenerator-2.1.0-py3-none-any.whl` in a virtual environment. The inspected version exports `from mazegenerator import MazeGenerator`. The constructor accepts `size=(width, height), perfect=False, entry_cell=(0, 0), exit_cell=(-1, -1), seed=...` and generates immediately. Read `.maze`; call `.generate(seed=...)` only to regenerate. The metadata’s `width=` and `height=` example differs from the implementation. Positive seeds are deterministic for this wheel. Zero or negative seeds reseed from system randomness, and the wheel uses Python’s module-level random state. Use a separate `random.Random` instance for game randomness. Use a positive fixed seed for level one and randomly selected seeds afterward. Keep wheel-specific behavior behind an adapter and report generator failures cleanly. Rehearse reinstalling the unchanged package.

**Check.** Compare two same-seed, non-square mazes, exercise later-level generation, and test a provider failure. Keep the generator’s `.shortest_path` out of ghost routing because it describes its designated entry and exit.

### BE-05 · Maze representation

**Learn.** Study bitwise AND and BFS. Treat every walkable cell as a graph node and every open passage as an edge. [Python bit operations](https://docs.python.org/3.10/library/stdtypes.html#bitwise-operations-on-integer-types) · [MIT 6.006 BFS lecture](https://ocw.mit.edu/courses/6-006-introduction-to-algorithms-fall-2011/resources/lecture-13-breadth-first-search-bfs/)

**Apply.** The wheel returns `maze[y][x]`, with wall masks N=1, E=2, S=4 and W=8. A mask of `3` closes north and east. Open a move only when the destination is in bounds and both cells agree the shared edge is open. Remember that negative Python indices wrap. Validate shape and reciprocal walls, and emit unique wall segments for rendering. A value of 15 closes every edge, including in the wheel’s decorative center pattern. Identify the playable connected component and pick the nearest reachable cell to the geometric center if the center is blocked. Validate that all four distinct corners and spawn points are reachable before accepting a generated level.

**Check.** Draw a tiny rectangular maze on paper, calculate its masks and compare its legal neighbors and wall segments to the engine’s output.

## Phase 3 · Core simulation

### BE-06 · Player movement

**Learn.** Study accumulated simulation time and fixed steps. A cell step is a logical transition. The renderer can draw intermediate frames between steps. [Fix Your Timestep!](https://gafferongames.com/post/fix_your_timestep/)

**Apply.** Keep current heading and requested heading. At each movement step, prefer the request when legal, otherwise keep moving in the current heading if legal. Stop at closed edges. Advance by bounded substeps so a slow frame cannot jump through a wall or skip a collision. Use the same graph API for player and ghosts.

**Check.** Queue a turn before an intersection, hold a blocked direction, and compare the results for equal elapsed time split across different frame schedules.

### BE-07 · Ghost AI

**Learn.** Follow MIT’s BFS frontier example, then read `deque.append` and `popleft`. BFS computes shortest edge-count distances on an unweighted graph. [MIT 6.006 BFS lecture](https://ocw.mit.edu/courses/6-006-introduction-to-algorithms-fall-2011/resources/lecture-13-breadth-first-search-bfs/) · [collections.deque](https://docs.python.org/3.10/library/collections.html#collections.deque)

**Apply.** Compute a distance map from the player and share it across the four ghosts while that player cell remains current. For chase, choose a legal neighbor with the lowest distance. For edible ghosts, choose one with the highest distance. Use documented tie-breaking and dedicated RNG if desired. A captured ghost enters a respawning state, stays out of collisions until its timer expires, and returns to its own corner. Define its mode from the remaining power timer on return.

**Check.** Find a maze where a wall makes an apparently closer neighbor farther by corridor distance. Verify chase, flee, ties, four distinct spawns and delayed reappearance.

### BE-08 · Collision detection

**Learn.** Study tuple equality and fixed-step state updates. Checking the two endpoints alone misses a player and ghost swapping cells during the same step. [Python sequence comparisons](https://docs.python.org/3.10/library/stdtypes.html#common-sequence-operations) · [Fix Your Timestep!](https://gafferongames.com/post/fix_your_timestep/)

**Apply.** Record old and new cell positions. Detect shared destinations and simultaneous edge swaps during movement substeps. Choose and document an event order, for example pellet pickup before ghost contact so a power pellet reached on that step takes effect immediately. Exclude respawning ghosts and make a fatal contact end the step.

**Check.** Test direct overlap, edge swaps, simultaneous pellet and ghost contact, and two dangerous ghosts hitting on one step.

### BE-09 · Pacgum mechanics

**Learn.** Read the operations on sets. Membership and removal model whether a pellet exists at a particular coordinate and make single-consumption rules straightforward. [Python set types](https://docs.python.org/3.10/library/stdtypes.html#set-types-set-frozenset)

**Apply.** Place normal pellets across most reachable corridors, four super-pacgums at the corners and keep the sets disjoint. Remove a pellet once and route the corresponding score event. Use a simulation countdown for the edible period and document the effect of collecting a second super-pacgum. Agree with Salah on an expiration cue. Decide together how corner pellets count toward completion, then put that decision in the README and review plan.

**Check.** Verify all pellets are reachable, there are four power pellets, revisiting an empty cell scores zero, and pause freezes the edible countdown.

## Phase 4 · Rules and progression

### BE-10 · Scoring system

**Learn.** Study named values with enums and verify outcomes with concise assertions. Route scoring through distinct collection events so configurable awards have one place to change. [Python enum](https://docs.python.org/3.10/library/enum.html) · [unittest assertions](https://docs.python.org/3.10/library/unittest.html#assert-methods)

**Apply and check.** Award the configured normal, super and edible ghost values at the point of successful consumption or capture. Assert the exact cumulative score for a known sequence, that repeated events cannot score twice, and that deaths and level transitions preserve the total.

### BE-11 · Lives and respawn

**Learn.** Read “Instance Objects” for the distinction between per-run state and shared class definitions. Review equality assertions for transition tests. [Python classes](https://docs.python.org/3.10/tutorial/classes.html#instance-objects) · [unittest](https://docs.python.org/3.10/library/unittest.html)

**Apply and check.** Start with three lives under default configuration. Resolve at most one life loss per lethal contact step. Reset the player to the playable center and clear stale input. Decide how ghost positions reset so respawn cannot immediately cost another life. Keep pellets and score on a nonterminal death. Verify the last loss enters game over exactly once.

### BE-12 · Levels and timers

**Learn.** Read `time.monotonic` and the fixed-step accumulator explanation. Wall-clock adjustments should never affect gameplay timers. [Python time](https://docs.python.org/3.10/library/time.html#time.monotonic) · [Fix Your Timestep!](https://gafferongames.com/post/fix_your_timestep/)

**Apply and check.** Set up at least ten levels. Reset maze-local state and the level countdown on advancement while carrying score and lives. Agree on timeout behavior and same-step priority when timeout, a last pellet and a lethal hit coincide. Freeze countdowns on pause, skip through the ordinary advancement path, and end the last level in victory. Test with supplied elapsed time and fixture mazes so tests run without waiting.

### BE-15 · Game state management

**Learn.** Read Python enums and draw a state-transition table. A state machine admits commands according to the current state, which prevents an input from producing effects in the wrong screen. [Python enum](https://docs.python.org/3.10/library/enum.html)

**Apply and check.** Allow menu → playing, playing ↔ paused, playing → victory or game over, and paused or terminal → menu. Centralize transition side effects so starting, advancing, respawning and ending each reset the appropriate data. Test illegal inputs from each state and guarantee that terminal snapshots retain the final score for name entry.

## Phase 5 · Persistence and evaluation controls

### BE-13 · Highscore system

**Learn.** Read `json.load`, `json.dump`, `tempfile.NamedTemporaryFile`, and `os.replace`. Replacing a temporary sibling file after a successful write prevents an interrupted write from truncating the existing leaderboard. [json](https://docs.python.org/3.10/library/json.html) · [tempfile](https://docs.python.org/3.10/library/tempfile.html#tempfile.NamedTemporaryFile) · [os.replace](https://docs.python.org/3.10/library/os.html#os.replace)

**Apply.** Load the leaderboard at startup. Validate saved entries and new submissions. Names have at most ten characters and allow alphanumerics and spaces only. Agree whether those letters and digits are ASCII or Unicode, trim or reject blank names consistently, and accept only non-negative integer scores. Define tie order, sort, cap at ten, and save on successful submission after either ending. Treat a missing file as an empty board, report malformed data and handle write failures with a retryable UI message. Keep the current successful board until replacement succeeds.

**Check.** Save eleven scores, restart, and compare the ordering. Test ties, corrupt input, an unwritable path, invalid names, and repeated submission of the same run.

### BE-14 · Cheat mechanics

**Learn.** Use named enum actions and state-transition tests to distinguish toggles from actions that take effect once. [Python enum](https://docs.python.org/3.10/library/enum.html) · [unittest](https://docs.python.org/3.10/library/unittest.html)

**Apply and check.** Implement the team’s four planned controls. Invincibility guards life loss, freeze suspends ghost movement, extra lives increments once per command, and skip advances via the normal completion logic. Agree on whether freeze also stops ghost respawn timers and whether cheated runs appear on the leaderboard. Expose active flags and action feedback so Salah can render them. Test each command with cheat mode off and on, including skip from the final level and new-run reset.

## Phase 6 · Shared quality, evidence and release

- **Testing and bugs.** Own deterministic tests for config, the adapter, simulation and persistence. Reproduce integration bugs through the public engine methods with a fixed maze, input sequence and expected snapshot. Chapters III and VIII ask for local verification programs and project-management evidence. Keep the acceptance plan and results in the dedicated project-management directory and follow III.3 for the submission treatment of test programs. [unittest discovery](https://docs.python.org/3.10/library/unittest.html#test-discovery)
- **Tooling.** Use Python 3.10+, OOP, type annotations and PEP 257 docstrings. Add `install`, `run`, `debug`, `clean` and `lint` targets. The mandatory lint commands are `flake8 .` and `mypy . --warn-return-any --warn-unused-ignores --ignore-missing-imports --disallow-untyped-defs --check-untyped-defs`. The optional `lint-strict` uses `mypy . --strict` alongside flake8. Ensure `run` supplies a config and `debug` launches via `python -m pdb`. [GNU Make rules](https://www.gnu.org/software/make/manual/html_node/Rules.html) · [Flake8](https://flake8.pycqa.org/en/latest/user/invocation.html) · [mypy flags](https://mypy.readthedocs.io/en/stable/command_line.html) · [PEP 257](https://peps.python.org/pep-0257/) · [pdb](https://docs.python.org/3.10/library/pdb.html)
- **Documentation and project tracking.** Write the config/defaults, highscore, maze, implementation and architecture sections of the English README. With Salah, add Description, Instructions, Resources with AI-use attribution, and Project Management with a link to the dedicated directory. Copy the italicized 42 authorship sentence from Chapter IX as the first line with your real logins. Record planned versus actual progress, decisions, risks, blockers, responsibilities and acceptance outcomes.
- **Release integration.** Keep the packaging script/spec at repo root. Own dependency installation and persistence paths in the packaged game. Confirm the unchanged wheel installs on a clean target and the packaged launcher finds a config and writes scores. Rehearse regenerating the build. Chapter VII calls for a free, unlisted/private release on a public gaming platform, with functional gameplay and minimal in-package controls, options and config instructions. [itch.io creator guide](https://itch.io/docs/creators/getting-started) · [butler](https://itch.io/docs/butler/pushing.html)
