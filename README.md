# Snake Game: Elite Edition 🐍💎

A feature-rich take on the classic Snake game built with **Python**, **Pygame-ce** and **Numpy**.

## 🎮 Features
- **Health System (HP):** Start with 5 hearts ❤️. Hitting an obstacle costs a heart (and 2 tail segments) and gives a few seconds of invincibility. Walls and your own tail are still instant game over.
- **Three levels in one run:** EASY → MEDIUM → HARD. Your total score carries over, but each level's target and speed count only the points earned on that level.
  | Level | Snake speed | Points to clear | Obstacles (static + moving) | Ghost snakes |
  |---|---|---|---|---|
  | EASY | 10 cells/s | 200 | 5 + 0 | 1 |
  | MEDIUM | 15 cells/s | 500 | 8 + 2 | 2 |
  | HARD | 25 cells/s | 1000 | 12 + 4 | 3 |
  The snake speeds up by 1 cell/s every 100 points earned on the level (max 35). Ghosts and moving obstacles are faster on harder levels. Catching a ghost can also clear a level. Clearing HARD is the **ALL CLEAR** ending.
- **Combo:** Eat food again within 4 seconds to raise the multiplier (x2, x3, …).
- **Ghost snakes:** AI snakes that race you to the food. Catch one head-on for +50 points.
- **Power-ups:** the first appears after 20–40 s and stays for 20 s. A missed one is replaced right away; after you pick one up, the next comes in 40–80 s.
  - 🛡️ **Shield (20 s):** Obstacles can't hurt you. Walls still can.
  - 💰 **Multiplier (33 s):** Double points.
  - 💜 **Shrink:** Halve your tail.
  - ❤️ **Heart:** Restore one heart.
- **Visual juice:** Screen shake, particle bursts, retro sound effects generated in code (no asset files).
- **High scores:** Top 5 runs saved to `high_scores.json` in the game folder (next to `game.py`, no matter where you start the game from). A run is saved when it ends: game over, ALL CLEAR, MAIN MENU from a victory screen, or closing the window with points on the board. If the file can't be written, the game keeps running.
- **Steady timing:** The screen runs at 60 FPS and every timer is in real seconds, so a shield lasts just as long on EASY as on HARD.

## 🚀 Getting Started

### Prerequisites
- Python 3.10+
- Pip

### Installation
1. **Clone the repository:**
   ```bash
   git clone https://github.com/Fullcharge13/Snake-Game-Elite.git
   cd Snake-Game-Elite
   ```
2. **Create and activate a virtual environment:**
   - Windows:
     ```powershell
     python -m venv venv
     .\venv\Scripts\activate
     ```
   - Mac/Linux:
     ```bash
     python3 -m venv venv
     source venv/bin/activate
     ```
3. **Install dependencies:**
   ```bash
   pip install -r requirements.txt
   ```

### Running the Game
```bash
python main.py
```

## 🕹️ Controls
- **Menu:** Arrow keys + Enter/Space, or click a button
- **Movement:** Arrow keys (two quick presses are both kept, so fast U-turns work)
- **Restart:** `R` on the Game Over screen

## 🧪 Running the Tests
```bash
pip install -r requirements-dev.txt
python -m pytest
```
The tests run without opening a window.

## 📁 Project Structure
- `game.py` — all game rules (snake, food, power-ups, obstacles, ghosts, scoring, levels). No display needed.
- `main.py` — window, input, drawing, sound and effects.
- `tests/` — rule tests (`test_game.py`) and a headless run of the real game loop (`test_smoke.py`).

## 🛠️ Built With
- [Pygame-ce](https://pyga.me/) — game engine
- [Numpy](https://numpy.org/) — sound synthesis
- [pytest](https://pytest.org/) — tests

---
Enjoy the game! 🐍✨
