# Snake Game: Elite Edition 🐍💎

## ▶ [바로 플레이 / Play now (휴대폰·PC)](https://fullcharge13.github.io/Snake-Game-Elite/)

설치 없이 브라우저에서 바로 플레이할 수 있습니다. 휴대폰에서는 화면을 **스와이프**하거나 화면 아래 **방향 버튼**을 누르세요.
No install needed — swipe or use the on-screen arrows on a phone, arrow keys/WASD on a computer.

A feature-rich take on the classic Snake game: a desktop version in **Python** (**Pygame-ce**, **Numpy**) and a browser version (HTML/JavaScript) with the same rules.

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
**Desktop (Python):**
- **Menu:** Arrow keys + Enter/Space, or click a button
- **Movement:** Arrow keys (two quick presses are both kept, so fast U-turns work)
- **Restart:** `R` on the Game Over screen

**Browser — phone:**
- Swipe on the board, or tap the arrow buttons (below the board when upright, on both sides when sideways)
- Top-right of the board: 🔈 sound on/off, Ⅱ pause. Switching apps pauses the game automatically; tap to continue.

**Browser — computer:** Arrow keys or WASD, Enter/Space or click in menus, `P`/`Esc` pause, `M` sound, `R` restart after Game Over.

High scores in the browser version are kept in that browser (separate from the Python version's `high_scores.json`).

## 🧪 Running the Tests
```bash
# Python version
pip install -r requirements-dev.txt
python -m pytest

# Browser version: rules and screen layout (Node.js 18+)
npm test

# Browser version: plays the page in headless Chrome at phone and desktop sizes
pip install playwright
python web/tests/browser_check.py
```
None of the tests open a window.

## 🌐 Publishing the browser version
The browser version is plain files (`index.html` + `web/`), no build step. To make the **Play now** link work:
GitHub repo → **Settings → Pages** → Source: **Deploy from a branch** → Branch: **main**, folder **/(root)** → **Save**.
After a minute or two it is live at https://fullcharge13.github.io/Snake-Game-Elite/ and updates on every push to `main`.
To try it locally: `python -m http.server` in the repo folder, then open http://localhost:8000.

## 📁 Project Structure
- `game.py` — all game rules (snake, food, power-ups, obstacles, ghosts, scoring, levels). No display needed.
- `main.py` — window, input, drawing, sound and effects.
- `tests/` — rule tests (`test_game.py`) and a headless run of the real game loop (`test_smoke.py`).
- `index.html` — the browser version's page.
- `web/game.js` — the same rules as `game.py`, in JavaScript.
- `web/layout.js` — where the board and touch buttons go on each screen size, and swipe reading.
- `web/main.js` — browser drawing, keyboard/touch input, sound.
- `web/tests/` — browser-version tests.

## 🛠️ Built With
- [Pygame-ce](https://pyga.me/) — game engine
- [Numpy](https://numpy.org/) — sound synthesis
- [pytest](https://pytest.org/) — tests

---
Enjoy the game! 🐍✨
