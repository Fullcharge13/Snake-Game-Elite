"""Plays the web version in headless Chrome at phone and desktop sizes.

Usage: python web/tests/browser_check.py [screenshot_dir]
Needs: pip install playwright, and Chrome (uses /usr/bin/google-chrome if present,
otherwise `playwright install chromium`).
"""
import functools
import http.server
import os
import sys
import threading

from playwright.sync_api import sync_playwright

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
SHOTS = sys.argv[1] if len(sys.argv) > 1 else os.path.join(ROOT, ".superpowers", "shots")

VIEWPORTS = [
    ("phone_portrait", 390, 844, True),
    ("small_phone", 320, 568, True),
    ("phone_landscape", 844, 390, True),
    ("desktop", 1280, 800, False),
]


class QuietHandler(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass


def serve():
    handler = functools.partial(QuietHandler, directory=ROOT)
    server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    return server


def center(r):
    return r["x"] + r["w"] / 2, r["y"] + r["h"] / 2


def check(browser, url, name, w, h, touch):
    ctx = browser.new_context(viewport={"width": w, "height": h}, has_touch=touch, is_mobile=touch,
                              device_scale_factor=2)
    page = ctx.new_page()
    errors = []
    page.on("pageerror", lambda e: errors.append(f"pageerror: {e}"))
    page.on("console", lambda m: m.type == "error" and errors.append(f"console: {m.text}"))
    page.goto(url)
    page.wait_for_function("window.__game && window.__ui")

    def state():
        return page.evaluate("__game.state")

    def tap(x, y):
        if touch:
            page.touchscreen.tap(x, y)
        else:
            page.mouse.click(x, y)

    assert state() == "MENU", state()
    assert page.evaluate("document.scrollingElement.scrollHeight <= innerHeight + 1"), "page scrolls"
    page.screenshot(path=f"{SHOTS}/{name}_1_menu.png")

    # Start EASY by tapping its button
    rects = page.evaluate("__ui.menuRects()")
    tap(*center(rects[0]))
    page.wait_for_function("__game.state === 'PLAYING'", timeout=2000)
    assert page.evaluate("__game.difficulty") == "EASY"

    # Turn with the on-screen pad (touch) or the keyboard (desktop)
    if touch:
        up = page.evaluate("__ui.layout().pad.buttons.UP")
        tap(*center(up))
    else:
        page.keyboard.press("ArrowUp")
    page.wait_for_function("__game.snake.direction[1] === -20", timeout=2000)

    # Swipe on the board: drag left -> right while going up
    b = page.evaluate("__ui.layout().board")
    cx, cy = center(b)
    page.mouse.move(cx, cy)
    page.mouse.down()
    page.mouse.move(cx + 60, cy + 5, steps=4)
    page.mouse.up()
    page.wait_for_function("__game.snake.direction[0] === 20", timeout=2000)
    page.screenshot(path=f"{SHOTS}/{name}_2_play.png")

    # Leaving the tab pauses the game and freezes the snake
    page.evaluate("""() => {
        Object.defineProperty(document, 'visibilityState', {value: 'hidden', configurable: true});
        document.dispatchEvent(new Event('visibilitychange'));
    }""")
    assert page.evaluate("__ui.paused()"), "not paused when hidden"
    head = page.evaluate("__game.snake.body[0].join()")
    page.wait_for_timeout(500)
    assert page.evaluate("__game.snake.body[0].join()") == head, "snake moved while paused"
    page.evaluate("""() => {
        Object.defineProperty(document, 'visibilityState', {value: 'visible', configurable: true});
        document.dispatchEvent(new Event('visibilitychange'));
    }""")
    page.screenshot(path=f"{SHOTS}/{name}_3_paused.png")
    tap(cx, cy)  # tap to continue
    page.wait_for_function("!__ui.paused()", timeout=2000)

    # No more input: the snake runs into a wall
    page.wait_for_function("__game.state === 'GAME_OVER'", timeout=10000)
    page.screenshot(path=f"{SHOTS}/{name}_4_gameover.png")
    assert page.evaluate("__game.highScores.length") >= 1
    assert page.evaluate("JSON.parse(localStorage.getItem('snakeEliteScores')).length") >= 1

    # Play again from the game over screen
    rects = page.evaluate("__ui.menuRects()")
    tap(*center(rects[0]))
    page.wait_for_function("__game.state === 'PLAYING'", timeout=2000)

    assert not errors, errors
    ctx.close()
    print(f"ok  {name} {w}x{h}")


def touch(cdp, kind, points):
    cdp.send("Input.dispatchTouchEvent", {"type": kind, "touchPoints": [{"x": x, "y": y, "id": i} for i, x, y in points]})


def start_easy_frozen(page):
    """Start EASY and stop game time so input can be inspected."""
    page.evaluate("() => { __game.choose('EASY'); __game.update = () => []; }")


def review_checks(browser, url):
    # 1. A finger lifted right after dying must not press a game-over button
    ctx = browser.new_context(viewport={"width": 390, "height": 844}, has_touch=True, is_mobile=True)
    page = ctx.new_page()
    page.goto(url)
    page.wait_for_function("window.__game && window.__ui")
    cdp = ctx.new_cdp_session(page)
    page.evaluate("__game.choose('EASY')")
    up = page.evaluate("__ui.layout().pad.buttons.UP")
    x, y = up["x"] + up["w"] / 2, up["y"] + 15  # upper part of UP: under PLAY AGAIN once the game ends
    touch(cdp, "touchStart", [(1, x, y)])
    page.evaluate("() => { const s = __game.snake; s.body = [[580, 200]]; s.direction = [20, 0]; s.pending = []; }")
    page.wait_for_function("__game.state === 'GAME_OVER'", timeout=3000)
    touch(cdp, "touchEnd", [])
    page.wait_for_timeout(300)
    assert page.evaluate("__game.state") == "GAME_OVER", "lifting the finger pressed a game-over button"
    ctx.close()
    print("ok  lift after death")

    # 2. A second finger must not turn the snake by itself
    ctx = browser.new_context(viewport={"width": 844, "height": 390}, has_touch=True, is_mobile=True)
    page = ctx.new_page()
    page.goto(url)
    page.wait_for_function("window.__game && window.__ui")
    cdp = ctx.new_cdp_session(page)
    start_easy_frozen(page)
    bx, by = center(page.evaluate("__ui.layout().board"))
    dx, dy = center(page.evaluate("__ui.layout().pad.buttons.DOWN"))
    touch(cdp, "touchStart", [(1, bx, by)])
    touch(cdp, "touchStart", [(1, bx, by), (2, dx, dy)])
    touch(cdp, "touchMove", [(1, bx, by), (2, dx + 3, dy + 3)])
    touch(cdp, "touchEnd", [(1, bx, by)])
    touch(cdp, "touchEnd", [])
    pending = page.evaluate("__game.snake.pending")
    assert pending == [[0, 20]], f"unexpected turns: {pending}"
    ctx.close()
    print("ok  two fingers")

    # 3. Turning the phone mid-game pauses it
    ctx = browser.new_context(viewport={"width": 390, "height": 844}, has_touch=True, is_mobile=True)
    page = ctx.new_page()
    page.goto(url)
    page.wait_for_function("window.__game && window.__ui")
    page.evaluate("__game.choose('EASY')")
    page.set_viewport_size({"width": 844, "height": 390})
    page.wait_for_function("__ui.paused()", timeout=2000)
    ctx.close()
    print("ok  rotation pauses")

    # 4. Short landscape screens: menu text and buttons don't overlap and stay on screen
    for w, h in [(568, 320), (568, 212), (844, 390)]:
        ctx = browser.new_context(viewport={"width": w, "height": h}, has_touch=True, is_mobile=True)
        page = ctx.new_page()
        page.goto(url)
        page.wait_for_function("window.__game && window.__ui")
        m = page.evaluate("__ui.menuLayout()")
        top_of_buttons = min(r["y"] for r in m["rects"])
        assert m["textBottom"] <= top_of_buttons, (w, h, m)
        assert m["titleTop"] >= 0, (w, h, m)
        for r in m["rects"]:
            assert r["y"] + r["h"] <= h and r["x"] >= 0 and r["x"] + r["w"] <= w and r["h"] >= 44, (w, h, r)
        page.screenshot(path=f"{SHOTS}/menu_{w}x{h}.png")
        ctx.close()
    print("ok  short screens menu")

    # 5. Canvas CSS size is the exact window size (touch areas line up on browsers without dvh)
    ctx = browser.new_context(viewport={"width": 390, "height": 700}, has_touch=True, is_mobile=True)
    page = ctx.new_page()
    page.goto(url)
    page.wait_for_function("window.__game && window.__ui")
    size = page.evaluate("[getComputedStyle(document.getElementById('game')).height, innerHeight]")
    style = page.evaluate("document.getElementById('game').style.height")
    assert style == f"{size[1]}px", (style, size)
    ctx.close()
    print("ok  canvas size")


def main():
    os.makedirs(SHOTS, exist_ok=True)
    server = serve()
    url = f"http://127.0.0.1:{server.server_address[1]}/index.html"
    with sync_playwright() as p:
        chrome = "/usr/bin/google-chrome"
        browser = p.chromium.launch(executable_path=chrome) if os.path.exists(chrome) else p.chromium.launch()
        for vp in VIEWPORTS:
            check(browser, url, *vp)
        review_checks(browser, url)
        browser.close()
    server.shutdown()
    print("all browser checks passed")


if __name__ == "__main__":
    main()
