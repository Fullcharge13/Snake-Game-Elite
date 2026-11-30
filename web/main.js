// Snake Game: Elite Edition — web: drawing, keyboard/touch input, sound.
// All game rules live in game.js; screen placement in layout.js.
import { DIRS, GRID, HEIGHT, MAX_HP, WIDTH, Game, pickButton } from "./game.js";
import { computeLayout, swipeDirection } from "./layout.js";

const C = {
  bg: "#0f0f14", grid: "#19191e", snake: "#00ff64", snakeBorder: "#00c850", shield: "#6496ff", shieldBorder: "#5078c8",
  food: "#ff3232", foodBorder: "#c82828", obstacle: "#78788c", obstacleBorder: "#50505a", text: "#f0f0fa",
  button: "#323241", buttonSelect: "#64648c", ghost: "rgba(150,150,255,", ghostBorder: "rgba(100,100,200,",
  pad: "rgba(255,255,255,0.10)", padActive: "rgba(255,255,255,0.28)", gold: "#ffd700",
};
const POWER_COLORS = { SHIELD: "#6464ff", MULTI: "#ffd700", SHRINK: "#c864ff", HEART: "#ff64c8" };
const FONT = "system-ui, -apple-system, 'Segoe UI', Roboto, sans-serif";
const SCORE_KEY = "snakeEliteScores", MUTE_KEY = "snakeEliteMuted";

// ---- storage (private mode may block it: then scores just live in memory)
const storage = {
  get(key) { try { return localStorage.getItem(key); } catch { return null; } },
  set(key, v) { try { localStorage.setItem(key, v); } catch { /* blocked */ } },
};
const scores = {
  load: () => JSON.parse(storage.get(SCORE_KEY) || "[]"),
  save: (list) => storage.set(SCORE_KEY, JSON.stringify(list)),
};

// ---- sound: square-wave beeps like the Python version, started on first input
const SOUNDS = { EAT: [600, 0.1], POWER: [900, 0.1], CRASH: [150, 0.3], DAMAGE: [100, 0.2], VICTORY: [800, 0.4], CLICK: [800, 0.03] };
let audio = null, muted = storage.get(MUTE_KEY) === "1";
function unlockAudio() {
  if (audio) { if (audio.state === "suspended") audio.resume(); return; }
  const Ctx = window.AudioContext || window.webkitAudioContext;
  if (Ctx) audio = new Ctx();
}
function play(name) {
  if (muted || !audio || !SOUNDS[name]) return;
  const [freq, dur] = SOUNDS[name];
  const t = audio.currentTime, osc = audio.createOscillator(), gain = audio.createGain();
  osc.type = "square";
  osc.frequency.value = freq;
  gain.gain.setValueAtTime(0.06, t);
  gain.gain.setValueAtTime(0.06, t + dur * 0.8);
  gain.gain.linearRampToValueAtTime(0, t + dur);
  osc.connect(gain).connect(audio.destination);
  osc.start(t);
  osc.stop(t + dur);
}

// ---- state
const canvas = document.getElementById("game");
const ctx = canvas.getContext("2d");
const game = new Game({ scores });
const isTouch = matchMedia("(pointer: coarse)").matches || "ontouchstart" in window;
let layout, viewW, viewH;
let paused = false, selected = 0, particles = [], shake = { power: 0, time: 0 };
const pressed = {}; // pad buttons being held, for highlight

function resize() {
  const wasLandscape = viewW > viewH;
  viewW = window.innerWidth;
  viewH = window.innerHeight;
  // Turning the phone mid-game pauses it (the snake would keep moving during the rotation).
  if (isTouch && layout && wasLandscape !== viewW > viewH) setPaused(true);
  // Exact CSS size, so touches line up with what is drawn even on browsers without dvh units.
  canvas.style.width = `${viewW}px`;
  canvas.style.height = `${viewH}px`;
  const dpr = window.devicePixelRatio || 1;
  canvas.width = Math.round(viewW * dpr);
  canvas.height = Math.round(viewH * dpr);
  ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
  layout = computeLayout(viewW, viewH, isTouch);
}
window.addEventListener("resize", resize);
resize();

// Menu screens are laid out in screen pixels so buttons stay finger-sized on phones.
// Tall screens: text on top, buttons in a column. Short screens: buttons in one row at the bottom.
function menuLines() {
  const big = Math.min(48, viewW / 8);
  if (game.state === "MENU") {
    const best = game.highScores[0]?.score ?? 0;
    return [
      ["SNAKE GAME", big, C.snake, "800"],
      ["ELITE EDITION", big * 0.38, "#b4b4c8", "600"],
      [`BEST SCORE: ${best}`, 15, "#c8c8c8", "normal"],
      [isTouch ? "Swipe or use the arrow buttons" : "Arrow keys / WASD · P pause · M mute", 13, "#8c8ca0", "normal"],
    ];
  }
  if (game.state === "GAME_OVER") {
    const lines = [["GAME OVER", big, C.food, "800"], [`FINAL SCORE: ${game.score}`, 20, C.text, "normal"]];
    if (!isTouch) lines.push(["R to restart", 13, "#8c8ca0", "normal"]);
    return lines;
  }
  return [
    [game.finalClear ? "ALL CLEAR!" : "VICTORY!", big, C.gold, "800"],
    [game.finalClear ? `FINAL SCORE: ${game.score}` : `LEVEL ${game.difficulty} CLEARED!`, 20, C.text, "normal"],
  ];
}

function menuLayout() {
  const n = game.options().length, gap = 12, M = 8;
  let lines = menuLines();
  const height = (ls) => ls.reduce((t, l) => t + l[1] * 1.3, 0);
  let rects;
  // Tall: a column of buttons, text block just above it
  const w = Math.min(280, viewW - 40), h = 52;
  const colH = n * h + (n - 1) * gap;
  let top = Math.min(Math.max(viewH * (game.state === "MENU" ? 0.38 : 0.48), 150), viewH - colH - M);
  top = Math.max(top, M + height(lines) + 20);
  if (top + colH <= viewH - M) {
    rects = Array.from({ length: n }, (_, i) => ({ x: (viewW - w) / 2, y: top + i * (h + gap), w, h }));
  } else {
    // Short: one row of buttons at the bottom, text shrunk to fit above it
    const rh = 48, rw = Math.min(200, (viewW - 2 * 20 - (n - 1) * gap) / n);
    const rowY = viewH - rh - M - 4;
    const x0 = (viewW - (n * rw + (n - 1) * gap)) / 2;
    rects = Array.from({ length: n }, (_, i) => ({ x: x0 + i * (rw + gap), y: rowY, w: rw, h: rh }));
    const room = rowY - 12 - M;
    const k = Math.min(1, room / height(lines));
    lines = lines.map(([t, size, c, wt]) => [t, size * k, c, wt]);
    top = M + 12 + height(lines) + Math.max(0, (room - height(lines)) / 2);
  }
  // Text block ends 20px above the buttons (vertically centred in the space in short mode)
  const textBottom = rects[0].y - (rects.length > 1 && rects[1].y === rects[0].y ? Math.max(12, (rects[0].y - M - height(lines)) / 2) : 20);
  let y = textBottom - height(lines);
  const titleTop = y;
  const placed = lines.map(([t, size, c, wt]) => {
    const line = { text: t, size, color: c, weight: wt, y: y + size * 0.65 };
    y += size * 1.3;
    return line;
  });
  return { rects, lines: placed, titleTop, textBottom };
}

function menuRects() { return menuLayout().rects; }

const inRect = (r, x, y) => x >= r.x && x < r.x + r.w && y >= r.y && y < r.y + r.h;

// ---- actions
function choose(index) {
  const label = game.options()[index];
  if (label === undefined) return;
  play("CLICK");
  game.choose(label);
  selected = 0;
  particles = [];
}

function setPaused(p) {
  paused = p && game.state === "PLAYING";
}

function toggleMute() {
  muted = !muted;
  storage.set(MUTE_KEY, muted ? "1" : "0");
}

function handleEvents(events) {
  for (const ev of events) {
    const name = typeof ev === "string" ? ev : ev.type;
    if (name === "GHOST") { play("POWER"); burst(ev.pos, "rgb(150,150,255)", 20, 3); }
    else if (name === "GHOST_EAT") play("EAT");
    else if (name === "POWER") { play("POWER"); burst(game.snake.body[0], "#fff", 15, 2); }
    else if (name === "CRASH") { play("CRASH"); startShake(8, 1.0); }
    else if (name === "DAMAGE") { play("DAMAGE"); startShake(10, 0.67); }
    else if (name === "EAT") { play("EAT"); startShake(3, 0.33); }
    else if (name === "VICTORY") play("VICTORY");
  }
  if (game.state !== "PLAYING") { selected = 0; paused = false; }
}

// ---- keyboard
const KEY_DIRS = { ArrowUp: "UP", ArrowDown: "DOWN", ArrowLeft: "LEFT", ArrowRight: "RIGHT", w: "UP", s: "DOWN", a: "LEFT", d: "RIGHT", W: "UP", S: "DOWN", A: "LEFT", D: "RIGHT" };
window.addEventListener("keydown", (e) => {
  unlockAudio();
  if (["ArrowUp", "ArrowDown", "ArrowLeft", "ArrowRight", " "].includes(e.key)) e.preventDefault();
  if (e.key === "m" || e.key === "M") return toggleMute();
  if (game.state === "PLAYING") {
    if (e.key === "p" || e.key === "P" || e.key === "Escape") return setPaused(!paused);
    if (paused) { if (e.key === "Enter" || e.key === " ") setPaused(false); return; }
    if (KEY_DIRS[e.key]) game.queueDirection(KEY_DIRS[e.key]);
    return;
  }
  const n = game.options().length;
  if (e.key === "ArrowUp" || e.key === "w" || e.key === "W") selected = (selected - 1 + n) % n;
  else if (e.key === "ArrowDown" || e.key === "s" || e.key === "S") selected = (selected + 1) % n;
  else if (e.key === "Enter" || e.key === " ") choose(pickButton(menuRects(), selected, [-1, -1], true, false));
  else if ((e.key === "r" || e.key === "R") && game.state === "GAME_OVER") choose(game.options().indexOf("PLAY AGAIN"));
});

// ---- pointer (touch and mouse)
// A swipe follows only the finger that started it; a menu button needs a press that
// started on the menu screen (so a finger lifted right after dying presses nothing).
let swipeStart = null, swipeId = null, menuPointer = null;
canvas.addEventListener("pointerdown", (e) => {
  unlockAudio();
  const x = e.clientX, y = e.clientY;
  if (game.state !== "PLAYING") { menuPointer = e.pointerId; return; }
  const hud = layout.hud;
  if (inRect(hud.mute, x, y)) return toggleMute();
  if (inRect(hud.pause, x, y)) return setPaused(!paused);
  if (paused) return setPaused(false);
  if (layout.pad) {
    for (const [dir, r] of Object.entries(layout.pad.buttons)) {
      if (inRect(r, x, y)) {
        game.queueDirection(dir);
        pressed[dir] = performance.now();
        return;
      }
    }
  }
  swipeStart = [x, y];
  swipeId = e.pointerId;
  canvas.setPointerCapture?.(e.pointerId);
});
canvas.addEventListener("pointermove", (e) => {
  const x = e.clientX, y = e.clientY;
  if (game.state !== "PLAYING") {
    if (e.pointerType === "mouse") menuRects().forEach((r, i) => { if (inRect(r, x, y)) selected = i; });
    return;
  }
  if (!swipeStart || e.pointerId !== swipeId) return;
  const dir = swipeDirection(x - swipeStart[0], y - swipeStart[1]);
  if (dir) {
    game.queueDirection(dir);
    swipeStart = [x, y]; // keep dragging to turn again
  }
});
const endSwipe = (e) => {
  if (e.pointerId === swipeId) { swipeStart = null; swipeId = null; }
  if (e.pointerId === menuPointer && e.type === "pointercancel") menuPointer = null;
};
canvas.addEventListener("pointercancel", endSwipe);
canvas.addEventListener("pointerup", (e) => {
  endSwipe(e);
  if (game.state === "PLAYING" || e.pointerId !== menuPointer) return;
  menuPointer = null;
  const picked = pickButton(menuRects(), selected, [e.clientX, e.clientY], false, true);
  if (picked !== null) choose(picked);
});
canvas.addEventListener("contextmenu", (e) => e.preventDefault());

// Leaving the tab pauses; closing the page saves a run that has points.
document.addEventListener("visibilitychange", () => { if (document.visibilityState === "hidden") setPaused(true); });
window.addEventListener("blur", () => setPaused(true));
window.addEventListener("pagehide", () => game.onQuit());

// ---- effects (positions in board pixels, time in seconds)
function burst(pos, color, count, spread) {
  for (let i = 0; i < count; i++) {
    particles.push({ x: pos[0] + GRID / 2, y: pos[1] + GRID / 2, vx: (Math.random() * 2 - 1) * spread, vy: (Math.random() * 2 - 1) * spread, life: 1, color });
  }
}
function startShake(power, seconds) { shake = { power, time: seconds }; }

// ---- drawing helpers
function roundRect(x, y, w, h, r, fill) {
  ctx.beginPath();
  ctx.roundRect ? ctx.roundRect(x, y, w, h, r) : ctx.rect(x, y, w, h);
  ctx.fillStyle = fill;
  ctx.fill();
}
function cell(pos, border, fill, r) {
  roundRect(pos[0], pos[1], GRID, GRID, r + 1, border);
  roundRect(pos[0] + 2, pos[1] + 2, GRID - 4, GRID - 4, r, fill);
}
function heart(x, y, s, color) {
  ctx.beginPath();
  ctx.moveTo(x, y + s * 0.3);
  ctx.bezierCurveTo(x, y, x - s * 0.5, y, x - s * 0.5, y + s * 0.3);
  ctx.bezierCurveTo(x - s * 0.5, y + s * 0.6, x, y + s * 0.8, x, y + s);
  ctx.bezierCurveTo(x, y + s * 0.8, x + s * 0.5, y + s * 0.6, x + s * 0.5, y + s * 0.3);
  ctx.bezierCurveTo(x + s * 0.5, y, x, y, x, y + s * 0.3);
  ctx.fillStyle = color;
  ctx.fill();
}
function text(str, x, y, size, color, align = "left", weight = "normal") {
  ctx.font = `${weight} ${size}px ${FONT}`;
  ctx.fillStyle = color;
  ctx.textAlign = align;
  ctx.textBaseline = "middle";
  ctx.fillText(str, x, y);
}

function drawBoard(dt) {
  const { board, scale } = layout;
  let ox = 0, oy = 0;
  if (shake.time > 0) {
    shake.time -= dt;
    ox = (Math.random() * 2 - 1) * shake.power;
    oy = (Math.random() * 2 - 1) * shake.power;
  }
  ctx.save();
  ctx.translate(board.x + ox * scale, board.y + oy * scale);
  ctx.scale(scale, scale);
  ctx.beginPath();
  ctx.rect(0, 0, WIDTH, HEIGHT);
  ctx.clip();
  ctx.fillStyle = C.bg;
  ctx.fillRect(0, 0, WIDTH, HEIGHT);
  ctx.strokeStyle = C.grid;
  ctx.lineWidth = 1;
  ctx.beginPath();
  for (let x = 0; x <= WIDTH; x += GRID) { ctx.moveTo(x + 0.5, 0); ctx.lineTo(x + 0.5, HEIGHT); }
  for (let y = 0; y <= HEIGHT; y += GRID) { ctx.moveTo(0, y + 0.5); ctx.lineTo(WIDTH, y + 0.5); }
  ctx.stroke();

  if (game.state !== "MENU") {
    const s = game.snake;
    const blink = s.invincibleTimer > 0 && Math.floor(s.invincibleTimer * 10) % 2 === 0;
    if (!blink) {
      const [fill, border] = game.shieldActive ? [C.shield, C.shieldBorder] : [C.snake, C.snakeBorder];
      for (const seg of s.body) cell(seg, border, fill, 3);
      const h = s.body[0], d = s.direction;
      const eyes = d === DIRS.RIGHT ? [[14, 5], [14, 15]] : d === DIRS.LEFT ? [[6, 5], [6, 15]] : d === DIRS.DOWN ? [[5, 14], [15, 14]] : [[5, 6], [15, 6]];
      ctx.fillStyle = "#000";
      for (const [ex, ey] of eyes) { ctx.beginPath(); ctx.arc(h[0] + ex, h[1] + ey, 2, 0, Math.PI * 2); ctx.fill(); }
    }
    for (const g of game.ghosts) {
      if (!g.active) continue;
      g.body.forEach((seg, i) => cell(seg, C.ghostBorder + (i ? 0.47 : 0.7) + ")", C.ghost + (i ? 0.47 : 0.7) + ")", 3));
    }
    cell(game.food.position, C.foodBorder, C.food, 4);
    const pu = game.powerup;
    if (pu.active) {
      const [cx, cy] = [pu.position[0] + GRID / 2, pu.position[1] + GRID / 2];
      ctx.beginPath(); ctx.arc(cx, cy, GRID / 2 - 2, 0, Math.PI * 2); ctx.fillStyle = POWER_COLORS[pu.type]; ctx.fill();
      ctx.beginPath(); ctx.arc(cx, cy, GRID / 2 - 4, 0, Math.PI * 2); ctx.strokeStyle = "#fff"; ctx.stroke();
    }
    for (const o of game.obstacles) cell(o.position, C.obstacleBorder, C.obstacle, 3);
  }

  particles = particles.filter((p) => p.life > 0);
  for (const p of particles) {
    p.x += p.vx * dt * 30;
    p.y += p.vy * dt * 30;
    p.life -= 1.5 * dt;
    ctx.globalAlpha = Math.max(0, p.life);
    ctx.fillStyle = p.color;
    ctx.fillRect(p.x, p.y, 4, 4);
  }
  ctx.globalAlpha = 1;
  ctx.restore();
}

function drawHud() {
  const { board, scale, hud } = layout;
  const f = Math.max(12, 15 * Math.min(1.4, scale * 1.3));
  const hs0 = Math.max(12, 16 * Math.min(1.3, scale * 1.4));
  const panelH = 14 + f * 2.2 + hs0 * (game.comboMult > 1 ? 2.4 : 1.2);
  roundRect(board.x + 2, board.y + 2, Math.max(hs0 * 6.2, f * 7.5), panelH, 8, "rgba(8,8,11,0.6)");
  text(`SCORE ${game.score}`, board.x + 8, board.y + 14, f, C.text, "left", "600");
  text(`LEVEL ${game.levelScore} / ${game.target}`, board.x + 8, board.y + 14 + f * 1.2, f * 0.85, "#b4b4c8");
  const hs = Math.max(12, 16 * Math.min(1.3, scale * 1.4));
  for (let i = 0; i < MAX_HP; i++) heart(board.x + 8 + hs * 0.5 + i * hs * 1.15, board.y + 14 + f * 2.2, hs, i < game.snake.hp ? "#ff3232" : "rgba(255,255,255,0.15)");
  if (game.comboMult > 1) text(`COMBO x${game.comboMult}!`, board.x + 8, board.y + 14 + f * 2.2 + hs * 1.6, f, "#ff6464", "left", "700");
  const timers = [["SHIELD", 20, C.shield], ["MULTI", 33, C.gold]].filter(([k]) => game.timers[k] > 0);
  timers.forEach(([k, max, color], i) => {
    const w = Math.min(120, board.w * 0.25), y = board.y + board.h - 10 - i * 10;
    ctx.fillStyle = "rgba(255,255,255,0.12)"; ctx.fillRect(board.x + 8, y, w, 5);
    ctx.fillStyle = color; ctx.fillRect(board.x + 8, y, w * game.timers[k] / max, 5);
  });
  // pause and mute buttons
  roundRect(hud.pause.x, hud.pause.y, hud.pause.w, hud.pause.h, 10, "rgba(255,255,255,0.10)");
  ctx.fillStyle = C.text;
  const p = hud.pause;
  if (paused) {
    ctx.beginPath(); ctx.moveTo(p.x + 16, p.y + 12); ctx.lineTo(p.x + 32, p.y + 22); ctx.lineTo(p.x + 16, p.y + 32); ctx.fill();
  } else {
    ctx.fillRect(p.x + 14, p.y + 12, 6, 20); ctx.fillRect(p.x + 24, p.y + 12, 6, 20);
  }
  const m = hud.mute;
  roundRect(m.x, m.y, m.w, m.h, 10, "rgba(255,255,255,0.10)");
  ctx.fillStyle = C.text;
  ctx.beginPath(); ctx.moveTo(m.x + 10, m.y + 18); ctx.lineTo(m.x + 16, m.y + 18); ctx.lineTo(m.x + 24, m.y + 11);
  ctx.lineTo(m.x + 24, m.y + 33); ctx.lineTo(m.x + 16, m.y + 26); ctx.lineTo(m.x + 10, m.y + 26); ctx.fill();
  ctx.strokeStyle = C.text; ctx.lineWidth = 2;
  ctx.beginPath();
  if (muted) { ctx.moveTo(m.x + 28, m.y + 17); ctx.lineTo(m.x + 36, m.y + 27); ctx.moveTo(m.x + 36, m.y + 17); ctx.lineTo(m.x + 28, m.y + 27); }
  else { ctx.arc(m.x + 26, m.y + 22, 7, -0.9, 0.9); }
  ctx.stroke();
}

function drawPad() {
  if (!layout.pad || game.state !== "PLAYING") return;
  const now = performance.now();
  const arrows = { UP: -Math.PI / 2, DOWN: Math.PI / 2, LEFT: Math.PI, RIGHT: 0 };
  for (const [dir, r] of Object.entries(layout.pad.buttons)) {
    roundRect(r.x, r.y, r.w, r.h, 14, now - (pressed[dir] || 0) < 120 ? C.padActive : C.pad);
    ctx.save();
    ctx.translate(r.x + r.w / 2, r.y + r.h / 2);
    ctx.rotate(arrows[dir]);
    const s = r.w * 0.22;
    ctx.beginPath(); ctx.moveTo(s, 0); ctx.lineTo(-s * 0.7, -s); ctx.lineTo(-s * 0.7, s); ctx.closePath();
    ctx.fillStyle = "rgba(255,255,255,0.75)";
    ctx.fill();
    ctx.restore();
  }
}

function drawOverlay() {
  if (game.state === "PLAYING") {
    if (paused) {
      ctx.fillStyle = "rgba(0,0,0,0.6)";
      ctx.fillRect(0, 0, viewW, viewH);
      text("PAUSED", viewW / 2, viewH / 2 - 20, 40, C.text, "center", "800");
      text(isTouch ? "Tap to continue" : "Press P or click to continue", viewW / 2, viewH / 2 + 24, 18, "#b4b4c8", "center");
    }
    return;
  }
  ctx.fillStyle = game.state === "MENU" ? C.bg : "rgba(0,0,0,0.72)";
  ctx.fillRect(0, 0, viewW, viewH);
  const { rects, lines } = menuLayout();
  for (const l of lines) text(l.text, viewW / 2, l.y, l.size, l.color, "center", l.weight);
  game.options().forEach((label, i) => {
    const r = rects[i];
    roundRect(r.x, r.y, r.w, r.h, 10, i === selected ? C.buttonSelect : C.button);
    ctx.strokeStyle = "#b4b4b4"; ctx.lineWidth = 2;
    ctx.beginPath(); ctx.roundRect ? ctx.roundRect(r.x, r.y, r.w, r.h, 10) : ctx.rect(r.x, r.y, r.w, r.h); ctx.stroke();
    text(label, r.x + r.w / 2, r.y + r.h / 2 + 1, 20, C.text, "center", "600");
  });
}

// ---- main loop: draw every frame, game time in real seconds
let last = performance.now();
function frame(now) {
  const dt = Math.min((now - last) / 1000, 0.25);
  last = now;
  if (game.state === "PLAYING" && !paused) handleEvents(game.update(dt));
  ctx.fillStyle = "#08080b";
  ctx.fillRect(0, 0, viewW, viewH);
  drawBoard(paused ? 0 : dt);
  if (game.state === "PLAYING") { drawHud(); drawPad(); }
  drawOverlay();
  requestAnimationFrame(frame);
}
requestAnimationFrame(frame);

// For automated browser checks
window.__game = game;
window.__ui = { menuRects, menuLayout, layout: () => layout, paused: () => paused };
