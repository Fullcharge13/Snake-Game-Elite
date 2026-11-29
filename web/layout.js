// Where the board and the touch buttons go on screen (CSS pixels), and swipe reading.
import { WIDTH, HEIGHT } from "./game.js";

const MARGIN = 8, GAP = 6, HUD = 44;
const clamp = (v, lo, hi) => Math.max(lo, Math.min(hi, v));
const rect = (x, y, w, h) => ({ x, y, w, h });

/** Direction of a finger movement, or null if it was too short to be a swipe. */
export function swipeDirection(dx, dy, minDist = 24) {
  if (Math.hypot(dx, dy) < minDist) return null;
  if (Math.abs(dx) > Math.abs(dy)) return dx > 0 ? "RIGHT" : "LEFT";
  return dy > 0 ? "DOWN" : "UP";
}

function hudFor(board) {
  const y = board.y + 4, right = board.x + board.w - 4;
  return { pause: rect(right - HUD, y, HUD, HUD), mute: rect(right - 2 * HUD - GAP, y, HUD, HUD) };
}

export function computeLayout(viewW, viewH, isTouch) {
  // Desktop / mouse: biggest board that fits, no buttons.
  if (!isTouch) {
    const scale = Math.min((viewW - 2 * MARGIN) / WIDTH, (viewH - 2 * MARGIN) / HEIGHT);
    const w = WIDTH * scale, h = HEIGHT * scale;
    const board = rect((viewW - w) / 2, (viewH - h) / 2, w, h);
    return { scale, board, pad: null, hud: hudFor(board) };
  }

  if (viewH >= viewW) {
    // Portrait: board on top, a cross of buttons below; the pair is centred vertically.
    const b = clamp(Math.round(viewW / 5), 44, 96);
    const padH = 3 * b + 2 * GAP;
    const scale = Math.min((viewW - 2 * MARGIN) / WIDTH, (viewH - padH - 3 * MARGIN) / HEIGHT);
    const w = WIDTH * scale, h = HEIGHT * scale;
    const top = Math.max(MARGIN, (viewH - (h + MARGIN + padH)) / 2);
    const board = rect((viewW - w) / 2, top, w, h);
    const padTop = top + h + MARGIN, cx = viewW / 2;
    const buttons = {
      UP: rect(cx - b / 2, padTop, b, b),
      LEFT: rect(cx - b / 2 - GAP - b, padTop + b + GAP, b, b),
      RIGHT: rect(cx + b / 2 + GAP, padTop + b + GAP, b, b),
      DOWN: rect(cx - b / 2, padTop + 2 * (b + GAP), b, b),
    };
    return { scale, board, pad: { mode: "below", buttons }, hud: hudFor(board) };
  }

  // Landscape: LEFT/RIGHT on the left side, UP/DOWN on the right side, board between.
  const b = clamp(Math.round(viewH / 5), 44, 80);
  const col = 2 * b + GAP;
  const scale = Math.min((viewW - 2 * col - 4 * MARGIN) / WIDTH, (viewH - 2 * MARGIN) / HEIGHT);
  const w = WIDTH * scale, h = HEIGHT * scale;
  const board = rect((viewW - w) / 2, (viewH - h) / 2, w, h);
  const cy = viewH / 2;
  const rightX = viewW - MARGIN - col + (col - b) / 2;
  const buttons = {
    LEFT: rect(MARGIN, cy - b / 2, b, b),
    RIGHT: rect(MARGIN + b + GAP, cy - b / 2, b, b),
    UP: rect(rightX, cy - b - GAP / 2, b, b),
    DOWN: rect(rightX, cy + GAP / 2, b, b),
  };
  return { scale, board, pad: { mode: "sides", buttons }, hud: hudFor(board) };
}
