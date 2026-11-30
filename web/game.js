// Snake Game: Elite Edition — game rules for the web version (no drawing).
// Mirrors game.py: change a rule in both files and in both test suites.

export const WIDTH = 600, HEIGHT = 400, GRID = 20;
export const COLS = WIDTH / GRID, ROWS = HEIGHT / GRID;
export const CENTER = [WIDTH / 2, HEIGHT / 2];
export const DIRS = { UP: [0, -GRID], DOWN: [0, GRID], LEFT: [-GRID, 0], RIGHT: [GRID, 0] };
const START_PATH = [0, 1, 2, 3].map((i) => [CENTER[0] + i * GRID, CENTER[1]]); // start cell + 3 ahead

export const DIFFICULTIES = {
  EASY: { speed: 10, target: 200, static: 5, moving: 0, ghosts: 1, obstacleFactor: 0 },
  MEDIUM: { speed: 15, target: 500, static: 8, moving: 2, ghosts: 2, obstacleFactor: 1 },
  HARD: { speed: 25, target: 1000, static: 12, moving: 4, ghosts: 3, obstacleFactor: 2 },
};
export const DIFFICULTY_ORDER = ["EASY", "MEDIUM", "HARD"];
const MAX_SPEED = 35;
export const MAX_HP = 5;
export const POWERUP_TYPES = ["SHIELD", "MULTI", "SHRINK", "HEART"];

// Game time in seconds (same on every difficulty)
const MAX_DT = 0.25;
const SHIELD_TIME = 20, MULTI_TIME = 33, COMBO_TIME = 4, INVINCIBLE_TIME = 4;
const POWERUP_FIRST = [20, 40], POWERUP_AGAIN = [40, 80], POWERUP_LIFETIME = 20;
const GHOST_FIRST = 10, GHOST_GAP = 3.3, GHOST_RESPAWN = 40;

export const sameCell = (a, b) => a[0] === b[0] && a[1] === b[1];
const hasCell = (list, c) => list.some((p) => sameCell(p, c));
const mod = (n, m) => ((n % m) + m) % m;

/** Small seedable random generator: returns () => number in [0, 1). */
export function mulberry32(seed) {
  let a = seed >>> 0;
  return () => {
    a = (a + 0x6d2b79f5) >>> 0;
    let t = a;
    t = Math.imul(t ^ (t >>> 15), t | 1);
    t ^= t + Math.imul(t ^ (t >>> 7), t | 61);
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}

const randInt = (rng, lo, hi) => lo + Math.floor(rng() * (hi - lo)); // [lo, hi)
const uniform = (rng, [lo, hi]) => lo + rng() * (hi - lo);
const choice = (rng, list) => list[Math.floor(rng() * list.length)];
const randomCell = (rng, margin = 0) => [randInt(rng, margin, COLS - margin) * GRID, randInt(rng, margin, ROWS - margin) * GRID];

/** High-score store kept in memory (tests, or when the browser blocks storage). */
export function memoryScores() {
  let list = [];
  return { load: () => list.slice(), save: (l) => { list = l.slice(); } };
}

export function pickButton(rects, selected, pos, enter, clicked) {
  // A click only counts on a button; Enter/Space picks the selected button.
  if (clicked) {
    for (let i = 0; i < rects.length; i++) {
      const r = rects[i];
      if (pos[0] >= r.x && pos[0] < r.x + r.w && pos[1] >= r.y && pos[1] < r.y + r.h) return i;
    }
  }
  if (enter && selected >= 0 && selected < rects.length) return selected;
  return null;
}

export class Snake {
  constructor() {
    this.body = [CENTER.slice()];
    this.direction = DIRS.RIGHT;
    this.pending = []; // turns waiting for the next moves (max 2)
    this.growing = false;
    this.hp = MAX_HP;
    this.invincibleTimer = 0;
  }

  queueDirection(d) {
    const last = this.pending.length ? this.pending[this.pending.length - 1] : this.direction;
    if (sameCell(d, last) || sameCell(d, [-last[0], -last[1]]) || this.pending.length >= 2) return;
    this.pending.push(d);
  }

  update() {
    if (this.pending.length) this.direction = this.pending.shift();
    const head = this.body[0];
    this.body.unshift([head[0] + this.direction[0], head[1] + this.direction[1]]);
    if (!this.growing) this.body.pop();
    else this.growing = false;
  }

  checkCollision(obstacles, shieldActive) {
    const head = this.body[0];
    if (head[0] < 0 || head[0] >= WIDTH || head[1] < 0 || head[1] >= HEIGHT) return "WALL";
    if (hasCell(this.body.slice(1), head)) return "SELF";
    if (this.invincibleTimer <= 0 && !shieldActive && obstacles.some((o) => sameCell(head, o.position))) return "OBSTACLE";
    return null;
  }
}

export class GhostSnake {
  constructor(id = 0) {
    this.body = [];
    this.active = false;
    this.moveTimer = 0;
    this.spawnTimer = GHOST_FIRST + id * GHOST_GAP;
  }

  spawn(invalid, rng) {
    for (;;) {
      const p = randomCell(rng, 2);
      if (!hasCell(invalid, p)) {
        this.body = [p, [p[0] - GRID, p[1]], [p[0] - 2 * GRID, p[1]]];
        this.active = true;
        return;
      }
    }
  }

  move(foodPos, obstacles) {
    if (!this.active) return;
    const head = this.body[0];
    const dx = foodPos[0] - head[0], dy = foodPos[1] - head[1];
    let dir = Math.abs(dx) > Math.abs(dy) ? [dx > 0 ? GRID : -GRID, 0] : [0, dy > 0 ? GRID : -GRID];
    let next = [mod(head[0] + dir[0], WIDTH), mod(head[1] + dir[1], HEIGHT)];
    if (obstacles.some((o) => sameCell(o.position, next))) {
      dir = [dir[1], dir[0]];
      next = [mod(head[0] + dir[0], WIDTH), mod(head[1] + dir[1], HEIGHT)];
    }
    this.body.unshift(next);
    this.body.pop();
  }
}

export class Food {
  constructor(rng = Math.random) {
    this.rng = rng;
    this.position = [0, 0];
    this.randomize([]);
  }

  randomize(invalid) {
    for (;;) {
      const p = randomCell(this.rng);
      if (!hasCell(invalid, p)) { this.position = p; return; }
    }
  }
}

export class PowerUp {
  constructor(rng = Math.random) {
    this.rng = rng;
    this.position = [0, 0];
    this.type = "SHIELD";
    this.active = false;
    this.spawnTimer = 0;
    this.despawnTimer = 0;
  }

  spawn(invalid) {
    this.type = choice(this.rng, POWERUP_TYPES);
    for (;;) {
      const p = randomCell(this.rng);
      if (!hasCell(invalid, p)) {
        this.position = p;
        this.active = true;
        this.despawnTimer = POWERUP_LIFETIME;
        return;
      }
    }
  }
}

export class Obstacle {
  constructor(pos, velocity = [0, 0]) {
    this.position = pos.slice();
    this.velocity = velocity;
    this.isMoving = velocity[0] !== 0 || velocity[1] !== 0;
    this.moveTimer = 0;
  }

  update(dt, interval) {
    if (!this.isMoving) return;
    this.moveTimer += dt;
    while (this.moveTimer >= interval) {
      this.moveTimer -= interval;
      this.position = [mod(this.position[0] + this.velocity[0], WIDTH), mod(this.position[1] + this.velocity[1], HEIGHT)];
    }
  }
}

export class Game {
  constructor({ scores = memoryScores(), rng = Math.random } = {}) {
    this.scores = scores;
    this.rng = rng;
    try { this.highScores = scores.load() || []; } catch { this.highScores = []; }
    this.state = "MENU";
    this.difficulty = "MEDIUM";
    this.saved = false;
    this.score = 0;
    this.levelStartScore = 0;
    this.resetBoard();
  }

  // ---- setup
  resetBoard() {
    const cfg = DIFFICULTIES[this.difficulty];
    this.snake = new Snake();
    this.obstacles = [];
    for (let i = 0; i < cfg.static; i++) this.obstacles.push(new Obstacle(this.freeStartCell()));
    for (let i = 0; i < cfg.moving; i++) {
      const p = this.freeStartCell();
      const g = choice(this.rng, [GRID, -GRID]);
      this.obstacles.push(new Obstacle(p, this.rng() > 0.5 ? [g, 0] : [0, g]));
    }
    this.food = new Food(this.rng);
    this.food.randomize([...this.obstacles.map((o) => o.position), ...this.snake.body]);
    this.powerup = new PowerUp(this.rng);
    this.powerup.spawnTimer = uniform(this.rng, POWERUP_FIRST);
    this.ghosts = Array.from({ length: cfg.ghosts }, (_, i) => new GhostSnake(i));
    this.timers = { SHIELD: 0, MULTI: 0, COMBO: 0 };
    this.comboMult = 1;
    this.finalClear = false;
    this.moveAcc = 0;
  }

  freeStartCell() {
    for (;;) {
      const p = randomCell(this.rng);
      if (!hasCell(START_PATH, p)) return p;
    }
  }

  start(difficulty) {
    this.difficulty = difficulty;
    this.score = 0;
    this.levelStartScore = 0;
    this.saved = false;
    this.resetBoard();
    this.state = "PLAYING";
  }

  nextLevel() {
    this.difficulty = DIFFICULTY_ORDER[DIFFICULTY_ORDER.indexOf(this.difficulty) + 1];
    this.levelStartScore = this.score;
    this.resetBoard();
    this.state = "PLAYING";
  }

  endRun() {
    if (this.saved) return;
    this.saved = true;
    const list = [...this.highScores, { score: this.score, difficulty: this.difficulty }]
      .sort((a, b) => b.score - a.score).slice(0, 5);
    this.highScores = list;
    try { this.scores.save(list); } catch { /* storage blocked: keep playing */ }
  }

  get target() { return DIFFICULTIES[this.difficulty].target; }
  get levelScore() { return this.score - this.levelStartScore; }
  get speed() { return Math.min(MAX_SPEED, DIFFICULTIES[this.difficulty].speed + Math.floor(this.levelScore / 100)); }
  get shieldActive() { return this.timers.SHIELD > 0; }
  get ghostInterval() { return 3 / DIFFICULTIES[this.difficulty].speed; }
  get obstacleInterval() {
    const cfg = DIFFICULTIES[this.difficulty];
    return (5 - cfg.obstacleFactor) / cfg.speed;
  }

  // ---- menus
  options() {
    if (this.state === "MENU") return ["EASY", "MEDIUM", "HARD"];
    if (this.state === "GAME_OVER") return ["PLAY AGAIN", "MAIN MENU"];
    if (this.state === "VICTORY") return this.finalClear ? ["MAIN MENU"] : ["NEXT LEVEL", "MAIN MENU"];
    return [];
  }

  choose(label) {
    if (label in DIFFICULTIES) this.start(label);
    else if (label === "PLAY AGAIN") this.start(this.difficulty);
    else if (label === "NEXT LEVEL") this.nextLevel();
    else if (label === "MAIN MENU") {
      if (this.state === "VICTORY") this.endRun();
      this.state = "MENU";
    }
  }

  /** Page closed: save the run if it has points. */
  onQuit() {
    if ((this.state === "PLAYING" || this.state === "VICTORY") && this.score > 0) this.endRun();
  }

  queueDirection(name) {
    if (this.state === "PLAYING" && DIRS[name]) this.snake.queueDirection(DIRS[name]);
  }

  gameOver() {
    this.endRun();
    this.state = "GAME_OVER";
  }

  occupied(extra = []) {
    return [...this.obstacles.map((o) => o.position), ...this.snake.body, ...extra];
  }

  // ---- time
  update(dt) {
    const events = [];
    if (this.state !== "PLAYING") return events;
    dt = Math.min(dt, MAX_DT);
    for (const k of Object.keys(this.timers)) this.timers[k] = Math.max(0, this.timers[k] - dt);
    if (this.timers.COMBO <= 0) this.comboMult = 1;
    this.snake.invincibleTimer = Math.max(0, this.snake.invincibleTimer - dt);

    for (const g of this.ghosts) {
      if (!g.active) {
        g.spawnTimer -= dt;
        if (g.spawnTimer <= 0) g.spawn(this.occupied([this.food.position]), this.rng);
        continue;
      }
      g.moveTimer += dt;
      while (g.active && g.moveTimer >= this.ghostInterval) {
        g.moveTimer -= this.ghostInterval;
        g.move(this.food.position, this.obstacles);
        if (sameCell(g.body[0], this.food.position)) {
          events.push("GHOST_EAT");
          this.food.randomize(this.occupied(this.ghostCells()));
          this.comboMult = 1;
          this.timers.COMBO = 0;
        }
        events.push(...this.catchGhosts());
      }
      if (this.state !== "PLAYING") return events;
    }
    for (const o of this.obstacles) o.update(dt, this.obstacleInterval);

    const pu = this.powerup;
    if (!pu.active) {
      pu.spawnTimer -= dt;
      if (pu.spawnTimer <= 0) pu.spawn(this.occupied([this.food.position]));
    } else {
      pu.despawnTimer -= dt;
      if (pu.despawnTimer <= 0) {
        pu.active = false;
        pu.spawnTimer = 0; // a missed one is replaced right away
      }
    }

    this.moveAcc += dt;
    let interval = 1 / this.speed;
    while (this.state === "PLAYING" && this.moveAcc >= interval - 1e-9) {
      this.moveAcc -= interval;
      events.push(...this.step());
      interval = 1 / this.speed;
    }
    return events;
  }

  ghostCells() {
    return this.ghosts.filter((g) => g.active).flatMap((g) => g.body);
  }

  catchGhosts() {
    const events = [];
    for (const g of this.ghosts) {
      if (g.active && sameCell(this.snake.body[0], g.body[0])) {
        events.push({ type: "GHOST", pos: g.body[0] });
        this.score += 50;
        g.active = false;
        g.spawnTimer = GHOST_RESPAWN;
        g.moveTimer = 0;
      }
    }
    if (events.length) events.push(...this.checkVictory());
    return events;
  }

  checkVictory() {
    if (this.state !== "PLAYING" || this.levelScore < this.target) return [];
    this.state = "VICTORY";
    if (this.difficulty === DIFFICULTY_ORDER[DIFFICULTY_ORDER.length - 1]) {
      this.finalClear = true;
      this.endRun();
    }
    return ["VICTORY"];
  }

  // ---- one snake move
  step() {
    const events = [];
    if (this.state !== "PLAYING") return events;
    const snake = this.snake;
    snake.update();
    events.push(...this.catchGhosts());
    if (this.state !== "PLAYING") return events;

    const pu = this.powerup;
    if (pu.active && sameCell(snake.body[0], pu.position)) {
      events.push("POWER");
      pu.active = false;
      pu.spawnTimer = uniform(this.rng, POWERUP_AGAIN);
      if (pu.type === "SHIELD") this.timers.SHIELD = SHIELD_TIME;
      else if (pu.type === "MULTI") this.timers.MULTI = MULTI_TIME;
      else if (pu.type === "SHRINK" && snake.body.length > 4) snake.body = snake.body.slice(0, Math.floor(snake.body.length / 2));
      else if (pu.type === "HEART") snake.hp = Math.min(MAX_HP, snake.hp + 1);
    }

    const col = snake.checkCollision(this.obstacles, this.shieldActive);
    if (col === "WALL" || col === "SELF") {
      events.push("CRASH");
      this.gameOver();
      return events;
    }
    if (col === "OBSTACLE") {
      events.push("DAMAGE");
      snake.hp -= 1;
      snake.invincibleTimer = INVINCIBLE_TIME;
      if (snake.body.length > 2) snake.body = snake.body.slice(0, -2);
      if (snake.hp <= 0) {
        this.gameOver();
        return events;
      }
    }

    if (sameCell(snake.body[0], this.food.position)) {
      events.push("EAT");
      snake.growing = true;
      const puCell = pu.active ? [pu.position] : [];
      this.food.randomize(this.occupied([...this.ghostCells(), ...puCell]));
      this.score += 10 * this.comboMult * (this.timers.MULTI > 0 ? 2 : 1);
      this.comboMult += 1;
      this.timers.COMBO = COMBO_TIME;
      events.push(...this.checkVictory());
    }
    return events;
  }
}
