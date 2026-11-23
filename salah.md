# Salah · Frontend learning and implementation guide

Read Chapters IV and VI.8 of [the project subject, v1.5](en.subject.pdf) before choosing a graphics library. Chapter VI defines the states your screens must explain. The [Ayoub guide](ayoub.md#shared--agree-on-the-engine-contract) contains the proposed engine API. Begin with fixtures so the UI can be exercised before the engine is ready.

## Phase 1 · Contract and graphics approval

Chapter IV allows MLX or a similar library only when **every library function you use has an MLX equivalent**. Use the MLX binding available for your environment as the baseline. For each graphics call in another candidate library, record the corresponding MLX primitive and verify the mapping with your teammate against the target binding. The Pygame references below teach graphics concepts and show candidate APIs. They do not establish that Pygame is approved for this assignment. [42Paris MiniLibX source and manuals](https://github.com/42Paris/minilibx-linux) · [MLX public header](https://github.com/42Paris/minilibx-linux/blob/master/mlx.h)

| Capability | Study in MLX |
| --- | --- |
| Open and close a window | `mlx_init`, `mlx_new_window`, `mlx_destroy_window` |
| Build and present an image | `mlx_new_image`, `mlx_get_data_addr`, `mlx_put_image_to_window`, `mlx_destroy_image` |
| React to keyboard and window events | `mlx_hook`, `mlx_key_hook`, `mlx_loop_hook`, `mlx_loop`. Verify press/release details in your binding. |
| Draw basic text | `mlx_string_put`. Verify font and input capabilities for your target. |

With Ayoub, agree on engine methods, snapshot fields, enum values, timer units and which states accept commands. Prototype with a rectangular maze, one snapshot for each engine status, four distinguishable ghosts, both pellet sizes, an empty and full leaderboard, and an action result containing a save error. Keep the fixture and real engine interchangeable. The UI owns pixel layout, menus, key mappings and the name draft. Send actions to the engine and display its resulting state.

## Phase 2 · Window, menus, maze and input

### FE-01 · Window setup

**Learn.** Read the MLX window, image and event-loop manuals. A framebuffer is a writable image. Draw the frame there and present it to the window once. Image buffers also have a row stride and pixel format that may differ from width times bytes per pixel. [MLX manuals](https://github.com/42Paris/minilibx-linux/tree/master/man) · [Pygame display surface and presentation](https://www.pygame.org/docs/ref/display.html)

**Apply and check.** Build the smallest prototype that opens a window, draws one frame, handles keys and exits cleanly. Separate event processing, engine update and rendering. Measure elapsed seconds with Python’s monotonic clock if the binding supplies no clock. Keep cleanup on the normal exit path and exercise the window close control and menu Exit. [Python monotonic time](https://docs.python.org/3.10/library/time.html#time.monotonic)

### FE-02 · Main menu and instructions

**Learn.** Read key event attributes and basic rectangle layout. A menu is a local UI state with a selected row and commands. Treat moving the highlight and activating the selected item as different actions. [Pygame event reference](https://www.pygame.org/docs/ref/event.html) · [Pygame Rect geometry](https://www.pygame.org/docs/ref/rect.html)

**Apply and check.** Implement Start Game, View Highscores, Instructions and Exit. Keep view selection local and call `start_game()` for Start. The instructions should describe actual controls, power pellets, pause, and the evaluation controls your team ships. Add a visible selected row and a return action from subviews. Navigate and activate every option with the keyboard.

### FE-03 · Maze rendering

**Learn.** Study line drawing and image stride. A wall is a segment between grid intersections. A pellet or actor is placed at a cell center. [MLX image manuals](https://github.com/42Paris/minilibx-linux/tree/master/man) · [Pygame line drawing reference](https://www.pygame.org/docs/ref/draw.html#pygame.draw.line)

**Apply and check.** Reserve HUD space, then compute tile size as the smaller of available width divided by maze columns and available height divided by maze rows. Offset the resulting maze to center it. Map grid intersections by multiplying by tile size and adding the origin. For a cell center add half a tile to each coordinate. For example, with origin `(10, 20)` and 16-pixel tiles, cell `(2, 1)` has center `(50, 44)` and its top wall runs from `(42, 36)` to `(58, 36)`. Render wall segments supplied by the engine. If caching the wall layer, rebuild it when maze geometry or tile size changes. Test a non-square maze and inspect opposite edges for clipping.

### FE-08 · Keyboard controls

**Learn.** Review key press and release events and event queue servicing. Continuous direction intent and single-press actions have different lifetimes. [MLX event API](https://github.com/42Paris/minilibx-linux/blob/master/mlx.h) · [Pygame key reference](https://www.pygame.org/docs/ref/key.html)

**Apply and check.** Map arrows and WASD to the four engine directions. Send direction intent on a press so the engine can buffer turns. Give pause a single action per press and route keys by screen. During terminal name entry, typing W or A edits the draft. Confirm held pause cannot flip repeatedly and verify both movement layouts. Reconcile physical key codes and typed characters with the selected binding and keyboard layouts.

## Phase 3 · Gameplay rendering

### FE-04 · Player rendering and animation

**Learn.** Read the “The Final Touch” section of the timestep article for interpolation, then study basic circle and polygon geometry. Interpolating between two positions with a fraction from zero to one creates intermediate poses. [Fix Your Timestep!](https://gafferongames.com/post/fix_your_timestep/) · [Pygame drawing reference](https://www.pygame.org/docs/ref/draw.html)

**Apply and check.** Make an original player sprite or primitive drawing sized to the corridor. Use the snapshot’s heading to orient it and presentation time for animation frames. Start with integer poses, then interpolate only along a confirmed move if the engine exposes enough timing data. Snap after a respawn or level change, and stop gameplay animation when paused. Verify all four headings and a blocked turn.

### FE-05 · Ghost rendering

**Learn.** Study image composition and layer order. A stable identifier selects the ghost’s appearance across frames, and the engine mode selects its visual state. [MLX image functions](https://github.com/42Paris/minilibx-linux/blob/master/mlx.h) · [Pygame Surface reference](https://www.pygame.org/docs/ref/surface.html)

**Apply and check.** Create four original appearances. Show chase and edible states with different shapes or markings as well as color. Use a distinct visual or hide ghosts during respawn as agreed with Ayoub. Take any power-expiration cue from the engine. Test the same ghost through chase, edible, respawning and return to its corner.

### FE-06 · Pacgum rendering

**Learn.** Study circle center and radius, then reuse the FE-03 coordinate transform. Draw pellet centers from cell coordinates and use two radii proportional to tile size. [Pygame circle reference](https://www.pygame.org/docs/ref/draw.html#pygame.draw.circle) · [MLX image buffer API](https://github.com/42Paris/minilibx-linux/blob/master/mlx.h)

**Apply and check.** Draw pellets before actors so the player remains visible. Render both pellet collections from every snapshot. Verify four visibly larger corner pellets at the start and immediate disappearance when a snapshot removes one.

## Phase 4 · HUD and game screens

### FE-07 · HUD

**Learn.** Read `mlx_string_put` and `math.ceil`. Reserve a stable HUD region and choose a rounding rule for displaying a countdown in whole seconds. [MLX public header](https://github.com/42Paris/minilibx-linux/blob/master/mlx.h) · [Python math.ceil](https://docs.python.org/3.10/library/math.html#math.ceil)

**Apply and check.** Show score, lives, level and remaining time throughout gameplay. Display a stable width for the timer and consider rounding positive fractional seconds up so the timer displays zero at expiry. Fit two-digit levels and large scores. Check initial, paused, low-time and next-level snapshots.

### FE-09 · Pause menu

**Learn.** Revisit key routing and framebuffer redraw. A modal view handles its own input while the underlying scene remains visible or is redrawn from a paused snapshot. [MLX hooks](https://github.com/42Paris/minilibx-linux/blob/master/mlx.h) · [Pygame event reference](https://www.pygame.org/docs/ref/event.html)

**Apply and check.** Call `pause()`, render Resume and Return to Main Menu, then dispatch `resume()` or `return_to_menu()`. Continue processing window events while paused. Refresh the frame clock so the first resumed frame does not include the pause duration. Verify the timer and positions stay fixed through a long pause and controls remain responsive.

### FE-10 · Game-over screen

**Learn.** Study the distinction between command keys and text entry, plus Python’s character checks. Use the approved binding’s key events and verify how it handles character input for the agreed alphabet. [Pygame event attributes](https://www.pygame.org/docs/ref/event.html) · [Python str.isalnum](https://docs.python.org/3.10/library/stdtypes.html#str.isalnum)

**Apply and check.** Display the final score and an editable name with Backspace and explicit submit. The subject limits names to ten alphanumeric or space characters. Mirror the agreed backend validation policy in the UI. Send `submit_score(name)` and show any validation or persistence message without losing the draft. After successful save or explicit skip if agreed, return to the main menu. Test an empty name, punctuation, eleven characters and a retry after write failure.

### FE-11 · Victory screen

**Learn.** Read Python’s class method examples and practice sharing an end-screen component. Let the engine’s terminal status select the heading while the name editor and submission behavior remain common. [Python class objects](https://docs.python.org/3.10/tutorial/classes.html#class-objects)

**Apply and check.** Show a congratulatory message and final score. Offer the complete name-and-save workflow on victory as well as defeat. Test entering the screen after the final level, saving a score and returning to the menu.

## Phase 5 · Leaderboard, cheats and polish

### FE-12 · Highscore interface

**Learn.** Read Python’s format specification for field width and alignment. Render entries in engine order with stable columns for rank, name and score. [Python format specification](https://docs.python.org/3.10/library/string.html#format-specification-mini-language)

**Apply and check.** Open the Top 10 from the main menu and query `get_highscores()` when the view opens. Show a clear empty state and a return action. Verify ten rows, ties in the received order, ten-character names, large scores, and a new score visible after a restart.

### FE-13 · Cheat interface

**Learn.** Read keyboard event handling and study the difference between a toggle with an ongoing state and a command with one result. [Pygame key reference](https://www.pygame.org/docs/ref/key.html)

**Apply and check.** Expose the agreed evaluator controls for enabling cheat mode, toggling invincibility and ghost freeze, skipping a level and adding a life. Use keys that do not overlap with movement or text entry in the active view. Show current toggle states from the snapshot and brief confirmation or rejection for one-shot actions. Verify each key’s result, including a skip that reaches victory and a held extra-life key that triggers only once per press.

### FE-14 · Animations and polish

**Learn.** Revisit elapsed-time animation and frame presentation. A time-driven animation selects frames by elapsed seconds, so its speed stays consistent across render frequencies. [Fix Your Timestep!](https://gafferongames.com/post/fix_your_timestep/) · [Pygame display reference](https://www.pygame.org/docs/ref/display.html)

**Apply and check.** Polish spacing, keyboard focus, state readability and transitions. Draw walls, pellets, actors, HUD and overlays in a consistent order. Use original visuals and keep transitions short and responsive. Test slow rendering, rapid input, pauses, sudden level changes, and the smallest supported window.

## Phase 6 · Shared integration, documentation and release

- **Integration and bug fixing.** Replace fixture snapshots with the real engine behind the agreed contract. Capture the snapshot, input and expected screen when reporting a bug. Verify the complete menu → play → pause/resume → finish → submit → leaderboard flow twice, through victory and defeat. Also cover returning to the menu while paused, timeouts, incorrect config, missing or corrupt scores and reopening the app after a saved score.
- **Acceptance evidence.** In the dedicated project-management directory, record each scenario’s setup, input, expected result, actual result and bug link. Assign each case to Salah or Ayoub, and record planned versus actual progress, choices, risks and blockers. Practice explaining one coordinate conversion and making a small UI change for the defense. [Subject chapters VIII and X](en.subject.pdf)
- **Documentation and tooling.** Write the actual controls, cheat actions, screen flow, supported platforms and launch instructions in English. Review the README’s Chapter IX section list with Ayoub. Run the same flake8 and mypy targets over the UI and keep typed graphics boundaries and PEP 257 docstrings. [PEP 257](https://peps.python.org/pep-0257/) · [Backend tooling checklist](ayoub.md#phase-6--shared-quality-evidence-and-release)
- **Packaging and deployment.** Prepare the in-package controls/options/config instructions and test a downloaded build on a clean machine with Ayoub. A desktop Python build can be offered as a platform-specific download. Create the free, unlisted/private release on a public gaming platform as required by Chapter VII and verify access using the intended evaluator link. Keep the packaging script or specification at repository root and rehearse rebuilding it. [itch.io creator guide](https://itch.io/docs/creators/getting-started) · [butler upload channels](https://itch.io/docs/butler/pushing.html)
