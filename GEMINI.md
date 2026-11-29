# Snake Game: Elite Edition - Project Context

## Project Overview
A feature-rich Snake game built with **Pygame-ce** and **Numpy**. Game rules are kept
separate from drawing so they can be tested without a window.

### Key Technologies
- **Python 3.10+**
- **Pygame-ce**: rendering, input, sound playback
- **Numpy**: square-wave sound effects generated in code (no asset files)
- **JSON**: high scores (`high_scores.json`, next to `game.py`)
- **pytest**: tests

## Files
- `game.py` — rules only. `Game` holds the whole state; constants for board size,
  difficulties (`DIFFICULTIES`) and every timer in seconds live at the top.
- `main.py` — window, input, drawing, sound, particles, screen shake. Reacts to the
  events `Game.update()` returns (`EAT`, `GHOST_EAT`, `("GHOST", pos)`, `POWER`, `DAMAGE`,
  `CRASH`, `VICTORY`).
- `tests/test_game.py` — rule tests. `tests/test_smoke.py` — runs the real main loop with a
  dummy display and scripted keys.
- `docs/superpowers/` — design and plan documents.

## Architecture
- **States:** `MENU`, `PLAYING`, `GAME_OVER`, `VICTORY` (`final_clear` = HARD cleared).
- **Run flow:** a run starts at the chosen level; `NEXT LEVEL` keeps the total score but
  `level_score` (score − `level_start_score`) restarts, and speed/target use `level_score`.
  The run's score is saved once (`end_run()`) on game over, on the final clear, on choosing
  MAIN MENU from the victory screen, or when the window is closed with points (`on_quit()`).
- **Timing (fixed tick):** `main.py` renders at 60 FPS and calls `Game.update(dt)` with real
  seconds. `update` counts down timers, moves ghosts (every 3 / base speed s) and moving
  obstacles ((5 − factor) / base speed s), and
  calls `step()` once per snake move (1 / speed seconds). `dt` is capped at 0.25 s.
- **Input:** `Game.queue_direction()` keeps up to 2 pending turns and ignores reversals,
  so fast double turns can't make the snake run into itself.
- **Menus:** `Game.options()` lists the buttons for the current screen; `pick_button()`
  activates a button only on a click over it or Enter/Space on the selected one.
- **Positions** are always `(x, y)` tuples in pixels on a 20 px grid.

| Level | Speed (cells/s) | Points to clear (per level) | Static + moving obstacles | Ghosts |
|---|---|---|---|---|
| EASY | 10 | 200 | 5 + 0 | 1 |
| MEDIUM | 15 | 500 | 8 + 2 | 2 |
| HARD | 25 | 1000 | 12 + 4 | 3 |

## Building and Running
```bash
pip install -r requirements.txt        # game
pip install -r requirements-dev.txt    # tests
python main.py
python -m pytest
```

## Development Conventions
- PEP 8, one statement per line.
- New rules go in `game.py` with a test in `tests/test_game.py` written first.
- Keep timers in seconds; never tie game time to the frame rate.
