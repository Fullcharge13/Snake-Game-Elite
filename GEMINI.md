# Snake Game Ultra - Project Context

## Project Overview
A feature-rich, "Ultra Edition" of the classic Snake game developed using **Pygame-ce** and **Numpy**. The game features a robust state-machine architecture, difficulty-based gameplay scaling, and persistent high scores.

### Key Technologies
- **Python 3.13+**: Core programming language.
- **Pygame-ce**: Community Edition of Pygame used for rendering, input handling, and sound playback.
- **Numpy**: Utilized for programmatic sound synthesis (generating square-wave beeps for retro effects).
- **JSON**: Used for persistent storage of high scores.

## Architecture & Features
- **State Machine**: The game operates in three primary states: `MENU`, `PLAYING`, and `GAME_OVER`.
- **Difficulty Scaling**:
  - **Easy**: 10 FPS, 5 static obstacles.
  - **Medium**: 15 FPS, 8 static obstacles, 2 moving obstacles.
  - **Hard**: 25 FPS, 12 static obstacles, 4 moving obstacles.
- **Obstacle System**: Includes both static "stones" and moving blocks that wrap around the screen.
- **Sound System**: Sounds are generated on-the-fly as numpy arrays and converted to Pygame sounds, avoiding the need for external asset files.
- **UI/UX**: Features a modern dark theme, grid-based background, keyboard-navigable menus, and a directional snake head with eyes.

## Building and Running

### Prerequisites
- Python 3.x installed.
- A virtual environment is recommended (`venv`).

### Setup
1. **Activate Virtual Environment** (Windows):
   ```powershell
   .\venv\Scripts\activate
   ```
2. **Install Dependencies**:
   ```powershell
   pip install -r requirements.txt
   ```

### Running the Game
```powershell
python main.py
```

## Development Conventions

### Code Structure
- **Main Loop**: Located in `main()`, handles event processing, state updates, and rendering.
- **Classes**:
  - `Snake`: Handles body management, movement, and collision logic.
  - `Food`: Manages random spawning (avoiding obstacles).
  - `Obstacle`: Handles both static and moving logic (including screen wrapping).
- **Helper Functions**:
  - `generate_sound()`: Creates square-wave audio samples.
  - `load_high_scores()` / `save_high_score()`: Manages the `high_scores.json` file.

### Coding Style
- Follows standard PEP 8 conventions.
- Uses uppercase constants for game settings and color definitions.
- State-based logic is preferred over complex branching within the main loop.

### Testing & Validation
- **Manual Verification**: Test difficulty transitions and obstacle collisions.
- **Persistence Check**: Ensure `high_scores.json` is updated after a game ends and correctly loaded at startup.
