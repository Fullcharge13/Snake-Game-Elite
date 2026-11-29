"""Snake Game: Elite Edition — game rules (no display needed).

main.py handles input, drawing and sound; everything that decides what
happens in the game lives here so it can be tested without a window.
"""
import json
import os
import random

# Board
WIDTH, HEIGHT = 600, 400
GRID_SIZE = 20
COLS, ROWS = WIDTH // GRID_SIZE, HEIGHT // GRID_SIZE
CENTER = (WIDTH // 2, HEIGHT // 2)
START_PATH = [(CENTER[0] + i * GRID_SIZE, CENTER[1]) for i in range(4)]  # start cell + 3 ahead

# Directions
UP, DOWN, LEFT, RIGHT = (0, -GRID_SIZE), (0, GRID_SIZE), (-GRID_SIZE, 0), (GRID_SIZE, 0)

# Difficulty: base speed (moves per second) and target score
DIFFICULTIES = {
    "EASY": {"speed": 10, "target": 200, "static": 5, "moving": 0, "ghosts": 1, "obstacle_factor": 0},
    "MEDIUM": {"speed": 15, "target": 500, "static": 8, "moving": 2, "ghosts": 2, "obstacle_factor": 1},
    "HARD": {"speed": 25, "target": 1000, "static": 12, "moving": 4, "ghosts": 3, "obstacle_factor": 2},
}
DIFFICULTY_ORDER = ["EASY", "MEDIUM", "HARD"]
MAX_SPEED = 35

MAX_HP = 5

# Game time (seconds). Same on every difficulty; tuned to how MEDIUM used to feel.
MAX_DT = 0.25              # longest time one update() may simulate (window drag, hiccup)
SHIELD_TIME = 20.0
MULTI_TIME = 33.0
COMBO_TIME = 4.0
INVINCIBLE_TIME = 4.0
POWERUP_FIRST = (20.0, 40.0)
POWERUP_AGAIN = (40.0, 80.0)
POWERUP_LIFETIME = 20.0
GHOST_FIRST, GHOST_GAP, GHOST_RESPAWN = 10.0, 3.3, 40.0
POWERUP_TYPES = ["SHIELD", "MULTI", "SHRINK", "HEART"]

# States
STATE_MENU, STATE_PLAYING, STATE_GAME_OVER, STATE_VICTORY = "MENU", "PLAYING", "GAME_OVER", "VICTORY"

DEFAULT_SCORE_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "high_scores.json")


def random_cell(rng, margin=0):
    return (rng.randrange(margin, COLS - margin) * GRID_SIZE, rng.randrange(margin, ROWS - margin) * GRID_SIZE)


def load_high_scores(path):
    if not os.path.exists(path):
        return []
    try:
        with open(path, "r") as f:
            return json.load(f)
    except Exception:
        return []


def save_high_score(path, score, difficulty):
    scores = load_high_scores(path)
    scores.append({"score": score, "difficulty": difficulty})
    scores = sorted(scores, key=lambda x: x["score"], reverse=True)[:5]
    try:
        with open(path, "w") as f:
            json.dump(scores, f)
    except OSError:
        pass  # can't save (read-only folder etc.) - keep playing with the list in memory
    return scores


def pick_button(rects, selected, mouse_pos, enter, clicked):
    """Return the index of the button that was activated this frame, or None.

    A click only counts on a button; Enter/Space picks the selected button.
    """
    if clicked:
        for i, rect in enumerate(rects):
            if rect.collidepoint(mouse_pos):
                return i
    if enter and 0 <= selected < len(rects):
        return selected
    return None


class Snake:
    def __init__(self):
        self.body = [CENTER]
        self.direction = RIGHT
        self.pending = []  # turns waiting for the next moves (max 2)
        self.growing = False
        self.hp = MAX_HP
        self.invincible_timer = 0

    def queue_direction(self, d):
        last = self.pending[-1] if self.pending else self.direction
        if d == last or d == (-last[0], -last[1]) or len(self.pending) >= 2:
            return
        self.pending.append(d)

    def update(self):
        if self.pending:
            self.direction = self.pending.pop(0)
        head = self.body[0]
        new_head = (head[0] + self.direction[0], head[1] + self.direction[1])
        self.body.insert(0, new_head)
        if not self.growing:
            self.body.pop()
        else:
            self.growing = False

    def grow(self):
        self.growing = True

    def check_collision(self, obstacles, shield_active=False):
        head = self.body[0]
        if head[0] < 0 or head[0] >= WIDTH or head[1] < 0 or head[1] >= HEIGHT:
            return "WALL"
        if head in self.body[1:]:
            return "SELF"
        if self.invincible_timer <= 0 and not shield_active:
            for obs in obstacles:
                if head == obs.position:
                    return "OBSTACLE"
        return None


class GhostSnake:
    def __init__(self, id=0):
        self.body, self.direction, self.active, self.move_timer = [], RIGHT, False, 0.0
        self.spawn_timer = GHOST_FIRST + id * GHOST_GAP

    def spawn(self, invalid_positions, rng):
        while True:
            p = random_cell(rng, margin=2)
            if p not in invalid_positions:
                self.body, self.active = [p, (p[0] - GRID_SIZE, p[1]), (p[0] - 2 * GRID_SIZE, p[1])], True
                break

    def move(self, food_pos, obstacles):
        """One step toward the food."""
        if self.active:
            head = self.body[0]
            dx, dy = food_pos[0] - head[0], food_pos[1] - head[1]
            if abs(dx) > abs(dy):
                new_dir = (GRID_SIZE if dx > 0 else -GRID_SIZE, 0)
            else:
                new_dir = (0, GRID_SIZE if dy > 0 else -GRID_SIZE)
            new_head = ((head[0] + new_dir[0]) % WIDTH, (head[1] + new_dir[1]) % HEIGHT)
            if new_head in [o.position for o in obstacles]:
                new_dir = (new_dir[1], new_dir[0])
                new_head = ((head[0] + new_dir[0]) % WIDTH, (head[1] + new_dir[1]) % HEIGHT)
            self.body.insert(0, new_head)
            self.body.pop()


class Food:
    def __init__(self, rng=None):
        self.rng = rng or random.Random()
        self.position = (0, 0)
        self.randomize([])

    def randomize(self, invalid_positions):
        while True:
            pos = random_cell(self.rng)
            if pos not in invalid_positions:
                self.position = pos
                break


class PowerUp:
    def __init__(self, rng=None):
        self.rng = rng or random.Random()
        self.position, self.type, self.active, self.spawn_timer, self.despawn_timer = (0, 0), "SHIELD", False, 0, 0

    def spawn(self, invalid_positions):
        self.type = self.rng.choice(POWERUP_TYPES)
        while True:
            pos = random_cell(self.rng)
            if pos not in invalid_positions:
                self.position, self.active, self.despawn_timer = pos, True, POWERUP_LIFETIME
                break


class Obstacle:
    def __init__(self, pos, velocity=(0, 0)):
        self.position, self.velocity = tuple(pos), velocity
        self.is_moving, self.move_timer = velocity != (0, 0), 0.0

    def update(self, dt, interval):
        if not self.is_moving:
            return
        self.move_timer += dt
        while self.move_timer >= interval:
            self.move_timer -= interval
            self.position = ((self.position[0] + self.velocity[0]) % WIDTH,
                             (self.position[1] + self.velocity[1]) % HEIGHT)


class Game:
    """The whole game state. One step() = one snake move."""

    def __init__(self, score_file=DEFAULT_SCORE_FILE, rng=None):
        self.score_file = score_file
        self.rng = rng or random.Random()
        self.high_scores = load_high_scores(score_file)
        self.state = STATE_MENU
        self.difficulty = "MEDIUM"
        self.timers = {"SHIELD": 0, "MULTI": 0, "COMBO": 0}
        self.combo_mult = 1
        self.final_clear = False
        self._saved = False
        self.score = 0
        self.level_start_score = 0
        self._reset_board()

    # ---- setup -------------------------------------------------------
    def _reset_board(self):
        cfg = DIFFICULTIES[self.difficulty]
        self.snake = Snake()
        self.obstacles = []
        for _ in range(cfg["static"]):
            self.obstacles.append(Obstacle(self._free_start_cell()))
        for _ in range(cfg["moving"]):
            p = self._free_start_cell()
            g = self.rng.choice([GRID_SIZE, -GRID_SIZE])
            v = (g, 0) if self.rng.random() > 0.5 else (0, g)
            self.obstacles.append(Obstacle(p, v))
        self.food = Food(self.rng)
        self.food.randomize([o.position for o in self.obstacles] + self.snake.body)
        self.powerup = PowerUp(self.rng)
        self.powerup.spawn_timer = self.rng.uniform(*POWERUP_FIRST)
        self.ghosts = [GhostSnake(i) for i in range(cfg["ghosts"])]
        self.timers = {"SHIELD": 0, "MULTI": 0, "COMBO": 0}
        self.combo_mult = 1
        self.final_clear = False
        self._move_acc = 0.0

    def _free_start_cell(self):
        while True:
            p = random_cell(self.rng)
            if p not in START_PATH:
                return p

    def start(self, difficulty):
        """New run: score back to 0."""
        self.difficulty = difficulty
        self.score = 0
        self.level_start_score = 0
        self._saved = False
        self._reset_board()
        self.state = STATE_PLAYING

    def next_level(self):
        """Same run, next difficulty: score carries over."""
        self.difficulty = DIFFICULTY_ORDER[DIFFICULTY_ORDER.index(self.difficulty) + 1]
        self.level_start_score = self.score
        self._reset_board()
        self.state = STATE_PLAYING

    def end_run(self):
        """Save this run's score (only once per run)."""
        if self._saved:
            return
        self._saved = True
        self.high_scores = save_high_score(self.score_file, self.score, self.difficulty)

    @property
    def target(self):
        return DIFFICULTIES[self.difficulty]["target"]

    @property
    def level_score(self):
        """Points earned on the current level (the run's score carries over)."""
        return self.score - self.level_start_score

    @property
    def speed(self):
        return min(MAX_SPEED, DIFFICULTIES[self.difficulty]["speed"] + self.level_score // 100)

    @property
    def shield_active(self):
        return self.timers["SHIELD"] > 0

    # ---- menus -------------------------------------------------------
    def options(self):
        if self.state == STATE_MENU:
            return ["EASY", "MEDIUM", "HARD", "QUIT"]
        if self.state == STATE_GAME_OVER:
            return ["PLAY AGAIN", "MAIN MENU"]
        if self.state == STATE_VICTORY:
            return ["MAIN MENU"] if self.final_clear else ["NEXT LEVEL", "MAIN MENU"]
        return []

    def choose(self, label):
        """Apply a menu choice. QUIT is handled by the caller."""
        if label in DIFFICULTIES:
            self.start(label)
        elif label == "PLAY AGAIN":
            self.start(self.difficulty)
        elif label == "NEXT LEVEL":
            self.next_level()
        elif label == "MAIN MENU":
            if self.state == STATE_VICTORY:
                self.end_run()
            self.state = STATE_MENU

    def on_quit(self):
        """Window closed: save the run if it has points."""
        if self.state in (STATE_PLAYING, STATE_VICTORY) and self.score > 0:
            self.end_run()

    def queue_direction(self, d):
        if self.state == STATE_PLAYING:
            self.snake.queue_direction(d)

    def _game_over(self):
        self.end_run()
        self.state = STATE_GAME_OVER

    # ---- time -------------------------------------------------------
    @property
    def ghost_interval(self):
        """Ghosts move once every 3 snake moves at the level's base speed."""
        return 3 / DIFFICULTIES[self.difficulty]["speed"]

    @property
    def obstacle_interval(self):
        cfg = DIFFICULTIES[self.difficulty]
        return (5 - cfg["obstacle_factor"]) / cfg["speed"]

    def update(self, dt):
        """Advance the game by dt real seconds. Returns the events that happened."""
        events = []
        if self.state != STATE_PLAYING:
            return events
        dt = min(dt, MAX_DT)
        for k in self.timers:
            self.timers[k] = max(0.0, self.timers[k] - dt)
        if self.timers["COMBO"] <= 0:
            self.combo_mult = 1
        self.snake.invincible_timer = max(0.0, self.snake.invincible_timer - dt)

        for g in self.ghosts:
            if not g.active:
                g.spawn_timer -= dt
                if g.spawn_timer <= 0:
                    g.spawn([o.position for o in self.obstacles] + self.snake.body + [self.food.position], self.rng)
                continue
            g.move_timer += dt
            while g.active and g.move_timer >= self.ghost_interval:
                g.move_timer -= self.ghost_interval
                g.move(self.food.position, self.obstacles)
                if g.body[0] == self.food.position:
                    events.append("GHOST_EAT")
                    ghost_cells = [seg for gh in self.ghosts if gh.active for seg in gh.body]
                    self.food.randomize([o.position for o in self.obstacles] + self.snake.body + ghost_cells)
                    self.combo_mult, self.timers["COMBO"] = 1, 0.0
                events += self._catch_ghosts()
            if self.state != STATE_PLAYING:
                return events
        for o in self.obstacles:
            o.update(dt, self.obstacle_interval)

        pu = self.powerup
        if not pu.active:
            pu.spawn_timer -= dt
            if pu.spawn_timer <= 0:
                pu.spawn([o.position for o in self.obstacles] + self.snake.body + [self.food.position])
        else:
            pu.despawn_timer -= dt
            if pu.despawn_timer <= 0:
                pu.active = False
                pu.spawn_timer = 0.0  # missed one is replaced right away (as before)

        self._move_acc += dt
        interval = 1.0 / self.speed
        while self.state == STATE_PLAYING and self._move_acc >= interval - 1e-9:
            self._move_acc -= interval
            events += self.step()
            interval = 1.0 / self.speed
        return events

    def _catch_ghosts(self):
        events = []
        for g in self.ghosts:
            if g.active and self.snake.body[0] == g.body[0]:
                events.append(("GHOST", g.body[0]))
                self.score += 50
                g.active, g.spawn_timer, g.move_timer = False, GHOST_RESPAWN, 0.0
        if events:
            events += self._check_victory()
        return events

    def _check_victory(self):
        if self.state != STATE_PLAYING or self.level_score < self.target:
            return []
        self.state = STATE_VICTORY
        if self.difficulty == DIFFICULTY_ORDER[-1]:
            self.final_clear = True
            self.end_run()
        return ["VICTORY"]

    # ---- one snake move ----------------------------------------------
    def step(self):
        """Move the snake one cell and resolve what it ran into."""
        events = []
        if self.state != STATE_PLAYING:
            return events
        snake = self.snake
        snake.update()
        events += self._catch_ghosts()
        if self.state != STATE_PLAYING:
            return events

        pu = self.powerup
        if pu.active and snake.body[0] == pu.position:
            events.append("POWER")
            pu.active, pu.spawn_timer = False, self.rng.uniform(*POWERUP_AGAIN)
            if pu.type == "SHIELD":
                self.timers["SHIELD"] = SHIELD_TIME
            elif pu.type == "MULTI":
                self.timers["MULTI"] = MULTI_TIME
            elif pu.type == "SHRINK" and len(snake.body) > 4:
                snake.body = snake.body[: len(snake.body) // 2]
            elif pu.type == "HEART":
                snake.hp = min(MAX_HP, snake.hp + 1)

        col = snake.check_collision(self.obstacles, self.shield_active)
        if col in ["WALL", "SELF"]:
            events.append("CRASH")
            self._game_over()
            return events
        if col == "OBSTACLE":
            events.append("DAMAGE")
            snake.hp -= 1
            snake.invincible_timer = INVINCIBLE_TIME
            if len(snake.body) > 2:
                snake.body = snake.body[:-2]
            if snake.hp <= 0:
                self._game_over()
                return events

        if snake.body[0] == self.food.position:
            events.append("EAT")
            snake.grow()
            ghost_cells = [seg for gh in self.ghosts if gh.active for seg in gh.body]
            pu_cell = [pu.position] if pu.active else []
            self.food.randomize([o.position for o in self.obstacles] + snake.body + ghost_cells + pu_cell)
            self.score += 10 * self.combo_mult * (2 if self.timers["MULTI"] > 0 else 1)
            self.combo_mult, self.timers["COMBO"] = self.combo_mult + 1, COMBO_TIME
            events += self._check_victory()
        return events
