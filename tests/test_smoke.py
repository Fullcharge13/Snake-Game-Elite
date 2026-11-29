"""Runs the real main loop with a dummy display and scripted input."""
import os
import random

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

import pygame
import pytest

import game as game_module
import main


class FastClock:
    def tick(self, *args):
        return 16


def scripted_events(frames, seed=1):
    rng = random.Random(seed)
    keys = [pygame.K_UP, pygame.K_DOWN, pygame.K_LEFT, pygame.K_RIGHT, pygame.K_RETURN, pygame.K_r, pygame.K_p]
    for i in range(frames):
        if i % 7 == 0:
            yield [pygame.event.Event(pygame.KEYDOWN, key=rng.choice(keys))]
        else:
            yield []
    yield [pygame.event.Event(pygame.QUIT)]


def test_main_loop_runs_menus_and_play_without_errors(monkeypatch, tmp_path):
    monkeypatch.setattr(game_module, "DEFAULT_SCORE_FILE", str(tmp_path / "scores.json"))
    monkeypatch.setattr(main, "Game", lambda: game_module.Game(str(tmp_path / "scores.json")))
    monkeypatch.setattr(pygame.time, "Clock", FastClock)
    events = scripted_events(3000)
    monkeypatch.setattr(pygame.event, "get", lambda: next(events))
    with pytest.raises(SystemExit):
        main.main()
    # at least one run was played to the end and its score saved
    assert game_module.load_high_scores(str(tmp_path / "scores.json"))
