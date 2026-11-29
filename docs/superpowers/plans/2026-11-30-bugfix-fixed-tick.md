# 버그 수정 · 문서 정리 · 고정 틱 전환 계획

**Goal:** 1순위 버그 7개 수정 → 문서 정리 → 고정 틱 전환.
**Architecture:** 규칙은 `game.py`(화면 없음), 그리기·입력은 `main.py`. 이벤트로 연결.
**Tech Stack:** Python 3.10+, pygame-ce, numpy, pytest.
**Spec:** `docs/superpowers/specs/2026-11-30-bugfix-fixed-tick-design.md`
**Global Constraints:** 격자 20px, 화면 600×400, 기존 난이도별 장애물 수·목표 점수 유지.
**Review Focus:**
1. 위치가 리스트/튜플로 섞여 비교 실패 → `test_food_never_spawns_on_obstacle`
2. 한 틱 안의 방향키 2개 → `test_two_quick_turns_do_not_reverse`
3. 점수 중복 저장 → `test_end_run_saves_once`
4. 게임오버와 승리가 같은 틱 → `test_game_over_wins_over_victory_same_tick`
5. 프레임률에 따라 타이머 시간이 달라짐 → `test_shield_lasts_same_seconds_on_every_difficulty`

## Task 1 — 기존 규칙을 game.py로 옮기기 (동작 변화 없음)
- [ ] `main.py`의 Snake/Food/PowerUp/Obstacle/GhostSnake 로직과 메인 루프 규칙을 `Game.step()`으로 옮긴다
- [ ] 확인: 더미 드라이버로 `main.py` 몇 초 실행, 오류 없음

## Task 2 — 버그 7개 (각각 실패 테스트 → 수정)
- [ ] `test_food_never_spawns_on_obstacle`
- [ ] `test_two_quick_turns_do_not_reverse`, `test_reverse_turn_ignored`
- [ ] `test_click_outside_buttons_does_nothing`, `test_click_on_button_picks_it`, `test_enter_picks_selected`
- [ ] `test_start_resets_timers_and_combo`
- [ ] `test_victory_keeps_score_into_next_level`, `test_end_run_saves_once`
- [ ] `test_hard_clear_is_final`
- [ ] `test_game_over_wins_over_victory_same_tick`
- [ ] 확인: `pytest` 전체 통과

## Task 3 — 문서
- [ ] README: R키 재시작(구현), 쉴드 설명, 목표 점수 200/500/1000, clone 주소, 테스트 실행법
- [ ] GEMINI.md: 구조·상태·파일 설명 갱신

## Task 4 — 고정 틱
- [ ] `test_shield_lasts_same_seconds_on_every_difficulty`
- [ ] `test_update_moves_snake_at_difficulty_speed`
- [ ] `test_update_caps_steps_after_long_pause`
- [ ] 확인: `pytest` 전체 + 더미 드라이버 실행
