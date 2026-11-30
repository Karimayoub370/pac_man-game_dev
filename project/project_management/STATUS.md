# Implementation and acceptance record

Date: 2026-11-30. Source of truth: `../../design/en.subject.pdf` (Pacman v1.5).

## Design inputs and repository decisions

- Subject: CLI, comment-aware JSON, external imperfect maze generator, ten or
  more levels, four ghosts, scoring, persistence, menus, pause, cheats,
  packaging, project management and English README.
- `explain.pdf`: learning guide and proposed implementation/acceptance roadmap;
  its estimates and original incomplete-project observations are historical.
- `ayoub.md`, `salah.md`: backend/frontend responsibilities and shared snapshot
  contract. The implementation retains the separation, with compact modules.
- Excalidraw and screenshot: planned six-week division between Ayoub and Salah.
- Existing `../../pac_man/`: preliminary parser/launcher, including incorrect argument
  counting, incomplete JSON validation and an invalid sample config. Preserved
  for comparison; new work lives in `project/` with a project launcher.
- Existing `../../A-maze-ing/`: earlier maze project, deliberately not used as the
  assigned generator. The supplied `mazegenerator` wheel is used as-is.
- MLX archive: inspected wrapper, header, C image/event/lifecycle paths,
  manuals, distribution layout and examples. See `../mlx.md`.

The assigned generator wheel SHA-256 remains:
`98e12f7e989cef03dd4411657d7bee12653804aee87a568eddfaf21436ffd4aa`.
It matches the hash recorded in the existing design guide.

## Planned versus actual

| Existing plan | Implementation delivered this session | Remaining human work |
| --- | --- | --- |
| Week 1: config, MLX, contract | Typed config, immutable snapshots, MLX lifecycle | Review API and understand ownership |
| Week 2: maze and rendering | Adapter validation, maze/player/wall rendering | Review gameplay feel |
| Week 3: ghosts, items, menus | BFS chase/flee, collection, menus and HUD | Playtest balancing |
| Week 4: progression, scores, cheats | Ten levels, timers, pause, persistence, evaluator controls | Review edge cases interactively |
| Week 5: integration/docs/package | Automated tests, guide, offline archive/install launcher | Publish and test downloaded build |
| Week 6: checks/defense | flake8 and strict mypy passed | Human peer review and defense rehearsal |

This is a session delivery record, not a claim that six weeks of team activity
occurred. No human authorship or review has been invented. The existing design
assigns backend to Ayoub and frontend to Salah; those are proposed review owners
for the generated implementation. Confirm Salah's actual 42 login in README.

## Decisions

- Real MLX 2.2, not a substitute graphics library.
- Read-only snapshots connect engine to renderer; only `window.py` imports MLX.
- Width 10–35 and height 10–25 support safe, legible desktop rendering.
- Default level time 180 seconds; all reachable dots and power pellets count.
- Center means nearest reachable cell to the integer geometric center.
- Timeout ends the game; abandoning a run does not submit a score.
- Configured lives may override the default of three.
- Eight-second edible duration; five-second captured-ghost respawn; two-second
  protection after losing a life. Power pickups refresh rather than stack.
- Ghost freeze suspends movement, but respawn timers still count down.
- Cheat-assisted results are permitted on the local leaderboard and stated in
  the in-game instructions.
- Names use ASCII letters/digits/spaces. MLX input is not a full text/IME system.
- Rendering is cell-stepped, with an animated mouth and edible-ghost cues.
- Source distribution bundles dependencies and installs without network/pip.
  Python and system graphics libraries are still required on the recipient PC.

## Acceptance evidence

Checks were executed locally with Python 3.13 on Linux, using the original
Ubuntu MLX wheel and original assigned generator wheel. Python 3.10 compatibility
was type-checked, but execution on a separate Python 3.10 machine remains pending.
The original temporary test programs are now retained in `../verification/`,
as requested during relocation. They are excluded from lint and run with
`make test`; review subject III.3 before final academic submission.

| Test | Actual result |
| --- | --- |
| 100 mazes: 20 seeds each at 10x10, 19x15, 35x25, 10x25, 35x10 | Passed connectivity, reciprocal walls, dimensions and corner checks |
| Repeat seed 42 and generator global-RNG isolation | Passed |
| Config comments, literal hash, defaults, wrong root, booleans, bounds, missing file, malformed JSON | Passed |
| Buffered movement, wall/border blocking, single dot consumption | Passed |
| Power pellet before collision; chase/flee; delayed respawn | Passed |
| Direct overlap, edge crossing, multiple contacts costing one life, final defeat | Passed |
| Pause timers, timeout, cheat gating/reset, level progression and victory | Passed |
| Immutable snapshots and equivalent fixed-step partitions | Passed |
| Generator exception and recoverable transition | Passed |
| Top ten, reload, bad names/scores, corrupt JSON, failed atomic replacement | Passed |
| Both pixel formats, clipping/stride and all renderer screens | Passed |
| Headless unittest suite | 28 tests passed |
| Required `make lint` commands | Passed; mypy checked 12 source files |
| `make lint-strict` | Passed |
| Actual MLX native event loop | Passed scripted gameplay/pause/victory/save/close smoke test |
| Root CLI with no arguments or missing config | Clean error, nonzero exit, no traceback |
| `make package` and extracted offline install | Passed |
| Extracted release native GUI smoke | Passed gameplay/pause/victory/save/cleanup |
| Native menu and gameplay screenshots | Inspected; text tint discrepancy found and corrected |

The GUI smoke test dispatches actions programmatically through the UI handler,
so it proves rendering/loop integration but does not replace physical keyboard,
window-manager-close, focus and autorepeat testing by a person. The native
library loaded and created a real window, rendered frames and cleaned up with
exit code zero. The headless suite's first run exposed a test expectation error:
it omitted an earlier normal pellet; the expected 260-point total was corrected.
No gameplay code was changed to mask that result. Native screenshot inspection
also revealed that this MLX Vulkan text shader interprets tint bytes as RGBA,
contrary to the general pixel color convention. The application now swaps red
and blue for text tints only; the supplied MLX source remains unchanged.

## Risks and mitigations

| Risk | Mitigation / status |
| --- | --- |
| MLX tutorials describe old alpha/event APIs | Source-based `mlx.md`; negotiated format and image synchronization |
| Native GPU/display incompatibility | Linux target documented; null checks and diagnostic errors; clean-machine verification pending |
| Generator changed/reinstalled during review | Exact adapter interface; validate output; no supplier edits |
| File corruption or unwritable scores | Validation, atomic replacement, visible retryable error |
| Catch-up after pause/stall | Fixed timestep, separate monotonic clock, capped catch-up |
| Very different frame rates | Headless partition checks; manual performance playtest still useful |
| X11 emulated key autorepeat | Press/release tracking; physical held-key acceptance still pending |
| Accidental vendor/prototype lint errors | Explicit exclusions; new project and project tooling are checked |
| Release not publicly accessible | Archive ready; platform destination/account not supplied |

## Release and human acceptance checklist

- [x] Build archive from project packaging script.
- [x] Extract and install dependencies in a separate directory without network.
- [ ] Have Ayoub and Salah review and explain the generated implementation.
- [ ] Confirm README authorship line with exact 42 logins.
- [ ] Play using both arrows and WASD, hold pause/cheat keys, change focus,
      and close with the window manager.
- [ ] Complete a normal run without cheats and tune time/speed if needed.
- [ ] Test score-save failure/retry interactively and inspect the leaderboard.
- [ ] Test on a clean supported machine, including native system dependencies.
- [ ] Create the required free unlisted/private itch.io (or similar) release,
      upload the archive, and record the evaluator URL.
- [ ] Download that published build and repeat install/menu/game/end/save flows.

No public upload or external publication was performed. This final subject
requirement remains open; the repository must not claim full deployment.

## Directory consolidation

All files generated for this implementation now live under `project/`, including
documentation, Makefile, config, installer, packaging, licenses, verification
harnesses, the virtual environment, and release output. The original root
README was restored. Existing design inputs, prototypes and dependency archives
remain in their original locations. The installer and packager read sibling
`../maze/` in the repository; an extracted release carries its own `maze/`.

Run `cd project`, then `make install`, `make test`, `make lint`,
`make lint-strict`, `make package`, and `make run`.

Relocation verification: offline install, 28 regression tests, 100 generated-maze
checks, CLI error checks, required lint, strict lint, and the relocated native
MLX gameplay/pause/victory/score/cleanup smoke test all passed. A freshly
extracted release also installed offline and passed all 28 regression tests
and its native MLX gameplay/pause/victory/score/cleanup smoke test.
