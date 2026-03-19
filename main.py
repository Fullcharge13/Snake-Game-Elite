import pygame
import random
import sys
import numpy as np
import json
import os

# Constants
WIDTH, HEIGHT = 600, 400
GRID_SIZE = 20
SCORE_FILE = "high_scores.json"

# Difficulty Settings
FPS_EASY, TARGET_EASY = 10, 200
FPS_MEDIUM, TARGET_MEDIUM = 15, 500
FPS_HARD, TARGET_HARD = 25, 1000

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

# States
STATE_MENU, STATE_PLAYING, STATE_GAME_OVER, STATE_VICTORY = "MENU", "PLAYING", "GAME_OVER", "VICTORY"

# Global Cache for performance
SURFACE_CACHE = {}

def load_high_scores():
    if not os.path.exists(SCORE_FILE): return []
    try:
        with open(SCORE_FILE, 'r') as f: return json.load(f)
    except: return []

def save_high_score(score, difficulty):
    scores = load_high_scores()
    scores.append({"score": score, "difficulty": difficulty})
    scores = sorted(scores, key=lambda x: x['score'], reverse=True)[:5]
    with open(SCORE_FILE, 'w') as f: json.dump(scores, f)
    return scores

def generate_sound(frequency=440, duration=0.1, volume=0.5):
    sample_rate = 44100
    n_samples = int(sample_rate * duration)
    max_sample = 2**(16 - 1) - 1
    samples = (np.sign(np.sin(2 * np.pi * np.arange(n_samples) * frequency / sample_rate))).astype(np.float32)
    samples = (samples * volume * max_sample).astype(np.int16)
    buffer = np.column_stack((samples, samples))
    return pygame.sndarray.make_sound(buffer)

class Particle:
    def __init__(self, pos, color, velocity):
        self.pos = list(pos)
        self.color = color
        self.velocity = velocity
        self.life = 1.0
        # Cache particle surface
        cache_key = f"part_{color}"
        if cache_key not in SURFACE_CACHE:
            s = pygame.Surface((4, 4))
            s.fill(color)
            SURFACE_CACHE[cache_key] = s

    def update(self):
        self.pos[0] += self.velocity[0]
        self.pos[1] += self.velocity[1]
        self.life -= 0.05

    def draw(self, surface):
        if self.life > 0:
            s = SURFACE_CACHE[f"part_{self.color}"].copy()
            s.set_alpha(int(self.life * 255))
            surface.blit(s, self.pos)

class ScreenShake:
    def __init__(self): self.intensity, self.duration = 0, 0
    def start(self, intensity, duration): self.intensity, self.duration = intensity, duration
    def get_offset(self):
        if self.duration > 0:
            self.duration -= 1
            return (random.randint(-self.intensity, self.intensity), random.randint(-self.intensity, self.intensity))
        return (0, 0)

class Snake:
    def __init__(self):
        self.body = [(WIDTH // 2, HEIGHT // 2)]
        self.direction = (GRID_SIZE, 0)
        self.growing = False
        self.hp = 5
        self.invincible_timer = 0

    def update(self):
        head = self.body[0]
        new_head = (head[0] + self.direction[0], head[1] + self.direction[1])
        self.body.insert(0, new_head)
        if not self.growing: self.body.pop()
        else: self.growing = False
        if self.invincible_timer > 0: self.invincible_timer -= 1

    def grow(self): self.growing = True

    def check_collision(self, obstacles, shield_active=False):
        head = self.body[0]
        if head[0] < 0 or head[0] >= WIDTH or head[1] < 0 or head[1] >= HEIGHT: return "WALL"
        if head in self.body[1:]: return "SELF"
        if self.invincible_timer <= 0 and not shield_active:
            for obs in obstacles:
                if head == tuple(obs.position): return "OBSTACLE"
        return None

    def draw(self, surface, shield_active=False):
        if self.invincible_timer > 0 and (self.invincible_timer // 2) % 2 == 0: return
        color = (100, 150, 255) if shield_active else COLOR_SNAKE
        border = (80, 120, 200) if shield_active else COLOR_SNAKE_BORDER
        for i, segment in enumerate(self.body):
            pygame.draw.rect(surface, border, (segment[0], segment[1], GRID_SIZE, GRID_SIZE))
            pygame.draw.rect(surface, color, (segment[0] + 2, segment[1] + 2, GRID_SIZE - 4, GRID_SIZE - 4))
            if i == 0: self.draw_eyes(surface, segment)

    def draw_eyes(self, surface, head):
        offsets = {(GRID_SIZE, 0): [(14, 5), (14, 15)], (-GRID_SIZE, 0): [(6, 5), (6, 15)], (0, GRID_SIZE): [(5, 14), (15, 14)], (0, -GRID_SIZE): [(5, 6), (15, 6)]}.get(self.direction, [(5, 5), (15, 5)])
        for off in offsets: pygame.draw.circle(surface, (0, 0, 0), (head[0] + off[0], head[1] + off[1]), 2)

class GhostSnake:
    def __init__(self, id=0):
        self.body, self.direction, self.active, self.speed_counter = [], (GRID_SIZE, 0), False, 0
        self.spawn_timer = 150 + (id * 50)
        # Pre-render ghost surfaces
        if "ghost_head" not in SURFACE_CACHE:
            h = pygame.Surface((GRID_SIZE, GRID_SIZE), pygame.SRCALPHA)
            pygame.draw.rect(h, (*COLOR_GHOST_BORDER, 180), (0, 0, GRID_SIZE, GRID_SIZE), border_radius=4)
            pygame.draw.rect(h, (*COLOR_GHOST, 180), (2, 2, GRID_SIZE-4, GRID_SIZE-4), border_radius=3)
            SURFACE_CACHE["ghost_head"] = h
            b = pygame.Surface((GRID_SIZE, GRID_SIZE), pygame.SRCALPHA)
            pygame.draw.rect(b, (*COLOR_GHOST_BORDER, 120), (0, 0, GRID_SIZE, GRID_SIZE), border_radius=4)
            pygame.draw.rect(b, (*COLOR_GHOST, 120), (2, 2, GRID_SIZE-4, GRID_SIZE-4), border_radius=3)
            SURFACE_CACHE["ghost_body"] = b

    def spawn(self, invalid_positions):
        while True:
            p = (random.randrange(2, (WIDTH // GRID_SIZE)-2) * GRID_SIZE, random.randrange(2, (HEIGHT // GRID_SIZE)-2) * GRID_SIZE)
            if p not in invalid_positions:
                self.body, self.active = [p, (p[0]-GRID_SIZE, p[1]), (p[0]-2*GRID_SIZE, p[1])], True
                break

    def update(self, food_pos, obstacles):
        if not self.active: return
        self.speed_counter += 1
        if self.speed_counter >= 3:
            self.speed_counter = 0
            head = self.body[0]
            dx, dy = food_pos[0] - head[0], food_pos[1] - head[1]
            new_dir = (GRID_SIZE if dx > 0 else -GRID_SIZE, 0) if abs(dx) > abs(dy) else (0, GRID_SIZE if dy > 0 else -GRID_SIZE)
            new_head = ((head[0] + new_dir[0]) % WIDTH, (head[1] + new_dir[1]) % HEIGHT)
            if new_head in [tuple(o.position) for o in obstacles]:
                new_dir = (new_dir[1], new_dir[0])
                new_head = ((head[0] + new_dir[0]) % WIDTH, (head[1] + new_dir[1]) % HEIGHT)
            self.body.insert(0, new_head); self.body.pop()

    def draw(self, surface):
        if not self.active: return
        for i, seg in enumerate(self.body):
            surface.blit(SURFACE_CACHE["ghost_head" if i == 0 else "ghost_body"], seg)

class Food:
    def __init__(self): self.position = (0, 0); self.randomize([])
    def randomize(self, invalid_positions):
        while True:
            pos = (random.randrange(0, WIDTH // GRID_SIZE) * GRID_SIZE, random.randrange(0, HEIGHT // GRID_SIZE) * GRID_SIZE)
            if pos not in invalid_positions: self.position = pos; break
    def draw(self, surface):
        pygame.draw.rect(surface, COLOR_FOOD_BORDER, (self.position[0], self.position[1], GRID_SIZE, GRID_SIZE), border_radius=5)
        pygame.draw.rect(surface, COLOR_FOOD, (self.position[0] + 2, self.position[1] + 2, GRID_SIZE - 4, GRID_SIZE - 4), border_radius=4)

class PowerUp:
    def __init__(self): self.position, self.type, self.active, self.spawn_timer, self.despawn_timer = (0, 0), "SHIELD", False, 0, 0
    def spawn(self, invalid_positions):
        self.type = random.choice(["SHIELD", "MULTI", "SHRINK", "HEART"])
        while True:
            pos = (random.randrange(0, WIDTH // GRID_SIZE) * GRID_SIZE, random.randrange(0, HEIGHT // GRID_SIZE) * GRID_SIZE)
            if pos not in invalid_positions: self.position, self.active, self.despawn_timer = pos, True, 300; break
    def draw(self, surface):
        if self.active:
            color = {"SHIELD": (100, 100, 255), "MULTI": (255, 215, 0), "SHRINK": (200, 100, 255), "HEART": (255, 100, 200)}[self.type]
            center = (self.position[0] + GRID_SIZE // 2, self.position[1] + GRID_SIZE // 2)
            pygame.draw.circle(surface, color, center, GRID_SIZE // 2 - 2)
            pygame.draw.circle(surface, (255, 255, 255), center, GRID_SIZE // 2 - 4, 1)

class Obstacle:
    def __init__(self, pos, velocity=(0, 0)): self.position, self.velocity, self.is_moving, self.move_counter = list(pos), velocity, velocity != (0, 0), 0
    def update(self, speed_factor):
        if not self.is_moving: return
        self.move_counter += 1
        if self.move_counter >= max(1, 5 - speed_factor):
            self.move_counter = 0
            self.position[0] = (self.position[0] + self.velocity[0]) % WIDTH
            self.position[1] = (self.position[1] + self.velocity[1]) % HEIGHT
    def draw(self, surface):
        pos = (int(self.position[0]), int(self.position[1]))
        pygame.draw.rect(surface, COLOR_OBSTACLE_BORDER, (pos[0], pos[1], GRID_SIZE, GRID_SIZE), border_radius=4)
        pygame.draw.rect(surface, COLOR_OBSTACLE, (pos[0] + 2, pos[1] + 2, GRID_SIZE - 4, GRID_SIZE - 4), border_radius=3)

def draw_grid(surface):
    for x in range(0, WIDTH, GRID_SIZE): pygame.draw.line(surface, COLOR_GRID, (x, 0), (x, HEIGHT))
    for y in range(0, HEIGHT, GRID_SIZE): pygame.draw.line(surface, COLOR_GRID, (0, y), (WIDTH, y))

def draw_button(screen, text, rect, font, is_selected=False):
    pygame.draw.rect(screen, COLOR_BUTTON_SELECT if is_selected else COLOR_BUTTON, rect, border_radius=8)
    pygame.draw.rect(screen, (180, 180, 180), rect, 2, border_radius=8)
    txt = font.render(text, True, COLOR_TEXT)
    screen.blit(txt, txt.get_rect(center=rect.center))

def main():
    pygame.init()
    screen = pygame.display.set_mode((WIDTH, HEIGHT))
    pygame.display.set_caption("Snake Game - Optimized Elite")
    clock = pygame.time.Clock()
    
    # Pre-cache fonts
    f_l = pygame.font.SysFont("Verdana", 42, bold=True)
    f_m = pygame.font.SysFont("Verdana", 24)
    f_s = pygame.font.SysFont("Verdana", 14)

    # Pre-cache sounds
    s_eat, s_pwr, s_crash, s_dmg, s_vic, s_clk = generate_sound(600), generate_sound(900), generate_sound(150, 0.3), generate_sound(100, 0.2), generate_sound(800, 0.4), generate_sound(800, 0.02)

    high_scores = load_high_scores()
    shake, particles = ScreenShake(), []
    state, difficulty, selected_idx, current_fps = STATE_MENU, "MEDIUM", 0, FPS_MEDIUM
    timers = {"SHIELD": 0, "MULTI": 0, "COMBO": 0}
    combo_mult = 1

    def reset_game(diff):
        s, obs = Snake(), []
        num_static = 5 if diff == "EASY" else (8 if diff == "MEDIUM" else 12)
        for _ in range(num_static):
            while True:
                p = (random.randrange(0, WIDTH // GRID_SIZE) * GRID_SIZE, random.randrange(0, HEIGHT // GRID_SIZE) * GRID_SIZE)
                if p != (WIDTH // 2, HEIGHT // 2): obs.append(Obstacle(p)); break
        if diff != "EASY":
            v_opt = [GRID_SIZE, -GRID_SIZE]
            for _ in range(2 if diff == "MEDIUM" else 4):
                p = (random.randrange(0, WIDTH // GRID_SIZE) * GRID_SIZE, random.randrange(0, HEIGHT // GRID_SIZE) * GRID_SIZE)
                v = (random.choice(v_opt), 0) if random.random() > 0.5 else (0, random.choice(v_opt))
                obs.append(Obstacle(p, v))
        f = Food(); f.randomize([o.position for o in obs] + s.body)
        p = PowerUp(); p.spawn_timer = random.randint(300, 600)
        return s, f, obs, p, [GhostSnake(i) for i in range(1 if diff == "EASY" else (2 if diff == "MEDIUM" else 3))], 0

    snake, food, obstacles, powerup, ghosts, score = reset_game(difficulty)
    m_btns = [{"text": "EASY", "rect": pygame.Rect(WIDTH//2-100, 140, 200, 45)}, {"text": "MEDIUM", "rect": pygame.Rect(WIDTH//2-100, 200, 200, 45)}, {"text": "HARD", "rect": pygame.Rect(WIDTH//2-100, 260, 200, 45)}, {"text": "QUIT", "rect": pygame.Rect(WIDTH//2-100, 320, 200, 45)}]
    o_btns = [{"text": "PLAY AGAIN", "rect": pygame.Rect(WIDTH//2-100, 240, 200, 45)}, {"text": "MAIN MENU", "rect": pygame.Rect(WIDTH//2-100, 300, 200, 45)}]
    w_btns = [{"text": "NEXT LEVEL", "rect": pygame.Rect(WIDTH//2-100, 240, 200, 45)}, {"text": "MAIN MENU", "rect": pygame.Rect(WIDTH//2-100, 300, 200, 45)}]

    while True:
        m_pos, action = pygame.mouse.get_pos(), False
        for event in pygame.event.get():
            if event.type == pygame.QUIT: pygame.quit(); sys.exit()
            if event.type == pygame.KEYDOWN:
                if state in [STATE_MENU, STATE_GAME_OVER, STATE_VICTORY]:
                    curr_btns = m_btns if state == STATE_MENU else (o_btns if state == STATE_GAME_OVER else w_btns)
                    if event.key == pygame.K_UP: selected_idx = (selected_idx - 1) % len(curr_btns)
                    elif event.key == pygame.K_DOWN: selected_idx = (selected_idx + 1) % len(curr_btns)
                    elif event.key in [pygame.K_RETURN, pygame.K_SPACE]: action = True
                elif state == STATE_PLAYING:
                    if event.key == pygame.K_UP and snake.direction != (0, GRID_SIZE): snake.direction = (0, -GRID_SIZE)
                    elif event.key == pygame.K_DOWN and snake.direction != (0, -GRID_SIZE): snake.direction = (0, GRID_SIZE)
                    elif event.key == pygame.K_LEFT and snake.direction != (GRID_SIZE, 0): snake.direction = (-GRID_SIZE, 0)
                    elif event.key == pygame.K_RIGHT and snake.direction != (-GRID_SIZE, 0): snake.direction = (GRID_SIZE, 0)
            if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1: action = True

        game_surf = pygame.Surface((WIDTH, HEIGHT))
        game_surf.fill(COLOR_BG); draw_grid(game_surf)

        if state == STATE_MENU:
            game_surf.blit(f_l.render("SNAKE GAME", True, COLOR_SNAKE), (WIDTH//2-140, 40))
            best = high_scores[0]['score'] if high_scores else 0
            game_surf.blit(f_s.render(f"BEST SCORE: {best}", True, (200, 200, 200)), (WIDTH//2-60, 100))
            for i, b in enumerate(m_btns):
                hov = b['rect'].collidepoint(m_pos)
                if hov: selected_idx = i
                draw_button(game_surf, b['text'], b['rect'], f_m, selected_idx == i)
                if (hov or selected_idx == i) and action:
                    s_clk.play(); difficulty = b['text']
                    if difficulty == "QUIT": pygame.quit(); sys.exit()
                    snake, food, obstacles, powerup, ghosts, score = reset_game(difficulty); state, action = STATE_PLAYING, False

        elif state == STATE_PLAYING:
            base_fps, target = (FPS_EASY, TARGET_EASY) if difficulty == "EASY" else ((FPS_MEDIUM, TARGET_MEDIUM) if difficulty == "MEDIUM" else (FPS_HARD, TARGET_HARD))
            current_fps = min(35, base_fps + (score // 100))
            for k in ["SHIELD", "MULTI", "COMBO"]: 
                if timers[k] > 0: timers[k] -= 1
            if timers["COMBO"] <= 0: combo_mult = 1
            
            snake.update()
            active_ghosts = 0
            for g in ghosts:
                if not g.active:
                    g.spawn_timer -= 1
                    if g.spawn_timer <= 0: g.spawn([o.position for o in obstacles] + snake.body + [food.position])
                else:
                    active_ghosts += 1; g.update(food.position, obstacles)
                    if g.body[0] == food.position:
                        s_eat.play(); food.randomize([o.position for o in obstacles] + snake.body + [seg for gh in ghosts if gh.active for seg in gh.body])
                        combo_mult, timers["COMBO"] = 1, 0
                    if snake.body[0] == g.body[0]:
                        s_pwr.play(); score += 50; g.active, g.spawn_timer = False, 600
                        for _ in range(20): particles.append(Particle(g.body[0], COLOR_GHOST, [random.uniform(-3, 3), random.uniform(-3, 3)]))
            for o in obstacles: o.update(1 if difficulty == "MEDIUM" else 2)
            
            # Powerups
            if not powerup.active:
                powerup.spawn_timer -= 1
                if powerup.spawn_timer <= 0: powerup.spawn([o.position for o in obstacles] + snake.body + [food.position])
            else:
                powerup.despawn_timer -= 1
                if powerup.despawn_timer <= 0: powerup.active = False
                elif snake.body[0] == powerup.position:
                    s_pwr.play(); powerup.active, powerup.spawn_timer = False, random.randint(600, 1200)
                    if powerup.type == "SHIELD": timers["SHIELD"] = 300
                    elif powerup.type == "MULTI": timers["MULTI"] = 500
                    elif powerup.type == "SHRINK" and len(snake.body) > 4: snake.body = snake.body[:len(snake.body)//2]
                    elif powerup.type == "HEART": snake.hp = min(5, snake.hp + 1)
                    for _ in range(15): particles.append(Particle(snake.body[0], (255, 255, 255), [random.uniform(-2, 2), random.uniform(-2, 2)]))
            
            # Collision
            col = snake.check_collision(obstacles, timers["SHIELD"] > 0)
            if col in ["WALL", "SELF"]:
                s_crash.play(); shake.start(8, 15); high_scores = save_high_score(score, difficulty); state, selected_idx = STATE_GAME_OVER, 0
            elif col == "OBSTACLE":
                s_dmg.play(); shake.start(10, 10); snake.hp -= 1; snake.invincible_timer = 60
                if len(snake.body) > 2: snake.body = snake.body[:-2]
                if snake.hp <= 0: high_scores = save_high_score(score, difficulty); state, selected_idx = STATE_GAME_OVER, 0
            
            if snake.body[0] == food.position:
                s_eat.play(); shake.start(3, 5); snake.grow(); food.randomize([o.position for o in obstacles] + snake.body)
                score += 10 * combo_mult * (2 if timers["MULTI"] > 0 else 1)
                combo_mult, timers["COMBO"] = combo_mult + 1, 60
                if score >= target: s_vic.play(); state, selected_idx = STATE_VICTORY, 0
            
            snake.draw(game_surf, timers["SHIELD"] > 0)
            for g in ghosts: g.draw(game_surf)
            food.draw(game_surf); powerup.draw(game_surf); [o.draw(game_surf) for o in obstacles]
            game_surf.blit(f_s.render(f"SCORE: {score} / {target}", True, COLOR_TEXT), (10, 10))
            for i in range(snake.hp): game_surf.blit(f_m.render("❤️", True, (255, 50, 50)), (10 + i*25, 30))
            if combo_mult > 1: game_surf.blit(f_s.render(f"COMBO X{combo_mult}!", True, (255, 100, 100)), (10, 60))

        elif state == STATE_GAME_OVER:
            overlay = pygame.Surface((WIDTH, HEIGHT)); overlay.set_alpha(180); game_surf.blit(overlay, (0, 0))
            game_surf.blit(f_l.render("GAME OVER", True, COLOR_FOOD), (WIDTH//2-130, 60))
            game_surf.blit(f_m.render(f"FINAL SCORE: {score}", True, COLOR_TEXT), (WIDTH//2-100, 140))
            for i, b in enumerate(o_btns):
                hov = b['rect'].collidepoint(m_pos)
                if hov: selected_idx = i
                draw_button(game_surf, b['text'], b['rect'], f_m, selected_idx == i)
                if (hov or selected_idx == i) and action:
                    s_clk.play()
                    if b['text'] == "PLAY AGAIN": snake, food, obstacles, powerup, ghosts, score = reset_game(difficulty); state = STATE_PLAYING
                    else: state, selected_idx, action = STATE_MENU, 0, False

        elif state == STATE_VICTORY:
            overlay = pygame.Surface((WIDTH, HEIGHT)); overlay.set_alpha(180); game_surf.blit(overlay, (0, 0))
            game_surf.blit(f_l.render("VICTORY!", True, (255, 215, 0)), (WIDTH//2-100, 60))
            game_surf.blit(f_m.render(f"LEVEL {difficulty} CLEARED!", True, COLOR_TEXT), (WIDTH//2-130, 140))
            for i, b in enumerate(w_btns):
                hov = b['rect'].collidepoint(m_pos)
                if hov: selected_idx = i
                draw_button(game_surf, b['text'], b['rect'], f_m, selected_idx == i)
                if (hov or selected_idx == i) and action:
                    s_clk.play()
                    if b['text'] == "NEXT LEVEL":
                        difficulty = "MEDIUM" if difficulty == "EASY" else "HARD"
                        snake, food, obstacles, powerup, ghosts, score = reset_game(difficulty); state = STATE_PLAYING
                    else: state, selected_idx, action = STATE_MENU, 0, False

        for p in particles[:]:
            p.update(); p.draw(game_surf)
            if p.life <= 0: particles.remove(p)
        screen.blit(game_surf, shake.get_offset()); pygame.display.flip(); clock.tick(current_fps if state == STATE_PLAYING else 30)

if __name__ == "__main__": main()
