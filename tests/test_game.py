import random

import pygame

from game import (
    COLS, GRID_SIZE, LEFT, RIGHT, ROWS, STATE_GAME_OVER, STATE_PLAYING, STATE_VICTORY, UP,
    Food, Game, Obstacle, load_high_scores, pick_button,
)


def make_game(tmp_path, difficulty="EASY", seed=0):
    g = Game(str(tmp_path / "scores.json"), rng=random.Random(seed))
    g.start(difficulty)
    return g


def clear_board(g):
    """Remove everything random so a test controls the board."""
    g.obstacles = []
    g.ghosts = []
    g.powerup.active = False
    g.powerup.spawn_timer = 10 ** 9
    g.food.position = (0, 0)


# ---- Bug 1: spawning on obstacles ---------------------------------------
def test_food_never_spawns_on_obstacle():
    free = (100, 100)
    obstacles = [Obstacle((x * GRID_SIZE, y * GRID_SIZE)) for x in range(COLS) for y in range(ROWS)
                 if (x * GRID_SIZE, y * GRID_SIZE) != free]
    food = Food(random.Random(0))
    food.randomize([o.position for o in obstacles])
    assert food.position == free


def test_moving_obstacle_position_stays_comparable_with_cells():
    o = Obstacle((0, 0), (GRID_SIZE, 0))
    for _ in range(10):
        o.update(0.2, 0.2)
    assert o.position in [(x * GRID_SIZE, 0) for x in range(COLS)]


# ---- Bug 2: two quick turns reverse the snake ---------------------------
def test_two_quick_turns_do_not_reverse(tmp_path):
    g = make_game(tmp_path)
    clear_board(g)
    g.snake.body = [(300, 200), (280, 200), (260, 200)]
    g.snake.direction = RIGHT
    g.queue_direction(UP)
    g.queue_direction(LEFT)
    g.step()
    assert g.state == STATE_PLAYING
    assert g.snake.body[0] == (300, 180)
    g.step()
    assert g.snake.body[0] == (280, 180)


def test_reverse_turn_ignored(tmp_path):
    g = make_game(tmp_path)
    clear_board(g)
    g.snake.body = [(300, 200), (280, 200), (260, 200)]
    g.snake.direction = RIGHT
    g.queue_direction(LEFT)
    g.step()
    assert g.state == STATE_PLAYING
    assert g.snake.body[0] == (320, 200)


# ---- Bug 3: clicking anywhere activates a button -------------------------
RECTS = [pygame.Rect(200, 140 + i * 60, 200, 45) for i in range(4)]


def test_click_outside_buttons_does_nothing():
    assert pick_button(RECTS, 0, (5, 5), enter=False, clicked=True) is None


def test_click_on_button_picks_it():
    assert pick_button(RECTS, 0, (300, 270), enter=False, clicked=True) == 2


def test_enter_picks_selected():
    assert pick_button(RECTS, 3, (5, 5), enter=True, clicked=False) == 3


# ---- Bug 4: timers carry over into a new game ----------------------------
def test_start_resets_timers_and_combo(tmp_path):
    g = make_game(tmp_path)
    g.timers["SHIELD"], g.timers["MULTI"], g.timers["COMBO"] = 100, 100, 100
    g.combo_mult = 4
    g.start("EASY")
    assert g.timers == {"SHIELD": 0, "MULTI": 0, "COMBO": 0}
    assert g.combo_mult == 1


# ---- Bug 5: cleared level score is lost ----------------------------------
def eat_into_victory(g):
    clear_board(g)
    g.snake.body = [(300, 200)]
    g.snake.direction = RIGHT
    g.food.position = (320, 200)
    g.score = g.target - 10
    g.step()


def test_victory_keeps_score_into_next_level(tmp_path):
    g = make_game(tmp_path, "EASY")
    eat_into_victory(g)
    assert g.state == STATE_VICTORY
    cleared = g.score
    g.choose("NEXT LEVEL")
    assert g.difficulty == "MEDIUM"
    assert g.score == cleared


def test_leaving_victory_to_menu_saves_score(tmp_path):
    g = make_game(tmp_path, "EASY")
    eat_into_victory(g)
    g.choose("MAIN MENU")
    assert [s["score"] for s in load_high_scores(str(tmp_path / "scores.json"))] == [200]


def test_end_run_saves_once(tmp_path):
    g = make_game(tmp_path, "EASY")
    g.score = 120
    g.end_run()
    g.end_run()
    assert len(load_high_scores(str(tmp_path / "scores.json"))) == 1


# ---- Bug 6: clearing HARD just replays HARD ------------------------------
def test_hard_clear_is_final(tmp_path):
    g = make_game(tmp_path, "HARD")
    eat_into_victory(g)
    assert g.state == STATE_VICTORY
    assert g.final_clear is True
    assert g.options() == ["MAIN MENU"]
    assert len(load_high_scores(str(tmp_path / "scores.json"))) == 1


# ---- Bug 7: game over overwritten by victory in the same tick ------------
def test_game_over_wins_over_victory_same_tick(tmp_path):
    g = make_game(tmp_path, "EASY")
    clear_board(g)
    g.snake.body = [(300, 200), (280, 200)]
    g.snake.direction = RIGHT
    g.snake.hp = 1
    g.obstacles = [Obstacle((320, 200))]
    g.food.position = (320, 200)
    g.score = g.target - 10
    g.step()
    assert g.state == STATE_GAME_OVER


def test_new_game_opens_on_menu(tmp_path):
    from game import STATE_MENU
    assert Game(str(tmp_path / "scores.json")).state == STATE_MENU


def test_closing_window_on_victory_screen_saves_score(tmp_path):
    g = make_game(tmp_path, "EASY")
    eat_into_victory(g)
    g.on_quit()
    assert [s["score"] for s in load_high_scores(str(tmp_path / "scores.json"))] == [200]


# ---- Fixed tick: game time in seconds, not frames ------------------------
def run_for(g, seconds, dt=0.01):
    events = []
    for _ in range(round(seconds / dt)):
        events += g.update(dt)
    return events


def test_shield_lasts_same_seconds_on_every_difficulty(tmp_path):
    for diff in ("EASY", "MEDIUM", "HARD"):
        g = make_game(tmp_path, diff)
        clear_board(g)
        g.timers["SHIELD"] = 20.0
        run_for(g, 0.5)
        assert g.state == STATE_PLAYING
        assert abs(g.timers["SHIELD"] - 19.5) < 1e-6, diff


def test_update_moves_snake_at_difficulty_speed(tmp_path):
    g = make_game(tmp_path, "EASY")  # 10 cells per second
    clear_board(g)
    run_for(g, 1.0)
    assert g.snake.body[0] == (300 + 10 * GRID_SIZE, 200)


def test_update_caps_steps_after_long_pause(tmp_path):
    g = make_game(tmp_path, "EASY")
    clear_board(g)
    g.update(5.0)  # e.g. the window was dragged
    assert g.state == STATE_PLAYING
    assert g.snake.body[0][0] <= 300 + 3 * GRID_SIZE


def test_combo_expires_after_its_seconds(tmp_path):
    g = make_game(tmp_path, "HARD")
    clear_board(g)
    g.combo_mult, g.timers["COMBO"] = 3, 0.3
    run_for(g, 0.4)
    assert g.combo_mult == 1


# ---- Review follow-ups ---------------------------------------------------
def test_next_level_starts_at_its_own_speed_and_target(tmp_path):
    g = make_game(tmp_path, "EASY")
    eat_into_victory(g)
    g.choose("NEXT LEVEL")
    assert g.speed == 15
    assert g.level_score == 0
    g.score += 300
    assert g.state == STATE_PLAYING  # 300 earned on MEDIUM is not yet 500


def test_closing_window_mid_run_saves_score(tmp_path):
    g = make_game(tmp_path, "EASY")
    g.score = 70
    g.on_quit()
    assert [s["score"] for s in load_high_scores(str(tmp_path / "scores.json"))] == [70]


def test_catching_ghost_can_win_level(tmp_path):
    from game import GhostSnake
    g = make_game(tmp_path, "EASY")
    clear_board(g)
    g.snake.body = [(300, 200)]
    g.snake.direction = RIGHT
    ghost = GhostSnake()
    ghost.body, ghost.active = [(320, 200)], True
    g.ghosts = [ghost]
    g.score = 190
    g.step()
    assert g.state == STATE_VICTORY


def test_expired_powerup_is_replaced_quickly(tmp_path):
    g = make_game(tmp_path, "EASY")
    clear_board(g)
    g.powerup.spawn_timer = 0.0
    g.update(0.01)
    assert g.powerup.active
    g.powerup.despawn_timer = 0.005
    g.update(0.01)
    g.update(0.01)
    assert g.powerup.active


def test_ghosts_and_obstacles_faster_on_hard(tmp_path):
    easy, hard = make_game(tmp_path, "EASY"), make_game(tmp_path, "HARD")
    assert hard.ghost_interval < easy.ghost_interval
    assert abs(hard.ghost_interval - 3 / 25) < 1e-9
    assert abs(hard.obstacle_interval - 3 / 25) < 1e-9


def test_no_obstacle_starts_in_snakes_path():
    for seed in range(200):
        g = Game("/nonexistent/none.json", rng=random.Random(seed))
        g.start("HARD")
        path = [(300 + i * GRID_SIZE, 200) for i in range(4)]
        assert not any(o.position in path for o in g.obstacles), seed


def test_eaten_food_respawns_off_ghosts_and_powerup(tmp_path):
    from game import GhostSnake
    g = make_game(tmp_path, "EASY")
    clear_board(g)
    g.snake.body = [(300, 200)]
    g.snake.direction = RIGHT
    g.food.position = (320, 200)
    free = (0, 0)
    blocked = [(x * GRID_SIZE, y * GRID_SIZE) for x in range(COLS) for y in range(ROWS)
               if (x * GRID_SIZE, y * GRID_SIZE) not in (free, (320, 200))]  # (320, 200) = head after move
    ghost = GhostSnake()
    ghost.body, ghost.active = blocked[:-1], True
    g.ghosts = [ghost]
    g.powerup.active, g.powerup.position = True, blocked[-1]
    g.step()
    assert g.food.position == free


def test_unwritable_score_file_does_not_crash(tmp_path):
    g = Game(str(tmp_path / "missing_dir" / "scores.json"))
    g.start("EASY")
    g.score = 50
    g.end_run()
    assert g.high_scores[0]["score"] == 50
