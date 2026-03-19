import pygame
import random
import sys
import numpy as np
import json
import os

# Constants
WIDTH = 600
HEIGHT = 400
GRID_SIZE = 20
SCORE_FILE = "high_scores.json"

# Difficulty Settings (FPS & Targets)
FPS_EASY, TARGET_EASY = 10, 100
FPS_MEDIUM, TARGET_MEDIUM = 15, 250
FPS_HARD, TARGET_HARD = 25, 500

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
COLOR_BUTTON_HOVER = (80, 80, 100)
COLOR_BUTTON_SELECT = (100, 100, 140)

# States
STATE_MENU = "MENU"
STATE_PLAYING = "PLAYING"
STATE_GAME_OVER = "GAME_OVER"
STATE_VICTORY = "VICTORY"

# Scoring Helper Functions
def load_high_scores():
    if not os.path.exists(SCORE_FILE):
        return []
    try:
        with open(SCORE_FILE, 'r') as f:
            return json.load(f)
    except:
        return []

def save_high_score(score, difficulty):
    scores = load_high_scores()
    scores.append({"score": score, "difficulty": difficulty})
    scores = sorted(scores, key=lambda x: x['score'], reverse=True)[:5]
    with open(SCORE_FILE, 'w') as f:
        json.dump(scores, f)
    return scores

# Sound Generation
def generate_sound(frequency=440, duration=0.1, volume=0.5):
    sample_rate = 44100
    n_samples = int(sample_rate * duration)
    buffer = np.zeros((n_samples, 2), dtype=np.int16)
    max_sample = 2**(16 - 1) - 1
    samples = (np.sign(np.sin(2 * np.pi * np.arange(n_samples) * frequency / sample_rate))).astype(np.float32)
    samples = (samples * volume * max_sample).astype(np.int16)
    buffer[:, 0] = samples
    buffer[:, 1] = samples
    return pygame.sndarray.make_sound(buffer)

class Particle:
    def __init__(self, pos, color, velocity):
        self.pos = list(pos)
        self.color = color
        self.velocity = velocity
        self.life = 1.0

    def update(self):
        self.pos[0] += self.velocity[0]
        self.pos[1] += self.velocity[1]
        self.life -= 0.05

    def draw(self, surface):
        if self.life > 0:
            alpha = int(self.life * 255)
            s = pygame.Surface((4, 4))
            s.set_alpha(alpha)
            s.fill(self.color)
            surface.blit(s, self.pos)

class ScreenShake:
    def __init__(self):
        self.intensity, self.duration = 0, 0

    def start(self, intensity, duration):
        self.intensity, self.duration = intensity, duration

    def get_offset(self):
        if self.duration > 0:
            self.duration -= 1
            return (random.randint(-self.intensity, self.intensity),
                    random.randint(-self.intensity, self.intensity))
        return (0, 0)

class Snake:
    def __init__(self):
        self.body = [(WIDTH // 2, HEIGHT // 2)]
        self.direction = (GRID_SIZE, 0)
        self.growing = False
        self.hp = 5
        self.invincible_timer = 0

    def update(self):
        head_x, head_y = self.body[0]
        dir_x, dir_y = self.direction
        new_head = (head_x + dir_x, head_y + dir_y)
        self.body.insert(0, new_head)
        if not self.growing:
            self.body.pop()
        else:
            self.growing = False
        if self.invincible_timer > 0: self.invincible_timer -= 1

    def grow(self): self.growing = True

    def check_collision(self, obstacles, shield_active=False):
        head = self.body[0]
        if head[0] < 0 or head[0] >= WIDTH or head[1] < 0 or head[1] >= HEIGHT: return "WALL"
        if head in self.body[1:]: return "SELF"
        # DAMAGE: Obstacles
        if self.invincible_timer <= 0 and not shield_active:
            for obs in obstacles:
                if head == tuple(obs.position): return "OBSTACLE"
        return None

    def draw(self, surface, shield_active=False):
        if self.invincible_timer > 0 and (self.invincible_timer // 2) % 2 == 0: return
        for i, segment in enumerate(self.body):
            color = (100, 150, 255) if shield_active else COLOR_SNAKE
            border = (80, 120, 200) if shield_active else COLOR_SNAKE_BORDER
            pygame.draw.rect(surface, border, (segment[0], segment[1], GRID_SIZE, GRID_SIZE))
            pygame.draw.rect(surface, color, (segment[0] + 2, segment[1] + 2, GRID_SIZE - 4, GRID_SIZE - 4))
            if i == 0: self.draw_eyes(surface, segment)

    def draw_eyes(self, surface, head):
        eye_radius = 2
        offsets = {
            (GRID_SIZE, 0): [(14, 5), (14, 15)],
            (-GRID_SIZE, 0): [(6, 5), (6, 15)],
            (0, GRID_SIZE): [(5, 14), (15, 14)],
            (0, -GRID_SIZE): [(5, 6), (15, 6)]
        }.get(self.direction, [(5, 5), (15, 5)])
        for off in offsets:
            pygame.draw.circle(surface, (0, 0, 0), (head[0] + off[0], head[1] + off[1]), eye_radius)

class Food:
    def __init__(self, color=COLOR_FOOD, border=COLOR_FOOD_BORDER):
        self.position = (0, 0)
        self.color, self.border = color, border
        self.randomize([])

    def randomize(self, invalid_positions):
        while True:
            pos = (random.randrange(0, WIDTH // GRID_SIZE) * GRID_SIZE,
                   random.randrange(0, HEIGHT // GRID_SIZE) * GRID_SIZE)
            if pos not in invalid_positions:
                self.position = pos
                break

    def draw(self, surface):
        pygame.draw.rect(surface, self.border, (self.position[0], self.position[1], GRID_SIZE, GRID_SIZE), border_radius=5)
        pygame.draw.rect(surface, self.color, (self.position[0] + 2, self.position[1] + 2, GRID_SIZE - 4, GRID_SIZE - 4), border_radius=4)

class PowerUp:
    def __init__(self):
        self.position = (0, 0)
        self.type = "SHIELD"
        self.active = False
        self.spawn_timer = 0
        self.despawn_timer = 0
        self.colors = {"SHIELD": (100, 100, 255), "MULTI": (255, 215, 0), "SHRINK": (200, 100, 255), "HEART": (255, 100, 200)}

    def spawn(self, invalid_positions):
        self.type = random.choice(["SHIELD", "MULTI", "SHRINK", "HEART"])
        while True:
            pos = (random.randrange(0, WIDTH // GRID_SIZE) * GRID_SIZE,
                   random.randrange(0, HEIGHT // GRID_SIZE) * GRID_SIZE)
            if pos not in invalid_positions:
                self.position = pos
                break
        self.active, self.despawn_timer = True, 300

    def draw(self, surface):
        if self.active:
            color = self.colors[self.type]
            center = (self.position[0] + GRID_SIZE // 2, self.position[1] + GRID_SIZE // 2)
            pygame.draw.circle(surface, color, center, GRID_SIZE // 2 - 2)
            pygame.draw.circle(surface, (255, 255, 255), center, GRID_SIZE // 2 - 4, 1)

class Obstacle:
    def __init__(self, pos, velocity=(0, 0)):
        self.position, self.velocity = list(pos), velocity
        self.is_moving, self.move_counter = velocity != (0, 0), 0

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
    color = COLOR_BUTTON_SELECT if is_selected else COLOR_BUTTON
    pygame.draw.rect(screen, color, rect, border_radius=8)
    pygame.draw.rect(screen, (180, 180, 180), rect, 2, border_radius=8)
    text_surf = font.render(text, True, COLOR_TEXT)
    screen.blit(text_surf, text_surf.get_rect(center=rect.center))

def main():
    pygame.init()
    pygame.mixer.init()
    screen = pygame.display.set_mode((WIDTH, HEIGHT))
    pygame.display.set_caption("Snake Game - Level Edition")
    clock = pygame.time.Clock()
    
    font_large = pygame.font.SysFont("Verdana", 42, bold=True)
    font_med = pygame.font.SysFont("Verdana", 24)
    font_small = pygame.font.SysFont("Verdana", 14)

    sound_eat = generate_sound(600, 0.05, 0.3)
    sound_power = generate_sound(900, 0.1, 0.3)
    sound_crash = generate_sound(150, 0.3, 0.4)
    sound_damage = generate_sound(100, 0.2, 0.4)
    sound_victory = generate_sound(800, 0.4, 0.3)
    sound_click = generate_sound(800, 0.02, 0.1)

    high_scores = load_high_scores()
    shake, particles = ScreenShake(), []
    
    state, difficulty, selected_idx = STATE_MENU, "MEDIUM", 0
    current_fps = FPS_MEDIUM
    effect_timers = {"SHIELD": 0, "MULTI": 0}
    combo_timer, combo_multiplier = 0, 1

    def spawn_particles(pos, color, count=10):
        for _ in range(count):
            particles.append(Particle(pos, color, [random.uniform(-3, 3), random.uniform(-3, 3)]))

    def reset_game(diff):
        s, obs = Snake(), []
        num_static = 5 if diff == "EASY" else (8 if diff == "MEDIUM" else 12)
        for _ in range(num_static):
            while True:
                p = (random.randrange(0, WIDTH // GRID_SIZE) * GRID_SIZE, random.randrange(0, HEIGHT // GRID_SIZE) * GRID_SIZE)
                if p != (WIDTH // 2, HEIGHT // 2): obs.append(Obstacle(p)); break
        if diff != "EASY":
            num_moving, v_opt = (2 if diff == "MEDIUM" else 4), [GRID_SIZE, -GRID_SIZE]
            for _ in range(num_moving):
                p = (random.randrange(0, WIDTH // GRID_SIZE) * GRID_SIZE, random.randrange(0, HEIGHT // GRID_SIZE) * GRID_SIZE)
                v = (random.choice(v_opt), 0) if random.random() > 0.5 else (0, random.choice(v_opt))
                obs.append(Obstacle(p, v))
        f = Food(); f.randomize([o.position for o in obs] + s.body)
        p = PowerUp(); p.spawn_timer = random.randint(300, 600)
        return s, f, obs, p, 0

    snake, food, obstacles, powerup, score = reset_game(difficulty)
    
    menu_btns = [{"text": "EASY", "rect": pygame.Rect(WIDTH//2-100, 140, 200, 45)}, {"text": "MEDIUM", "rect": pygame.Rect(WIDTH//2-100, 200, 200, 45)}, {"text": "HARD", "rect": pygame.Rect(WIDTH//2-100, 260, 200, 45)}, {"text": "QUIT", "rect": pygame.Rect(WIDTH//2-100, 320, 200, 45)}]
    over_btns = [{"text": "PLAY AGAIN", "rect": pygame.Rect(WIDTH//2-100, 240, 200, 45)}, {"text": "MAIN MENU", "rect": pygame.Rect(WIDTH//2-100, 300, 200, 45)}]
    win_btns = [{"text": "NEXT LEVEL", "rect": pygame.Rect(WIDTH//2-100, 240, 200, 45)}, {"text": "MAIN MENU", "rect": pygame.Rect(WIDTH//2-100, 300, 200, 45)}]

    while True:
        m_pos, action = pygame.mouse.get_pos(), False
        for event in pygame.event.get():
            if event.type == pygame.QUIT: pygame.quit(); sys.exit()
            if event.type == pygame.KEYDOWN:
                if state in [STATE_MENU, STATE_GAME_OVER, STATE_VICTORY]:
                    btns = menu_btns if state == STATE_MENU else (over_btns if state == STATE_GAME_OVER else win_btns)
                    if event.key == pygame.K_UP: selected_idx = (selected_idx - 1) % len(btns)
                    elif event.key == pygame.K_DOWN: selected_idx = (selected_idx + 1) % len(btns)
                    elif event.key in [pygame.K_RETURN, pygame.K_SPACE]: action = True
                elif state == STATE_PLAYING:
                    if event.key == pygame.K_UP and snake.direction != (0, GRID_SIZE): snake.direction = (0, -GRID_SIZE)
                    elif event.key == pygame.K_DOWN and snake.direction != (0, -GRID_SIZE): snake.direction = (0, GRID_SIZE)
                    elif event.key == pygame.K_LEFT and snake.direction != (GRID_SIZE, 0): snake.direction = (-GRID_SIZE, 0)
                    elif event.key == pygame.K_RIGHT and snake.direction != (-GRID_SIZE, 0): snake.direction = (GRID_SIZE, 0)
            if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1: action = True

        offset = shake.get_offset()
        game_surf = pygame.Surface((WIDTH, HEIGHT)); game_surf.fill(COLOR_BG); draw_grid(game_surf)

        if state == STATE_MENU:
            game_surf.blit(font_large.render("SNAKE GAME", True, COLOR_SNAKE), (WIDTH//2-140, 40))
            best = high_scores[0]['score'] if high_scores else 0
            game_surf.blit(font_small.render(f"BEST SCORE: {best}", True, (200, 200, 200)), (WIDTH//2-60, 100))
            for i, b in enumerate(menu_btns):
                hover = b['rect'].collidepoint(m_pos)
                if hover: selected_idx = i
                draw_button(game_surf, b['text'], b['rect'], font_med, selected_idx == i)
                if (hover or selected_idx == i) and action:
                    sound_click.play(); difficulty = b['text']
                    if difficulty == "QUIT": pygame.quit(); sys.exit()
                    snake, food, obstacles, powerup, score = reset_game(difficulty); state, action = STATE_PLAYING, False

        elif state == STATE_PLAYING:
            base_fps, target_score = (FPS_EASY, TARGET_EASY) if difficulty == "EASY" else ((FPS_MEDIUM, TARGET_MEDIUM) if difficulty == "MEDIUM" else (FPS_HARD, TARGET_HARD))
            current_fps = min(35, base_fps + (score // 50))
            for k in effect_timers: 
                if effect_timers[k] > 0: effect_timers[k] -= 1
            if combo_timer > 0: combo_timer -= 1
            else: combo_multiplier = 1
            
            snake.update()
            for o in obstacles: o.update(1 if difficulty == "MEDIUM" else 2)
            
            if not powerup.active:
                powerup.spawn_timer -= 1
                if powerup.spawn_timer <= 0: powerup.spawn([o.position for o in obstacles] + snake.body + [food.position])
            else:
                powerup.despawn_timer -= 1
                if powerup.despawn_timer <= 0: powerup.active = False
                if snake.body[0] == powerup.position:
                    sound_power.play(); powerup.active, powerup.spawn_timer = False, random.randint(600, 1200)
                    if powerup.type == "SHIELD": effect_timers["SHIELD"] = 300
                    elif powerup.type == "MULTI": effect_timers["MULTI"] = 500
                    elif powerup.type == "SHRINK" and len(snake.body) > 4: snake.body = snake.body[:len(snake.body)//2]
                    elif powerup.type == "HEART": snake.hp = min(5, snake.hp + 1)
                    spawn_particles(snake.body[0], powerup.colors[powerup.type], 20)
            
            col = snake.check_collision(obstacles, effect_timers["SHIELD"] > 0)
            if col in ["WALL", "SELF"]:
                sound_crash.play(); shake.start(8, 15); spawn_particles(snake.body[0], COLOR_SNAKE, 30); high_scores = save_high_score(score, difficulty); state, selected_idx = STATE_GAME_OVER, 0
            elif col == "OBSTACLE":
                sound_damage.play(); shake.start(10, 10); snake.hp -= 1; snake.invincible_timer = 60
                if len(snake.body) > 2: snake.body = snake.body[:-2]
                if snake.hp <= 0: high_scores = save_high_score(score, difficulty); state, selected_idx = STATE_GAME_OVER, 0
            
            if snake.body[0] == food.position:
                sound_eat.play(); shake.start(3, 5); spawn_particles(food.position, COLOR_FOOD); snake.grow(); food.randomize([o.position for o in obstacles] + snake.body)
                pts = 10 * combo_multiplier * (2 if effect_timers["MULTI"] > 0 else 1)
                score, combo_multiplier, combo_timer = score + pts, combo_multiplier + 1, 60
                if score >= target_score: sound_victory.play(); state, selected_idx = STATE_VICTORY, 0
            
            snake.draw(game_surf, effect_timers["SHIELD"] > 0); food.draw(game_surf); powerup.draw(game_surf); [o.draw(game_surf) for o in obstacles]
            game_surf.blit(font_small.render(f"SCORE: {score} / {target_score}", True, COLOR_TEXT), (10, 10))
            for i in range(snake.hp): game_surf.blit(font_med.render("❤️", True, (255, 50, 50)), (10 + i*25, 30))
            if combo_multiplier > 1: game_surf.blit(font_small.render(f"COMBO X{combo_multiplier}!", True, (255, 100, 100)), (10, 60))

        elif state == STATE_GAME_OVER:
            overlay = pygame.Surface((WIDTH, HEIGHT)); overlay.set_alpha(180); game_surf.blit(overlay, (0, 0))
            game_surf.blit(font_large.render("GAME OVER", True, COLOR_FOOD), (WIDTH//2-130, 60))
            game_surf.blit(font_med.render(f"FINAL SCORE: {score}", True, COLOR_TEXT), (WIDTH//2-100, 140))
            for i, b in enumerate(over_btns):
                hover = b['rect'].collidepoint(m_pos)
                if hover: selected_idx = i
                draw_button(game_surf, b['text'], b['rect'], font_med, selected_idx == i)
                if (hover or selected_idx == i) and action:
                    sound_click.play()
                    if b['text'] == "PLAY AGAIN": snake, food, obstacles, powerup, score = reset_game(difficulty); state = STATE_PLAYING
                    else: state, selected_idx, action = STATE_MENU, 0, False

        elif state == STATE_VICTORY:
            overlay = pygame.Surface((WIDTH, HEIGHT)); overlay.set_alpha(180); game_surf.blit(overlay, (0, 0))
            game_surf.blit(font_large.render("VICTORY!", True, (255, 215, 0)), (WIDTH//2-100, 60))
            game_surf.blit(font_med.render(f"LEVEL {difficulty} CLEARED!", True, COLOR_TEXT), (WIDTH//2-130, 140))
            for i, b in enumerate(win_btns):
                hover = b['rect'].collidepoint(m_pos)
                if hover: selected_idx = i
                draw_button(game_surf, b['text'], b['rect'], font_med, selected_idx == i)
                if (hover or selected_idx == i) and action:
                    sound_click.play()
                    if b['text'] == "NEXT LEVEL":
                        difficulty = "MEDIUM" if difficulty == "EASY" else "HARD"
                        snake, food, obstacles, powerup, score = reset_game(difficulty); state = STATE_PLAYING
                    else: state, selected_idx, action = STATE_MENU, 0, False

        for p in particles[:]:
            p.update(); p.draw(game_surf)
            if p.life <= 0: particles.remove(p)
        screen.blit(game_surf, offset); pygame.display.flip(); clock.tick(current_fps if state == STATE_PLAYING else 30)

if __name__ == "__main__": main()
