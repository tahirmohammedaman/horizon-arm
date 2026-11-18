# The film that finished early

**The hook.** The launch film took 74 minutes to render. Halfway through, it was
paused, and the launcher went straight on to its next step: it cut whatever
frames existed into an MP4 and said "done". A neat, playable, half-finished film.
Every earlier run had worked, so nothing had tested this path: the failure looked
exactly like success.

Later the same day, building the second films, the same thing happened from the other
side: a Python error inside Blender, and Blender still reported success. Same
class of bug, a different tool.

## What was going on

**1. Windows batch files and negative exit codes.** The render pack's launcher
(`video/pack/render.bat`) checked each step with `if errorlevel 1 exit /b 1`.
In `cmd.exe`, `if errorlevel N` means "the exit code is *at least* N". A killed
or crashed Blender does not exit with 1: it exits with -1, or with
-1073741819 (`0xC0000005`, an access violation). Both are less than 1, so the
check passed and the script carried on to the cut.

The fix compares for inequality: `if %errorlevel% neq 0 exit /b 1`. It was
tested with a stub `blender.exe` returning -1, -1073741819, 1 and 0 at each step.

**2. Blender's exit code after a script error.** `make.py` runs Blender with
`--python video/blender/scene.py`. If that script raises an exception, Blender
prints the traceback, and then **exits with 0** unless it is told otherwise. So
`make.py`'s own check (`if result.returncode: raise SystemExit(...)`) never fired.
It showed up while adding orthographic cameras: a type error in `scene.py`
(Blender wanted a Python `bool`, got a `numpy.bool`), and the pipeline went on to
draw graphics over still frames that were never rendered.

The fix is one flag: `--python-exit-code 1`, so a script that crashes makes
Blender exit with 1, and every step after it is skipped.

**The lesson, both times:** a pipeline is only as honest as its least honest exit
code. Test the failure path, not just the happy one.

## Evidence

- Commit `efa1bb8` ("render.bat: stop on any non-zero Blender exit"), with the
  test described in its message; the launcher is [`video/pack/render.bat`](../../video/pack/render.bat).
- The Blender flag is in `blender()` in [`video/make.py`](../../video/make.py).
