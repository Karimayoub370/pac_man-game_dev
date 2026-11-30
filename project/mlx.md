# Working with the supplied MLX 2.2

This guide describes **your local `../maze/mlx-2.2`**, not Apple MLX (machine
learning), MLX42, or the old Xlib-only MiniLibX. The implementation in this directory
uses this exact Python binding. No alternative graphics library is used.

## 1. What is in the directory?

| Path | Purpose |
| --- | --- |
| `ubuntu/mlx-2.2-py3-none-any.whl` | Python package and compiled Linux `libmlx.so`, Ubuntu build |
| `fedora/mlx-2.2-py3-none-any.whl` | Same Python API, Fedora native build |
| `src/mlx_CLXV-2.2.tgz` | C source, ctypes wrapper, manuals, examples, build system |
| `../mlx-2.2.tgz` | Outer distribution archive |

A wheel is a ZIP archive. Inside each wheel, `mlx/__init__.py` exports `Mlx`
from `mlx/mlx.py`; `mlx/libmlx.so` is the native implementation. `mlx/docs/`
contains the header and manual pages. `mlx/test/` contains sample programs,
PNG files and XPM files. The wheel's `py3-none-any` label is misleading for
portability: it contains a native Linux shared library. The supplied binaries
are for x86_64; do not treat them as Windows/macOS/ARM packages.

The source archive's important paths are:

- `python/src/mlx/mlx.py`: exact callable Python API and ctypes signatures.
- `python/src/mlx/test/`: examples of callbacks, image loading and animation.
- `src/mlx.h`: authoritative public interface and format descriptions.
- `src/mlx_image.c`: image creation, data retrieval and presentation.
- `src/mlx_init.c`, `src/mlx_loop.c`: context and loop lifetimes.
- `src/backend/`: XCB window/event backend; `mlx__xcb_event.c` converts keys.
- `src/gpu/`: graphics implementations, including Vulkan support.
- `man/man3/`: function documentation.
- `Makefile`, `configure.sh`, `pybuild.sh`: native compilation and wheel build.

To inspect without changing the supplier's files:

```sh
mkdir -p /tmp/mlx-study
tar -xzf ../maze/mlx-2.2/src/mlx_CLXV-2.2.tgz -C /tmp/mlx-study
less /tmp/mlx-study/mlx_CLXV/src/mlx.h
cat /tmp/mlx-study/mlx_CLXV/python/src/mlx/mlx.py
man /tmp/mlx-study/mlx_CLXV/man/man3/mlx.3
```

## 2. Installation and prerequisites

Run commands in this `project/` directory. The game's `make install` uses `install.py`: it creates `.venv` without pip and
extracts the two bundled wheels into its site-packages. It does not modify the
wheels or the unpacked supplier source. This works on this machine even though
system pip/ensurepip was initially unavailable.

```sh
make install
make run
# Fedora alternative:
MLX_DISTRO=fedora make install
```

In a normal environment with pip, the equivalent MLX installation is:

```sh
python3 -m venv .venv
.venv/bin/python -m pip install ../maze/mlx-2.2/ubuntu/mlx-2.2-py3-none-any.whl
```

Runtime dependencies reported by the supplied header are `libxcb`,
`libxcb-keysyms`, `libvulkan`, `libz`, and `libbsd`. You also need an accessible
X11 display (XWayland can provide one), a Vulkan loader and a usable Vulkan
driver. For native compilation use the corresponding development headers and
build tools; the source README also lists zip, and the header identifies `glslc`
for recompiling shaders. Follow `configure.sh` for your distribution rather than
assuming old MiniLibX dependencies suffice.

Diagnose native loading with:

```sh
ldd .venv/lib/python*/site-packages/mlx/libmlx.so
.venv/bin/python -c 'from mlx import Mlx; print(Mlx)'
```

The source Python README's `from Mlx import Mlx` is stale. The installed import
is **`from mlx import Mlx`**. Import success alone does not prove window/Vulkan
initialization works.

## 3. The lifecycle

1. Construct `Mlx()`: ctypes loads `libmlx.so` beside the wrapper.
2. `mlx_init()` creates the graphics context; check for a null result.
3. `mlx_new_window(ctx, width, height, title)` creates a window; check again.
4. Allocate images and register callbacks.
5. `mlx_loop(ctx)` dispatches events and calls the loop callback.
6. Request shutdown using `mlx_loop_exit(ctx)`.
7. After the loop returns, destroy your images, destroy the window, and call
   `mlx_release(ctx)`.

Do not free a framebuffer while a callback is still using it. Native pointers
are opaque: never invent integers, reuse freed pointers or call a function with
the wrong pointer type. Python exception handling cannot recover from native
memory corruption.

Minimal example (run from an installed environment):

```python
from mlx import Mlx

m = Mlx()
ctx = m.mlx_init()
if not ctx:
    raise RuntimeError("No graphics context")
win = None
try:
    win = m.mlx_new_window(ctx, 640, 480, "MLX practice")
    if not win:
        raise RuntimeError("No window")

    def close(param):
        m.mlx_loop_exit(ctx)

    def key(keysym, param):
        if keysym == 65307:  # Escape
            close(param)

    def draw(param):
        m.mlx_string_put(ctx, win, 24, 30, 0xFFFFFFFF, "Hello MLX")

    m.mlx_hook(win, 2, 1, key, None)
    m.mlx_hook(win, 17, 0, close, None)
    m.mlx_loop_hook(ctx, draw, None)
    m.mlx_loop(ctx)
finally:
    if win:
        m.mlx_destroy_window(ctx, win)
    m.mlx_release(ctx)
```

The real application's callbacks catch errors explicitly: exceptions escaping
ctypes callbacks are not a reliable control-flow mechanism. See
`pacman/window.py` for initialization failures, callback guards and
cleanup during partial initialization.

## 4. Images, stride, format and alpha

```python
image = m.mlx_new_image(ctx, width, height)
if not image:
    raise RuntimeError("Image allocation failed")
data, bits_per_pixel, stride, fmt = m.mlx_get_data_addr(image)
```

`data` is a writable byte-cast **memoryview**, not a filename or Python list.
The wrapper sizes it as `height * stride`. The current C implementation reports
32 bits per pixel. Always check the returned fields before writing.

The byte offset for pixel `(x, y)` is:

```python
offset = y * stride + x * (bits_per_pixel // 8)
```

Validate coordinates before writing. Do not assume `stride == width * 4`.
Most importantly, the fourth returned value is an **image format**, not the
old MiniLibX endian flag:

| Format | Bytes in memory | Opaque yellow |
| --- | --- | --- |
| `0` | blue, green, red, alpha | `bytes((0, 255, 255, 255))` |
| `1` | alpha, red, green, blue | `bytes((255, 255, 255, 0))` |

Alpha means **opacity** here: 255 is opaque, 0 transparent. Old tutorials that
write `0x00RRGGBB` can produce invisible pixels. The header documents B8G8R8A8 for direct pixel drawing: on the supplied
little-endian target an opaque integer is `0xFFRRGGBB`.

**Text tint has an implementation discrepancy.** The Vulkan image-scaling path
in `src/gpu/mlx___vulkan_image.c` copies the integer's low-to-high bytes into
the shader's RGBA color. Thus `mlx_string_put` needs `0xFFBBGGRR` to render the
intended RGB tint on this bundled backend. Native screenshot inspection exposed
red/blue-swapped text; `window.text_color()` compensates at the application
boundary. This does not change framebuffer byte packing or supplier files.

Before changing an image that might still be in use by the GPU:

```python
m.mlx_sync(ctx, m.SYNC_IMAGE_WRITABLE, image)
# Write bytes into data here.
m.mlx_put_image_to_window(ctx, win, image, 0, 0)
```

The other synchronization commands are `SYNC_WIN_FLUSH` and
`SYNC_WIN_COMPLETED`, and take a window pointer. `mlx_do_sync(ctx)` is not a
substitute for the specific image-writable synchronization. The main loop
flushes requests automatically.

The game draws into a Python bytearray (`Canvas`), copies it into the synchronized
MLX image, blits once, then draws text. Rectangles use row slices. Circles and
Pac-Man's mouth use basic geometry. This avoids a ctypes/native call per pixel.
`mlx_pixel_put` remains useful for small experiments, not full-frame rendering.

## 5. Keyboard, mouse and window events

The XCB backend converts keyboard input to **X keysyms**. These are not raw
hardware keycodes and not macOS MiniLibX codes.

| Input | Keysym |
| --- | --- |
| Escape / Enter / Backspace | 65307 / 65293 / 65288 |
| Left / Up / Right / Down | 65361 / 65362 / 65363 / 65364 |
| a / w / s / d | 97 / 119 / 115 / 100 |
| Space | 32 |

`mlx_key_hook(win, callback, param)` listens to **key release**. For immediate
movement use `mlx_hook(win, 2, 1, callback, param)` for KeyPress and
`mlx_hook(win, 3, 2, callback, param)` for KeyRelease.

| Hook | Callback arguments |
| --- | --- |
| Key press/release | `(keysym, param)` |
| Mouse button press/release | `(button, x, y, param)` |
| Pointer motion, event 6 | `(x, y, param)` |
| Expose, close, loop, focus | `(param)` |

Register window close with event 17 and mask 0. FocusOut is event 10 with
`1 << 21` (FocusChangeMask); the game pauses and clears held keys there.
The final argument is your own Python object, delivered back as `param`.
The wrapper retains ctypes callback references in `_python_ref_std` and
`_python_ref_gen`; do not edit these internals.

This backend uses keysym lookup column 0. It is not a full text input/IME API:
Shift and Caps Lock do not provide rich text events. The game's name editor
therefore accepts the supplied ASCII letters/digits/spaces, usually lowercase,
and handles Backspace explicitly. Route name entry before movement keys.

Held keys need care: the UI tracks press/release state; some X servers emulate
autorepeat as release/press pairs. Review held pause/cheat behavior on the target
server. Avoid blindly disabling desktop-wide autorepeat without restoring it.

## 6. Time, simulation and rendering

MLX is deliberately small. It provides neither a game engine nor collision,
pathfinding, sprite animation, button widgets or JSON support. Implement those
in ordinary Python.

Measure elapsed time with `time.monotonic()`. The loop callback computes a delta
and calls `engine.update(delta)`. The engine takes fixed 1/60-second steps,
with a 250 ms catch-up cap to prevent huge jumps after a stall. Rendering is
limited to approximately 60 FPS and uses short sleeps to avoid a busy spin.
Pause freezes simulation timers and the animation clock while still allowing
window events and redraws.

Coordinates start at the upper left, x grows right, y grows down. Maze cell
`(x, y)` maps to pixel center `(origin_x + (x + 0.5) * tile,
origin_y + (y + 0.5) * tile)`. Walls lie on cell boundaries. Logical collisions
use maze cells, never framebuffer colors.

## 7. Other useful functions and caveats

- `mlx_string_put(ctx, win, x, y, color, text)` uses MLX's fixed font; the game
  reserves generous vertical spacing. It does not implement text editing.
- `mlx_png_file_to_image(ctx, path)` and `mlx_xpm_file_to_image(ctx, path)` return
  `(image, width, height)`. Check the pointer. The header warns that loaders
  are incomplete and little-endian-only. Procedural game sprites need no files.
- `mlx_get_screen_size(ctx)` returns `(result, width, height)`.
- `mlx_mouse_get_pos(...)` returns `(result, x, y)`.
- The wrapper parameter names for mouse move/get-position say `mlx_ptr`, but
  the C header says **window pointer**. Trust the underlying C signature.
- The wrapper has a `restypes` typo in `mlx_release`. Its default ctypes integer
  return still matches the C function; do not modify the supplied library to
  work around irrelevant cosmetic issues.
- The source warns that Python may not catch Ctrl-C while inside `mlx_loop`.
  Provide Escape/menu Exit/window-close actions.
- Old `mlx_get_color_value` guidance does not apply: it is deprecated here.

## 8. How the project uses MLX

`window.py` owns MLX objects and translates events into actions.
`renderer.py` builds screens from immutable snapshots.
`canvas.py` implements pixel geometry with no MLX imports.
`engine.py` advances game rules and can run without a display.
`maze.py` alone knows the assigned generator interface.

To study the implementation, follow one key press through `_press` → `_key` →
`handle_input`, one frame through `_frame` → `update` → `get_state` → `draw`,
and one pixel through `Canvas.color` → `Canvas.rect` → the MLX memoryview.

## 9. Troubleshooting checklist

| Symptom | Check |
| --- | --- |
| `No module named mlx` | Use `.venv/bin/python`; run `make install` |
| `.so` load failure | Run `ldd`; verify distribution and CPU architecture |
| Initialization returns null | X11 permissions, DISPLAY, Vulkan loader/driver |
| Black/invisible sprites | Alpha must be 255; verify image format |
| Slanted or corrupted rows | Use returned stride, not assumed row width |
| Input happens only on release | Replace `mlx_key_hook` with event 2 hook |
| Native crash on close | Exit loop first; destroy resources exactly once |
| Pausing jumps time | Update frame clock while paused; ignore paused delta |

Evidence comes from the supplied source/header/wrapper and wheels. No online
snippet was substituted for this version's API. See `project_management/STATUS.md`
for actual verification and remaining release work.
