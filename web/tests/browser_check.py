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


def main():
    os.makedirs(SHOTS, exist_ok=True)
    server = serve()
    url = f"http://127.0.0.1:{server.server_address[1]}/index.html"
    with sync_playwright() as p:
        chrome = "/usr/bin/google-chrome"
        browser = p.chromium.launch(executable_path=chrome) if os.path.exists(chrome) else p.chromium.launch()
        for vp in VIEWPORTS:
            check(browser, url, *vp)
        browser.close()
    server.shutdown()
    print("all browser checks passed")


if __name__ == "__main__":
    main()
