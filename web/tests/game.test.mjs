// Same rule tests as tests/test_game.py, for the web version.
import { test } from "node:test";
import assert from "node:assert/strict";
import {
  COLS, ROWS, GRID, DIRS, Food, Game, GhostSnake, Obstacle, memoryScores, mulberry32, pickButton, sameCell,
} from "../game.js";

const cell = (x, y) => [x * GRID, y * GRID];

function makeGame(difficulty = "EASY", seed = 0, scores = memoryScores()) {
  const g = new Game({ scores, rng: mulberry32(seed) });
  g.start(difficulty);
  return g;
}

function clearBoard(g) {
  g.obstacles = [];
  g.ghosts = [];
  g.powerup.active = false;
  g.powerup.spawnTimer = 1e9;
  g.food.position = [0, 0];
}

function eatIntoVictory(g) {
  clearBoard(g);
  g.snake.body = [[300, 200]];
  g.snake.direction = DIRS.RIGHT;
  g.food.position = [320, 200];
  g.score = g.levelStartScore + g.target - 10;
  g.step();
}

function runFor(g, seconds, dt = 0.01) {
  const events = [];
  for (let i = 0; i < Math.round(seconds / dt); i++) events.push(...g.update(dt));
  return events;
}

// ---- Bug 1: spawning on obstacles
test("food never spawns on obstacle", () => {
  const free = [100, 100];
  const obstacles = [];
  for (let x = 0; x < COLS; x++) for (let y = 0; y < ROWS; y++) {
    if (!sameCell(cell(x, y), free)) obstacles.push(new Obstacle(cell(x, y)));
  }
  const food = new Food(mulberry32(0));
  food.randomize(obstacles.map((o) => o.position));
  assert.deepEqual(food.position, free);
});

test("moving obstacle position stays comparable with cells", () => {
  const o = new Obstacle([0, 0], [GRID, 0]);
  for (let i = 0; i < 10; i++) o.update(0.2, 0.2);
  assert.ok(Array.from({ length: COLS }, (_, x) => cell(x, 0)).some((c) => sameCell(c, o.position)));
});

// ---- Bug 2: quick turns
test("two quick turns do not reverse", () => {
  const g = makeGame();
  clearBoard(g);
  g.snake.body = [[300, 200], [280, 200], [260, 200]];
  g.snake.direction = DIRS.RIGHT;
  g.queueDirection("UP");
  g.queueDirection("LEFT");
  g.step();
  assert.equal(g.state, "PLAYING");
  assert.deepEqual(g.snake.body[0], [300, 180]);
  g.step();
  assert.deepEqual(g.snake.body[0], [280, 180]);
});

test("reverse turn ignored", () => {
  const g = makeGame();
  clearBoard(g);
  g.snake.body = [[300, 200], [280, 200], [260, 200]];
  g.snake.direction = DIRS.RIGHT;
  g.queueDirection("LEFT");
  g.step();
  assert.equal(g.state, "PLAYING");
  assert.deepEqual(g.snake.body[0], [320, 200]);
});

// ---- Bug 3: clicks
const RECTS = [0, 1, 2, 3].map((i) => ({ x: 200, y: 140 + i * 60, w: 200, h: 45 }));
test("click outside buttons does nothing", () => {
  assert.equal(pickButton(RECTS, 0, [5, 5], false, true), null);
});
test("click on button picks it", () => {
  assert.equal(pickButton(RECTS, 0, [300, 270], false, true), 2);
});
test("enter picks selected", () => {
  assert.equal(pickButton(RECTS, 3, [5, 5], true, false), 3);
});

// ---- Bug 4: timers carry over
test("start resets timers and combo", () => {
  const g = makeGame();
  Object.assign(g.timers, { SHIELD: 100, MULTI: 100, COMBO: 100 });
  g.comboMult = 4;
  g.start("EASY");
  assert.deepEqual(g.timers, { SHIELD: 0, MULTI: 0, COMBO: 0 });
  assert.equal(g.comboMult, 1);
});

// ---- Bug 5: cleared level score
test("victory keeps score into next level", () => {
  const g = makeGame("EASY");
  eatIntoVictory(g);
  assert.equal(g.state, "VICTORY");
  const cleared = g.score;
  g.choose("NEXT LEVEL");
  assert.equal(g.difficulty, "MEDIUM");
  assert.equal(g.score, cleared);
});

test("leaving victory to menu saves score", () => {
  const scores = memoryScores();
  const g = makeGame("EASY", 0, scores);
  eatIntoVictory(g);
  g.choose("MAIN MENU");
  assert.deepEqual(scores.load().map((s) => s.score), [200]);
});

test("end run saves once", () => {
  const scores = memoryScores();
  const g = makeGame("EASY", 0, scores);
  g.score = 120;
  g.endRun();
  g.endRun();
  assert.equal(scores.load().length, 1);
});

// ---- Bug 6: HARD clear is final
test("hard clear is final", () => {
  const scores = memoryScores();
  const g = makeGame("HARD", 0, scores);
  eatIntoVictory(g);
  assert.equal(g.state, "VICTORY");
  assert.equal(g.finalClear, true);
  assert.deepEqual(g.options(), ["MAIN MENU"]);
  assert.equal(scores.load().length, 1);
});

// ---- Bug 7: game over beats victory
test("game over wins over victory same tick", () => {
  const g = makeGame("EASY");
  clearBoard(g);
  g.snake.body = [[300, 200], [280, 200]];
  g.snake.direction = DIRS.RIGHT;
  g.snake.hp = 1;
  g.obstacles = [new Obstacle([320, 200])];
  g.food.position = [320, 200];
  g.score = g.target - 10;
  g.step();
  assert.equal(g.state, "GAME_OVER");
});

test("new game opens on menu", () => {
  assert.equal(new Game({ scores: memoryScores() }).state, "MENU");
});

test("closing window on victory screen saves score", () => {
  const scores = memoryScores();
  const g = makeGame("EASY", 0, scores);
  eatIntoVictory(g);
  g.onQuit();
  assert.deepEqual(scores.load().map((s) => s.score), [200]);
});

// ---- Fixed tick
test("shield lasts same seconds on every difficulty", () => {
  for (const diff of ["EASY", "MEDIUM", "HARD"]) {
    const g = makeGame(diff);
    clearBoard(g);
    g.timers.SHIELD = 20;
    runFor(g, 0.5);
    assert.equal(g.state, "PLAYING");
    assert.ok(Math.abs(g.timers.SHIELD - 19.5) < 1e-6, diff);
  }
});

test("update moves snake at difficulty speed", () => {
  const g = makeGame("EASY");
  clearBoard(g);
  runFor(g, 1.0);
  assert.deepEqual(g.snake.body[0], [300 + 10 * GRID, 200]);
});

test("update caps steps after long pause", () => {
  const g = makeGame("EASY");
  clearBoard(g);
  g.update(5.0);
  assert.equal(g.state, "PLAYING");
  assert.ok(g.snake.body[0][0] <= 300 + 3 * GRID);
});

test("combo expires after its seconds", () => {
  const g = makeGame("HARD");
  clearBoard(g);
  g.comboMult = 3;
  g.timers.COMBO = 0.3;
  runFor(g, 0.4);
  assert.equal(g.comboMult, 1);
});

// ---- Review follow-ups
test("next level starts at its own speed and target", () => {
  const g = makeGame("EASY");
  eatIntoVictory(g);
  g.choose("NEXT LEVEL");
  assert.equal(g.speed, 15);
  assert.equal(g.levelScore, 0);
});

test("closing window mid run saves score", () => {
  const scores = memoryScores();
  const g = makeGame("EASY", 0, scores);
  g.score = 70;
  g.onQuit();
  assert.deepEqual(scores.load().map((s) => s.score), [70]);
});

test("catching ghost can win level", () => {
  const g = makeGame("EASY");
  clearBoard(g);
  g.snake.body = [[300, 200]];
  g.snake.direction = DIRS.RIGHT;
  const ghost = new GhostSnake();
  ghost.body = [[320, 200]];
  ghost.active = true;
  g.ghosts = [ghost];
  g.score = 190;
  g.step();
  assert.equal(g.state, "VICTORY");
});

test("expired powerup is replaced quickly", () => {
  const g = makeGame("EASY");
  clearBoard(g);
  g.powerup.spawnTimer = 0;
  g.update(0.01);
  assert.ok(g.powerup.active);
  g.powerup.despawnTimer = 0.005;
  g.update(0.01);
  g.update(0.01);
  assert.ok(g.powerup.active);
});

test("ghosts and obstacles faster on hard", () => {
  const easy = makeGame("EASY");
  const hard = makeGame("HARD");
  assert.ok(hard.ghostInterval < easy.ghostInterval);
  assert.ok(Math.abs(hard.ghostInterval - 3 / 25) < 1e-9);
  assert.ok(Math.abs(hard.obstacleInterval - 3 / 25) < 1e-9);
});

test("no obstacle starts in snakes path", () => {
  for (let seed = 0; seed < 200; seed++) {
    const g = makeGame("HARD", seed);
    const path = [0, 1, 2, 3].map((i) => [300 + i * GRID, 200]);
    assert.ok(!g.obstacles.some((o) => path.some((p) => sameCell(p, o.position))), `seed ${seed}`);
  }
});

test("eaten food respawns off ghosts and powerup", () => {
  const g = makeGame("EASY");
  clearBoard(g);
  g.snake.body = [[300, 200]];
  g.snake.direction = DIRS.RIGHT;
  g.food.position = [320, 200];
  const free = [0, 0];
  const blocked = [];
  for (let x = 0; x < COLS; x++) for (let y = 0; y < ROWS; y++) {
    const c = cell(x, y);
    if (!sameCell(c, free) && !sameCell(c, [320, 200])) blocked.push(c); // [320,200] = head after move
  }
  const ghost = new GhostSnake();
  ghost.body = blocked.slice(0, -1);
  ghost.active = true;
  g.ghosts = [ghost];
  g.powerup.active = true;
  g.powerup.position = blocked[blocked.length - 1];
  g.step();
  assert.deepEqual(g.food.position, free);
});

test("storage that throws does not crash", () => {
  const broken = { load: () => { throw new Error("blocked"); }, save: () => { throw new Error("blocked"); } };
  const g = makeGame("EASY", 0, broken);
  g.score = 50;
  g.endRun();
  assert.equal(g.highScores[0].score, 50);
});
