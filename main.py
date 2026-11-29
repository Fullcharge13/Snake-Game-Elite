"""Snake Game: Elite Edition — window, input, drawing and sound.

All game rules live in game.py.
"""
import random
import sys

import numpy as np
import pygame

from game import (
    DOWN, GRID_SIZE, HEIGHT, LEFT, RIGHT, STATE_GAME_OVER, STATE_MENU, STATE_PLAYING,
    STATE_VICTORY, UP, WIDTH, Game, pick_button,
)

# Colors
COLOR_BG = (15, 15, 20)
COLOR_GRID = (25, 25, 30)
COLOR_SNAKE = (0, 255, 100)
COLOR_SNAKE_BORDER = (0, 200, 80)
COLOR_FOOD = (255, 50, 50)
COLOR_FOOD_BORDER = (200, 40, 40)
COLOR_OBSTACLE = (120, 120, 140)
COLOR_OBSTACLE_BORDER = (80, 80, 90)
COLOR_TEXT = (240, 240, 250)
COLOR_BUTTON = (50, 50, 65)
COLOR_BUTTON_SELECT = (100, 100, 140)
COLOR_GHOST = (150, 150, 255)
COLOR_GHOST_BORDER = (100, 100, 200)
POWERUP_COLORS = {"SHIELD": (100, 100, 255), "MULTI": (255, 215, 0), "SHRINK": (200, 100, 255), "HEART": (255, 100, 200)}

KEY_DIRECTIONS = {pygame.K_UP: UP, pygame.K_DOWN: DOWN, pygame.K_LEFT: LEFT, pygame.K_RIGHT: RIGHT}

SURFACE_CACHE = {}
RENDER_FPS = 60


def generate_sound(frequency=440, duration=0.1, volume=0.5):
    sample_rate = 44100
    n_samples = int(sample_rate * duration)
    max_sample = 2 ** (16 - 1) - 1
    samples = np.sign(np.sin(2 * np.pi * np.arange(n_samples) * frequency / sample_rate)).astype(np.float32)
    samples = (samples * volume * max_sample).astype(np.int16)
    buffer = np.column_stack((samples, samples))
    return pygame.sndarray.make_sound(buffer)


class Particle:
    def __init__(self, pos, color, velocity):
        self.pos = list(pos)
        self.color = color
        self.velocity = velocity
        self.life = 1.0
        key = f"part_{color}"
        if key not in SURFACE_CACHE:
            s = pygame.Surface((4, 4))
            s.fill(color)
            SURFACE_CACHE[key] = s

    def update(self, dt):
        # velocity is in pixels per 1/30 s; life lasts 2/3 s
        self.pos[0] += self.velocity[0] * dt * 30
        self.pos[1] += self.velocity[1] * dt * 30
        self.life -= 1.5 * dt

    def draw(self, surface):
        if self.life > 0:
            s = SURFACE_CACHE[f"part_{self.color}"].copy()
            s.set_alpha(int(self.life * 255))
            surface.blit(s, self.pos)


def burst(particles, pos, color, count, spread):
    for _ in range(count):
        particles.append(Particle(pos, color, [random.uniform(-spread, spread), random.uniform(-spread, spread)]))


class ScreenShake:
    def __init__(self):
        self.intensity, self.duration = 0, 0.0

    def start(self, intensity, seconds):
        self.intensity, self.duration = intensity, seconds

    def get_offset(self, dt):
        if self.duration > 0:
            self.duration -= dt
            return (random.randint(-self.intensity, self.intensity), random.randint(-self.intensity, self.intensity))
        return (0, 0)


def ghost_surfaces():
    if "ghost_head" not in SURFACE_CACHE:
        for name, alpha in (("ghost_head", 180), ("ghost_body", 120)):
            s = pygame.Surface((GRID_SIZE, GRID_SIZE), pygame.SRCALPHA)
            pygame.draw.rect(s, (*COLOR_GHOST_BORDER, alpha), (0, 0, GRID_SIZE, GRID_SIZE), border_radius=4)
            pygame.draw.rect(s, (*COLOR_GHOST, alpha), (2, 2, GRID_SIZE - 4, GRID_SIZE - 4), border_radius=3)
            SURFACE_CACHE[name] = s
    return SURFACE_CACHE["ghost_head"], SURFACE_CACHE["ghost_body"]


def draw_snake(surface, snake, shield_active):
    if snake.invincible_timer > 0 and int(snake.invincible_timer * 10) % 2 == 0:
        return
    color = (100, 150, 255) if shield_active else COLOR_SNAKE
    border = (80, 120, 200) if shield_active else COLOR_SNAKE_BORDER
    for i, seg in enumerate(snake.body):
        pygame.draw.rect(surface, border, (seg[0], seg[1], GRID_SIZE, GRID_SIZE))
        pygame.draw.rect(surface, color, (seg[0] + 2, seg[1] + 2, GRID_SIZE - 4, GRID_SIZE - 4))
    head = snake.body[0]
    offsets = {RIGHT: [(14, 5), (14, 15)], LEFT: [(6, 5), (6, 15)], DOWN: [(5, 14), (15, 14)], UP: [(5, 6), (15, 6)]}.get(
        snake.direction, [(5, 5), (15, 5)])
    for off in offsets:
        pygame.draw.circle(surface, (0, 0, 0), (head[0] + off[0], head[1] + off[1]), 2)


def draw_ghost(surface, ghost):
    if not ghost.active:
        return
    head_s, body_s = ghost_surfaces()
    for i, seg in enumerate(ghost.body):
        surface.blit(head_s if i == 0 else body_s, seg)


def draw_cell(surface, pos, border, fill, radius):
    pygame.draw.rect(surface, border, (pos[0], pos[1], GRID_SIZE, GRID_SIZE), border_radius=radius + 1)
    pygame.draw.rect(surface, fill, (pos[0] + 2, pos[1] + 2, GRID_SIZE - 4, GRID_SIZE - 4), border_radius=radius)


def draw_powerup(surface, pu):
    if pu.active:
        center = (pu.position[0] + GRID_SIZE // 2, pu.position[1] + GRID_SIZE // 2)
        pygame.draw.circle(surface, POWERUP_COLORS[pu.type], center, GRID_SIZE // 2 - 2)
        pygame.draw.circle(surface, (255, 255, 255), center, GRID_SIZE // 2 - 4, 1)


def draw_grid(surface):
    for x in range(0, WIDTH, GRID_SIZE):
        pygame.draw.line(surface, COLOR_GRID, (x, 0), (x, HEIGHT))
    for y in range(0, HEIGHT, GRID_SIZE):
        pygame.draw.line(surface, COLOR_GRID, (0, y), (WIDTH, y))


def draw_button(screen, text, rect, font, is_selected=False):
    pygame.draw.rect(screen, COLOR_BUTTON_SELECT if is_selected else COLOR_BUTTON, rect, border_radius=8)
    pygame.draw.rect(screen, (180, 180, 180), rect, 2, border_radius=8)
    txt = font.render(text, True, COLOR_TEXT)
    screen.blit(txt, txt.get_rect(center=rect.center))


def button_rects(state, count):
    top = 140 if state == STATE_MENU else 240
    return [pygame.Rect(WIDTH // 2 - 100, top + i * 60, 200, 45) for i in range(count)]


def draw_board(surf, game, fonts):
    draw_snake(surf, game.snake, game.shield_active)
    for g in game.ghosts:
        draw_ghost(surf, g)
    draw_cell(surf, game.food.position, COLOR_FOOD_BORDER, COLOR_FOOD, 4)
    draw_powerup(surf, game.powerup)
    for o in game.obstacles:
        draw_cell(surf, o.position, COLOR_OBSTACLE_BORDER, COLOR_OBSTACLE, 3)
    surf.blit(fonts["s"].render(f"SCORE: {game.score}   LEVEL: {game.level_score} / {game.target}", True, COLOR_TEXT), (10, 10))
    for i in range(game.snake.hp):
        surf.blit(fonts["m"].render("❤️", True, (255, 50, 50)), (10 + i * 25, 30))
    if game.combo_mult > 1:
        surf.blit(fonts["s"].render(f"COMBO X{game.combo_mult}!", True, (255, 100, 100)), (10, 60))


def draw_screen_text(surf, game, fonts):
    if game.state == STATE_MENU:
        surf.blit(fonts["l"].render("SNAKE GAME", True, COLOR_SNAKE), (WIDTH // 2 - 140, 40))
        best = game.high_scores[0]["score"] if game.high_scores else 0
        surf.blit(fonts["s"].render(f"BEST SCORE: {best}", True, (200, 200, 200)), (WIDTH // 2 - 60, 100))
        return
    overlay = pygame.Surface((WIDTH, HEIGHT))
    overlay.set_alpha(180)
    surf.blit(overlay, (0, 0))
    if game.state == STATE_GAME_OVER:
        surf.blit(fonts["l"].render("GAME OVER", True, COLOR_FOOD), (WIDTH // 2 - 130, 60))
        surf.blit(fonts["m"].render(f"FINAL SCORE: {game.score}", True, COLOR_TEXT), (WIDTH // 2 - 100, 140))
    elif game.state == STATE_VICTORY:
        title = "ALL CLEAR!" if game.final_clear else "VICTORY!"
        line = f"FINAL SCORE: {game.score}" if game.final_clear else f"LEVEL {game.difficulty} CLEARED!"
        t = fonts["l"].render(title, True, (255, 215, 0))
        surf.blit(t, t.get_rect(center=(WIDTH // 2, 85)))
        t = fonts["m"].render(line, True, COLOR_TEXT)
        surf.blit(t, t.get_rect(center=(WIDTH // 2, 155)))


def main():
    pygame.init()
    screen = pygame.display.set_mode((WIDTH, HEIGHT))
    pygame.display.set_caption("Snake Game - Optimized Elite")
    clock = pygame.time.Clock()
    fonts = {
        "l": pygame.font.SysFont("Verdana", 42, bold=True),
        "m": pygame.font.SysFont("Verdana", 24),
        "s": pygame.font.SysFont("Verdana", 14),
    }
    sounds = {
        "EAT": generate_sound(600), "POWER": generate_sound(900), "CRASH": generate_sound(150, 0.3),
        "DAMAGE": generate_sound(100, 0.2), "VICTORY": generate_sound(800, 0.4), "CLICK": generate_sound(800, 0.02),
    }

    game = Game()
    shake, particles = ScreenShake(), []
    selected_idx = 0

    while True:
        dt = clock.tick(RENDER_FPS) / 1000.0
        m_pos = pygame.mouse.get_pos()
        enter = clicked = False
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                game.on_quit()
                pygame.quit()
                sys.exit()
            if event.type == pygame.KEYDOWN:
                if game.state == STATE_PLAYING:
                    if event.key in KEY_DIRECTIONS:
                        game.queue_direction(KEY_DIRECTIONS[event.key])
                else:
                    count = len(game.options())
                    if event.key == pygame.K_UP:
                        selected_idx = (selected_idx - 1) % count
                    elif event.key == pygame.K_DOWN:
                        selected_idx = (selected_idx + 1) % count
                    elif event.key in (pygame.K_RETURN, pygame.K_SPACE):
                        enter = True
                    elif event.key == pygame.K_r and game.state == STATE_GAME_OVER:
                        game.choose("PLAY AGAIN")
                        selected_idx = 0
            if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                clicked = True

        surf = pygame.Surface((WIDTH, HEIGHT))
        surf.fill(COLOR_BG)
        draw_grid(surf)

        if game.state == STATE_PLAYING:
            for ev in game.update(dt):
                name = ev[0] if isinstance(ev, tuple) else ev
                if name == "GHOST":
                    sounds["POWER"].play()
                    burst(particles, ev[1], COLOR_GHOST, 20, 3)
                elif name == "GHOST_EAT":
                    sounds["EAT"].play()
                elif name == "POWER":
                    sounds["POWER"].play()
                    burst(particles, game.snake.body[0], (255, 255, 255), 15, 2)
                elif name == "CRASH":
                    sounds["CRASH"].play()
                    shake.start(8, 1.0)
                elif name == "DAMAGE":
                    sounds["DAMAGE"].play()
                    shake.start(10, 0.67)
                elif name == "EAT":
                    sounds["EAT"].play()
                    shake.start(3, 0.33)
                elif name == "VICTORY":
                    sounds["VICTORY"].play()
            if game.state != STATE_PLAYING:
                selected_idx = 0
            draw_board(surf, game, fonts)
        else:
            draw_screen_text(surf, game, fonts)
            options = game.options()
            rects = button_rects(game.state, len(options))
            for i, rect in enumerate(rects):
                if rect.collidepoint(m_pos):
                    selected_idx = i
            picked = pick_button(rects, selected_idx, m_pos, enter, clicked)
            for i, (label, rect) in enumerate(zip(options, rects)):
                draw_button(surf, label, rect, fonts["m"], selected_idx == i)
            if picked is not None:
                sounds["CLICK"].play()
                label = options[picked]
                if label == "QUIT":
                    pygame.quit()
                    sys.exit()
                game.choose(label)
                selected_idx = 0

        for p in particles[:]:
            p.update(dt)
            p.draw(surf)
            if p.life <= 0:
                particles.remove(p)
        screen.blit(surf, shake.get_offset(dt))
        pygame.display.flip()


if __name__ == "__main__":
    main()
