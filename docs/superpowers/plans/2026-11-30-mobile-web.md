# 모바일 웹 버전 Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** 휴대폰·PC 브라우저에서 바로 플레이되는 웹판을 만들고 README에 바로 플레이 링크를 넣는다.
**Architecture:** 규칙은 `web/game.js`(game.py와 같은 규칙, 화면 없음), 화면 배치·스와이프 판정은 `web/layout.js`, 그리기·입력·소리는 `web/main.js`. 루트 `index.html`이 GitHub Pages 첫 화면.
**Tech Stack:** 순수 HTML/JS(ES 모듈, 빌드 없음), Canvas 2D, Web Audio, `node --test`, Playwright(헤드리스 크롬).
**Spec:** `docs/superpowers/specs/2026-11-30-mobile-web-design.md`

## Global Constraints
- 판 600×400 논리 크기, 20px 칸(30×20). 규칙·수치는 `game.py`와 같다(레벨 표, 초 단위 타이머, MAX_DT 0.25).
- 외부 라이브러리·CDN 없음. 파일은 Pages에서 그대로 서빙.
- 터치 버튼 최소 44px. 확대·스크롤·당겨서 새로고침 막기.
- 주소 `https://fullcharge13.github.io/Snake-Game-Elite/`.
- 파이썬판 동작 변경 없음(`python -m pytest` 계속 통과).

## Review Focus
1. 짧은 탭이 방향 전환으로 오인됨 → `swipeDirection` 임계값 미만은 null (Task 2 `tap is not a swipe`).
2. 개인정보 보호 모드 등 저장소 오류 → 게임 계속 (Task 1 `storage that throws does not crash`).
3. 작은 폰(320×568)·가로(568×320)에서 판이 넘치거나 버튼이 작음 → `computeLayout` (Task 2 `small phone fits`, `landscape touch`).
4. 탭을 벗어났다 돌아오면 뱀이 순간이동/죽음 → 숨김 시 일시정지 (Task 3 브라우저 확인 `hidden pauses`).
5. 방향 버튼 연타 → 역주행 즉사 없음 (Task 1 `two quick turns do not reverse`).

---

### Task 1: 규칙 모듈 `web/game.js`
**Files:** Create `web/game.js`, `web/tests/game.test.mjs`, `package.json`(`"type":"module"`, `"test":"node --test web/tests"`)
**Interfaces — Produces:**
- `export const WIDTH=600, HEIGHT=400, GRID=20, COLS=30, ROWS=20`
- `export const DIRS = {UP:[0,-20], DOWN:[0,20], LEFT:[-20,0], RIGHT:[20,0]}` — 셀·방향은 `[x,y]` 배열, 비교는 `export function sameCell(a,b)`; `queueDirection`은 방향 이름 문자열을 받는다
- `export function mulberry32(seed) -> () => number`
- `export function memoryScores() -> {load():Array, save(list):void}`
- `export class Game { constructor({scores, rng}); state; difficulty; score; levelStartScore; snake; food; obstacles; powerup; ghosts; timers; comboMult; finalClear; highScores; start(d); nextLevel(); endRun(); onQuit(); queueDirection(dir); step(): Event[]; update(dt): Event[]; options(): string[]; choose(label); get levelScore; get target; get speed; get shieldActive; get ghostInterval; get obstacleInterval }`
- `export function pickButton(rects, selected, pos, enter, clicked) -> number|null` (rect `{x,y,w,h}`)
- Event: `"EAT"|"GHOST_EAT"|"POWER"|"DAMAGE"|"CRASH"|"VICTORY"|{type:"GHOST",pos}`
- [ ] 테스트: `tests/test_game.py`의 28개 중 화면 무관 27개(스모크 제외)를 같은 이름·같은 값으로 옮김 + `storage that throws does not crash`(save가 throw → endRun 후 highScores[0].score === 50)
- [ ] 실행 → 모듈 없음으로 실패 확인
- [ ] `game.js` 구현 (game.py 1:1 대응)
- [ ] `npm test` 통과

### Task 2: 화면 배치·스와이프 `web/layout.js`
**Files:** Create `web/layout.js`, `web/tests/layout.test.mjs`
**Interfaces — Produces:**
- `export function swipeDirection(dx, dy, minDist=24) -> "UP"|"DOWN"|"LEFT"|"RIGHT"|null`
- `export function computeLayout(viewW, viewH, isTouch) -> {scale, board:{x,y,w,h}, pad:null|{mode:"below"|"sides", buttons:{UP,DOWN,LEFT,RIGHT:{x,y,w,h}}}}`
- [ ] 테스트: `tap is not a swipe`(10,5 → null), `swipe right/up`(60,10→RIGHT, 5,-80→UP), `desktop has no pad`(1280×800,false → pad null, board.w===board.h*1.5), `portrait phone pad below`(390×844 → mode below, 버튼 ≥44, board 아래), `small phone fits`(320×568 → 판+버튼이 화면 안, 버튼 ≥44), `landscape touch`(568×320,true → mode sides, 버튼이 판과 겹치지 않거나 판 양옆, 모두 화면 안)
- [ ] 실패 확인 → 구현 → 통과

### Task 3: 화면·입력·소리 `index.html` + `web/main.js`
**Files:** Create `index.html`, `web/main.js`, `web/tests/browser_check.py`
**Interfaces — Consumes:** Task 1·2 전부.
- [ ] `browser_check.py`(Playwright): 정적 서버로 루트 서빙 → 390×844 터치, 844×390 터치, 1280×800 PC 각각에서: 메뉴 탭 → 플레이 → 방향 버튼·스와이프·키보드 → 게임오버까지, `pageerror`/console error 0, `hidden pauses`(visibilitychange 후 state 유지·뱀 위치 고정), 스크린샷 저장. `window.__game`으로 상태 읽기.
- [ ] 실행 → 페이지 없음으로 실패 확인
- [ ] 구현: 60fps `requestAnimationFrame` + `game.update(dt)`, 메뉴 버튼은 캔버스에 그리고 `pickButton`, 방향 버튼은 캔버스 위 그리기(터치 시작 즉시 반응), 스와이프는 판 위, Ⅱ·🔈 버튼, `localStorage` 점수(try/catch), Web Audio 사각파(첫 입력 후), 화면 흔들림·파티클(초 단위), 하트 도형.
- [ ] `browser_check.py` 통과, 스크린샷 눈으로 확인

### Task 4: README·문서
**Files:** Modify `README.md`, `GEMINI.md`
- [ ] README 맨 위: `## ▶ [바로 플레이 (휴대폰·PC)](https://fullcharge13.github.io/Snake-Game-Elite/)`, 모바일 조작법, 웹판 테스트 실행법, Pages 켜는 법 한 줄
- [ ] GEMINI.md: 웹판 파일 구조, "규칙 변경 시 game.py와 web/game.js 둘 다 + 양쪽 테스트"
- [ ] 전체 확인: `python -m pytest`, `npm test`, `python web/tests/browser_check.py`
