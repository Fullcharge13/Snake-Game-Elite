# Snake Game: Elite Edition 🐍💎

A feature-rich, "Insanity Edition" of the classic Snake game built with **Python**, **Pygame-ce**, and **Numpy**.

## 🎮 Features
- **Health System (HP):** Start with 5 hearts ❤️. Take damage from obstacles instead of instant death.
- **Progressive Difficulty:** Level targets (100, 250, 500 pts) with increasing speed and obstacles.
- **Power-Up System:** 
  - 🛡️ **Shield:** Invincible to walls/obstacles.
  - 💰 **Multiplier:** Double points.
  - 💜 **Shrink:** Halve your tail size.
  - ❤️ **Heart:** Restore health.
- **Visual Juice:** Screen shake, particle bursts, and smooth transitions.
- **Persistent High Scores:** Top 5 scores saved locally.
- **Keyboard & Mouse Control:** Navigate menus with arrows/enter or your mouse.

## 🚀 Getting Started

### Prerequisites
- Python 3.10+
- Pip (Python Package Manager)

### Installation
1. **Clone the repository:**
   ```bash
   git clone https://github.com/YOUR_USERNAME/Snake-Game-Elite.git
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
- **Menu:** Arrow Keys + Enter (or Mouse Click)
- **Movement:** Arrow Keys (UP, DOWN, LEFT, RIGHT)
- **Restart:** 'R' key (after Game Over)

## 🛠️ Built With
- [Pygame-ce](https://pyga.me/) - Modern game engine.
- [Numpy](https://numpy.org/) - Programmatic sound synthesis.
- [JSON](https://docs.python.org/3/library/json.html) - Local score persistence.

---
Enjoy the game! 🐍✨
