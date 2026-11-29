import { test } from "node:test";
import assert from "node:assert/strict";
import { computeLayout, swipeDirection } from "../layout.js";

const inside = (r, W, H) => r.x >= 0 && r.y >= 0 && r.x + r.w <= W && r.y + r.h <= H;
const overlap = (a, b) => a.x < b.x + b.w && b.x < a.x + a.w && a.y < b.y + b.h && b.y < a.y + a.h;
const buttons = (l) => Object.values(l.pad.buttons);

test("tap is not a swipe", () => {
  assert.equal(swipeDirection(10, 5), null);
});

test("swipe right and up", () => {
  assert.equal(swipeDirection(60, 10), "RIGHT");
  assert.equal(swipeDirection(5, -80), "UP");
  assert.equal(swipeDirection(-40, 30), "LEFT");
  assert.equal(swipeDirection(0, 30), "DOWN");
});

test("desktop has no pad", () => {
  const l = computeLayout(1280, 800, false);
  assert.equal(l.pad, null);
  assert.ok(Math.abs(l.board.w - l.board.h * 1.5) < 1e-6);
  assert.ok(inside(l.board, 1280, 800));
});

test("portrait phone pad below", () => {
  const l = computeLayout(390, 844, true);
  assert.equal(l.pad.mode, "below");
  for (const b of buttons(l)) {
    assert.ok(b.w >= 44 && b.h >= 44);
    assert.ok(b.y >= l.board.y + l.board.h, "button below board");
    assert.ok(inside(b, 390, 844));
  }
  assert.ok(inside(l.board, 390, 844));
});

test("small phone fits", () => {
  const l = computeLayout(320, 568, true);
  assert.ok(inside(l.board, 320, 568));
  for (const b of buttons(l)) {
    assert.ok(b.w >= 44 && b.h >= 44);
    assert.ok(inside(b, 320, 568));
    assert.ok(!overlap(b, l.board));
  }
});

test("landscape touch", () => {
  for (const [W, H] of [[568, 320], [844, 390]]) {
    const l = computeLayout(W, H, true);
    assert.equal(l.pad.mode, "sides");
    assert.ok(inside(l.board, W, H));
    const bs = buttons(l);
    for (const b of bs) {
      assert.ok(b.w >= 44 && b.h >= 44);
      assert.ok(inside(b, W, H));
      assert.ok(!overlap(b, l.board));
    }
    for (let i = 0; i < bs.length; i++) for (let j = i + 1; j < bs.length; j++) assert.ok(!overlap(bs[i], bs[j]));
  }
});

test("scale matches board size", () => {
  const l = computeLayout(390, 844, true);
  assert.ok(Math.abs(l.board.w - 600 * l.scale) < 1e-6);
});

test("pause and mute buttons are finger sized and on the board", () => {
  for (const [W, H, touch] of [[320, 568, true], [844, 390, true], [1280, 800, false]]) {
    const l = computeLayout(W, H, touch);
    for (const b of [l.hud.pause, l.hud.mute]) {
      assert.ok(b.w >= 44 && b.h >= 44);
      assert.ok(b.x >= l.board.x && b.x + b.w <= l.board.x + l.board.w && b.y >= l.board.y);
    }
    assert.ok(!overlap(l.hud.pause, l.hud.mute));
  }
});
