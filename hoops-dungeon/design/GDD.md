# GDD — BASQUETITO
Version: 1 · Date: 2026-12-04 · Status: draft (as-built)
Reader profile: professional — written for the people who work on this repo, so
the game's own identifiers are the vocabulary. Every number below is the value
of a named constant or the body of a named function in
`hoops-dungeon/index.html`; grep the name to audit the claim.

**What this document is.** BASQUETITO already exists and is playable. This is
therefore an AS-BUILT GDD: it was reverse-engineered from the code at commit
`fc05ddd` plus the uncommitted digit-lettering change sitting in the working
tree, not written ahead of either. Unmarked statements are facts about the
build. `` marks a field the template requires that the code cannot
answer (audience, playtime, scope guards) and that nobody has confirmed yet;
`` marks one where a default was chosen to fill the field. Both are
listed in the Assumptions log, and only those lines are opinions.



---

## G-1 Identity

- **One-sentence pitch:** Play 2-on-2 arcade basketball as the coconuts of
  BATIDÃO against three teams pulled from the studio's other games, on courts
  filmed on real ground that pans with the ball.
- **Player fantasy:** You are a coconut with a jump shot — a hand-drawn thug out
  of the studio's beat 'em up who can turbo the length of a dirt court, hang on
  the rim, and catch fire. 
- **Aesthetic targets:** Challenge (the four-match run is beatable but loses you
  the run on a single defeat) and Fellowship (two people on one keyboard, either
  as opponents or as the same team). 
- **Genre:** arcade sports (basketball) / none.
- **5 keywords:** basquete, 2-on-2, hand-drawn, arcade, filmed-backdrop.
- **Reference games:**
  - *NBA Jam* (1993) — stated by the user as the model: 2-on-2, no fouls, dunks
    beyond human physics, and a per-player ON FIRE state after three straight
    makes. All four are built (`scoreBasket`, `dunk`, `DIFF`).
  - *batidão de côco* — this studio's own beat 'em up, and the strongest
    reference of the three: BASQUETITO reuses its 1280x720 itch shell, its
    video-plate backdrop technique, its sprite atlases FRAME FOR FRAME for two
    of the four teams, and its music-compression pipeline. Not a proposal, a
    dependency (see G-5, "Shared assets").
  - *NBA Street Vol. 2* (2003) — turbo as a spendable resource rather than a
    movement mode, and a court that reads as a place rather than an arena.
    

## G-2 Platform and audience

- **Platform:** web desktop. The stage is a fixed 1280x720 box centred and
  letterboxed by `fit()`, matched to batidão de côco so both projects take the
  same itch.io embed settings. Touch controls exist (`#touch`, enabled by
  `matchMedia('(pointer:coarse)')`) but mobile is not a target and the layout is
  untuned.
- **Target engine:** none — hand-written HTML5 Canvas 2D plus Web Audio, no
  dependencies, no framework, no build step, one file (`index.html`, 610 KB).
  The only tooling is Python 3 asset scripts run by hand (`tools/build-hoops-*.py`).
  Browser baseline: Chromium 2020+ / Firefox 2020+ . The one non-negotiable
  requirement is seekable video: see G-4, "Backdrop".
- **Verify command:** `./package.sh` — it assembles `dist/` and
  `basquetito-itch.zip`, and it lands exactly the check this project needed: the
  copy list is DERIVED by evaluating three declarations out of `index.html`
  itself (`SRC`, `PLATE_SRC`, `MUSIC_DIR`/`MUSIC`), and the script REFUSES TO
  BUILD if it finds an `'../assets` literal anywhere else in the file. That is a
  guard against a specific shipped bug: the flying dungeon's hand-written copy
  lines meant a folder was added, the copy line was not, dev kept working because
  it read the repo, and every packaged build shipped without its sprites. It
  needs `node` (to evaluate the manifest) but the game does not. Beyond
  packaging, verification is manual play plus `HOLD C` (G-4, "Debug").
  (Landed 2026-12-04, with the asset paths refactored into `SRC`, while this
  document was being written.)
- **Run command:** `python3 -m http.server 8080` from `/home/cmoryah/proj/saborosa`
  (the PARENT of this folder — every asset path is `../assets-v2/...`), then open
  `http://localhost:8080/hoops-dungeon/`. Double-clicking `index.html` also
  works: music is loaded through `<audio>` elements rather than
  `fetch` + `decodeAudioData` precisely so `file://` plays, and the plate's blob
  fetch falls back to a direct `src`, which seeks fine locally.
- **Input devices:** keyboard (two players on one board), touch (untuned). No
  gamepad support — unlike batidão de côco, nothing here reads the Gamepad API.
- **Performance tier:** web, with this project's own budget replacing the rows
  that do not apply to a 2D canvas game (see G-8, "Performance budget").
- **Audience:** 8+ · casual · no prior basketball-game familiarity assumed; the
  rules screen teaches the whole game in 11 lines. 
- **Session length target:** one exhibition match 4:30–5:30 (4:00 of game clock
  plus ~0.9 s of dead ball per basket, two 1.4 s tip-offs and a 2.6 s break); one
  story run of 4 matches 20–24 minutes. [PROPOSED — derived from `QLEN`,
  `QUARTERS`, `pendingInb`, `startT` and `breakT`, not measured in play]
- **Total playtime target:** 1–3 hours — 4 arenas x 4 teams x 3 modes, with no
  unlocks or saves to extend it. 

## G-3 Core loop and controls

- **Core loop:** one possession = 4–24 s, hard-capped by the 24 s shot clock.
  1. Take possession (tip-off, inbound, steal, interception or rebound).
  2. Carry it at your rim; the camera follows, the filmed backdrop pans.
  3. Shoot, dunk, or pass — and time the release.
  4. Turn around: mark, steal, shove, block, rebound.
  5. Repeat for 2:00; two quarters decide the match.
- **Camera:** 2D side-on, no projection matrix. Depth is a fake perspective:
  `sc(z)` scales a sprite from 0.56 at the back of the court to 0.84 at the
  front (`PERSP_MID` 0.7, `PERSP_SPAN` 0.28), and 500 world units of depth
  compress into 114 screen px (`FAR` 94 to `NEAR` 208). FOV: not applicable.
  Visible width is therefore depth-dependent: 400 logical px covers 714 world
  units at the back of the court and 476 at the front, against a 940-unit court,
  so the far hoop is always off-screen. No user control: `camera()` follows the
  ball carrier through a 70-unit deadzone (`CAM_DEAD`), clamps its own speed to
  300 u/s (`CAM_MAXSPD`, just above TURBO so ordinary following is exactly 1:1),
  and is clamped to `cam.x` 222–718 — a 496-unit sweep.
  **Do not ease this camera.** Camera position is what scrubs the video plate; a
  critically damped spring was tried on 2026-12-04 and reverted the same day
  because it made the footage gag and judder. Attack a cross-court slam through
  the TARGET or the TRIGGER, never the easing.
- **Player-controlled entities:** 1 of the 2 players on your team, fixed for the
  match — there is no switching. The other is driven by `ai()` and takes orders:
  your shoot and pass buttons, pressed while your teammate holds the ball, make
  THEM shoot or pass (`human()`). That is the whole of team control.
- **Movement:** `RUN` 170 u/s, `TURBO` 255 u/s (1.5x), reached through an
  exponential approach with an 83 ms time constant (`dt*12`). The depth axis is
  multiplied by `MOVE_Z` 1.85 in world units, which is 60% of the horizontal
  rate AS SEEN — derived from the projection (0.228 px per depth unit against
  ~0.70 per width unit), not picked. Jump: `vy` 310 u/s under `G` 900 u/s²,
  53 units high (1.07 coconut heights), 0.69 s in the air. The gait is driven by
  DISTANCE, not by a clock — `GAIT_PX` 24 world px per animation unit — which is
  what stops feet skating when a player speeds up.
- **Control map, in match:**

  | Input (P1 / P2) | Action |
  |---|---|
  | `WASD` / `Arrows` | Move (8-way, depth at 60% of the horizontal rate) |
  | `J`, `Space` / `,`, `Numpad1` | Shoot (hold to aim, release to fire); jump if you have no ball; order your teammate to shoot if they hold it |
  | `K` / `.`, `Numpad2` | Pass; steal if you have no ball; order your teammate to pass |
  | `L`, `LShift` / `/`, `Numpad3`, `RShift` | Turbo (hold) |
  | `L`+`J` near the rim | DUNK — within 125 units with turbo, or within 45 units unconditionally |
  | `L`+`K` | SHOVE — body-check within 40 units, 15 turbo |
  | `P` or `Esc` | Pause |
  | `O` | Court markings on/off (works while paused) |
  | `C` (hold) | Debug overlay |
  | `1`–`4` | Swap player 1's team, including mid-match |
  | `5`–`8` | Swap arena, including mid-match |

  In `1P VS COM` only (`mode<2`), player 2's keys are folded into player 1, so
  either half of the keyboard drives the game. Note the numpad clash in
  Appendix B.1: P2's own `Numpad1`–`3` also fire the team-swap hotkeys.
- **Control map, front end:** `W`/`S`/`Up`/`Down` move the cursor,
  `Enter`/`Space`/`J` confirm, `Esc`/`K` go back, any key leaves the vermin
  splash. A pointer tap does the same through `menuTap()`.

## G-4 Systems

- **World generation:** authored, and there is exactly one court. Nothing is
  procedural except the crowd texture that the current build never draws
  (`crowd`, seeded `rng(11)`, reachable only by setting `STAGE_VIDEO=false` and
  `STAGE_WHITE=false`). Court: 940 x 500 world units, players clamped to
  x 12–928 and z 8–492 (`clampP`), hoops at x 52 and x 888 both at z 250
  (`HOOPS`), rim 100 units up (`RIM_Y`), three-point arc at radius 237 from the
  rim (`THREE`). There are no out-of-bounds lines and no fouls: a loose ball
  bounces off invisible walls at x 5–935 and z 5–495.

- **Backdrop (the system most of this file's risk lives in):** the court stands
  on FOOTAGE, not a painting. One of four `.mp4` clips is drawn stationary
  filling the frame on its own canvas at the clip's native 848x478, and the
  CAMERA scrubs it: carrying the ball right winds the shot forward, carrying it
  back winds it back, a held ball freezes it on one frame.
  - The sync is a measured CURVE, not a rate. `PLATE_LUT` holds, per clip, the
    time at which the shot has panned each 1/128th of its travel, because the
    pan inside a clip runs 3–6 source px per frame and a court 496 camera-px
    wide sweeps back and forth, so the error never washes out: one end of the
    court would read slow and the other fast. A LUT is PER CLIP and is not
    transferable between clips.
  - `PLATE_PARALLAX` 0.55 x the 496-unit sweep is 272.8 logical px of demand,
    against `PLATE_PAN` of 271.7 / 230.2 / 196.2 / 261.8 — so `plateUse` clamps
    to 1.0 on all four, and one full camera sweep consumes 100% of every clip.
  - Clips are fetched into a Blob, not pointed at, because a seek needs a
    seekable resource: a host that does not answer Range requests leaves
    `video.seekable` empty and then every seek silently lands at 0. Blobs are
    cached and never revoked — four stages held at once is ~22 MB, which is what
    makes a stage swap a pointer assignment instead of a re-fetch.
  - `#plateC` is NEVER cleared, which is the whole never-blank mechanism: a
    `drawImage` from a video with no frame ready is a silent no-op, so "nothing
    new to draw" and "keep the last frame" are the same code path and a blank
    backdrop cannot be constructed.
  - The driver (`drivePlate`) has four branches on `demand = camera rate + drift
    x PLATE_GAIN(4)`: resync by seek beyond 0.4 s of error; land-and-freeze when
    the camera stops (it seeks rather than merely pausing, because the forward
    path rate-plays and settles up to a frame short, which made the backdrop
    depend on which direction the ball arrived from); seek backwards past one
    video frame of hysteresis (`PLATE_BACKDEAD` 0.034), which is the COMMON path
    here because the court reverses on every change of possession; or rate-play
    forwards at up to 8x. These numbers were swept against 30 s of real play —
    a short measurement picks the wrong pair.

- **Combat (contesting the ball):** there is no HP and no damage anywhere in this
  game. All five contests are probabilistic, resolved on one frame, and gated on
  a radius in the ground plane (`dist2` = `hypot(dx, dz)`, height ignored) plus,
  where height matters, a separate test against `p.h`.

  | Contest | Gate | Odds | Cost / outcome |
  |---|---|---|---|
  | STEAL (`steal`) | carrier within 38 units, not inbounding, NOT AIRBORNE, no cooldown | 24% | 0.45 s cooldown on a valid attempt, 0.16 s (`WHIFF_CD`) on a whiff; success hands possession straight to the thief |
  | SHOVE (`shove`) | target within 40 units, grounded, not inbounding; 15 turbo | 25% | 0.8 s cooldown; victim is knocked `down` for 1.1 s and drops the ball; the CARRIER wins the tie against a nearer non-carrier |
  | BLOCK a jump shot (`release`) | defender airborne (`y>15`), within 38 + 10% of their own height, reaching above the shooter (`o.y + o.h*1.25 > p.y + p.h`) | 55%, 75% on fire, x difficulty `block` | ball pops loose at 150–260 u/s away from the shooter; `REJECTED!` |
  | BLOCK a dunk (`updPlayer`) | 55% through the dunk arc, defender above `y>25` and within 34 units | 35% x difficulty `block` | dunker drops to a plain jump, ball loose |
  | INTERCEPT a pass (`updBall`) | within 10 + 10% of their height of the ball, below 1.2 x their height | 45%, each opponent tried at most once per pass | possession; `PICKED OFF!` |

  Shooting is the sixth and least symmetric one — `chance(p, d, q)`:
  base 0.72 inside 85 units, falling 0.60 to 0.40 out to the arc, then 0.40 to
  0.10 at 250 units beyond it; release timing `(q - 0.55) * 0.35`; -0.22 with a
  defender inside 30 units, -0.10 inside 60; +0.30 on fire; plus the AI's
  difficulty offset; clamped to 0.03–0.97. Timing `q` is
  `1 - |t - apex| / 0.22`, so the window is ±220 ms around the apex and is
  announced as `PERFECT` above 0.85 or `EARLY`/`LATE` below 0.30. Shots inside
  85 units skip timing entirely (`q` = 0.9) and auto-release at 80% of the apex.
  A dunk is 93% (100% on fire) and cannot be timed at all.
  Flight time is `0.65 + d/800` seconds and the ball is steered to the rim: a
  made or missed shot is decided BEFORE it leaves the hand, which is why no code
  anywhere asks how wide the rim is.

- **AI (`ai`) — one FSM for the whole cast, dispatched on who has the ball.**
  Marking is fixed for the match (`P[0]`–`P[2]`, `P[1]`–`P[3]`) and never
  switches. Steering is a unit vector to a target, dead inside 6 units, tapered
  inside 25.

  | State | Entered when | Target | Transitions (all numeric) |
  |---|---|---|---|
  | CARRY | `ball.owner === p` | 50 units short of the rim, at a lane re-rolled to ±130 every 1.0–2.5 s | dunk if inside 120 with turbo>20 and nearest opponent >20 (p = 3·dt); shoot if inside 50, or shot clock <2.5 inside 520, or inside 277 with nearest opponent >55 after 0.7 s of holding (p = 0.9–1.3·dt, doubled on fire); pass if a mate is up and (opponent inside 26 at 1.2·dt, or held 4.5 s, or the mate is human and held 1.6 s) |
  | SUPPORT | a teammate carries | 170 or 210 units out, at the depth the carrier is not at (z 120 or 380) | 35% of rolls become a CUT to 60 units out, turbo above 40 |
  | MARK | an opponent carries | between your man and his rim, gap 22 if he is the carrier else 40 | steal at 0.9·dt x `steal` and shove at 0.18·dt x `shove` (turbo>40) once inside 36; turbo to close a gap over 60 |
  | CONTEST | your man starts a jump shot inside 45, or a dunk inside 70 | — | jump at 60% x `cover`, then 1 s cooldown |
  | REBOUND | ball in flight (`shot`) | 30–50 units out from the target rim, ±45 in depth by player index | returns to LOOSE when the shot resolves |
  | LOOSE | ball loose | the nearer teammate chases the ball; the other retreats to mid-court | jump for it within 30 units while the ball falls through 65–170 (0.8 s cooldown) |
  | READ PASS | ball in flight to a player | receiver holds; a defender within 70 breaks to the ball | — |
  | DEAD | after a basket | back toward your own half (60 units behind centre) | the inbound fires 0.9 s after the score |

  **Difficulty is a dial on existing behaviour, never a new one** — the computer
  is made slower to reach and less accurate, not dumber, and every site checks
  `p.ctrl < 0` first so a human player is never quietly nerfed with it:

  | `DIFF` | `shot` (offset to shot chance) | `steal` | `shove` | `block` | `cover` |
  |---|---:|---:|---:|---:|---:|
  | easy | -0.20 | 0.40 | 0.30 | 0.40 | 0.45 |
  | medium | -0.09 | 0.72 | 0.65 | 0.72 | 0.75 |
  | hard | 0 | 1.00 | 1.00 | 1.00 | 1.00 |

  `hard` is 1.0 across the board because it IS the game as it played before
  difficulty existed — renamed, not retuned. It was built because the first
  stage was unbeatable.

- **Puzzles:** none.

- **Other systems:**
  - **TURBO** — 0–100 per player, spent at 40/s while sprinting, recovered at
    10/s moving or 18/s standing, -15 for a shove, -15 for a dunk begun beyond
    45 units. Below 15 you cannot shove; at 0 you cannot sprint. Free while on
    fire.
  - **ON FIRE** — 3 consecutive made baskets by the SAME player sets `fire = 4`:
    +0.30 shot chance, every dunk made, 75% blocks instead of 55%, turbo free and
    unlimited, flame particles on the body and a trail on the ball.
  - **CLOCKS** — `QUARTERS` 2 x `QLEN` 120 s, `OTLEN` 60 s, shot clock 24 s. The
    game clock stops only for the 0.9 s dead ball after a basket and during the
    2.6 s quarter break; the shot clock also stops while a shot is in the air.
  - **POSSESSION** — awarded, never contested: the tip-off hands the ball to a
    named player (`tipoff`), and the opening possession alternates by quarter
    parity. An inbound plants one player on the baseline (x 14 or 926) frozen
    and steal-immune for 0.6 s (`inb`).
  - **SEPARATION** — players do not block each other, but they are pushed apart
    each tick (`separate`) when closer than 20% of each body's height, with
    downed and dunking bodies exempt. (The debug overlay's own text claims there
    is no player-player interaction at all; see Appendix B.2.)

- **Feedback loops:**
  - FIRE: positive — three makes buy +0.30 shot chance, free turbo and automatic
    dunks. Three brakes: it expires after 4 further made baskets, it is wiped the
    instant the OPPOSING team scores, and a teammate's basket resets your streak
    to 0, so only one player on a side can be building one.
  - TURBO: negative — spending it at 40/s against a 10/s refill means a chase is
    self-limiting; brake: 0 turbo forbids sprinting and 15 forbids shoving.
  - SCORE: negative — scoring surrenders possession (`pendingInb` goes to the
    other team), so the lead does not compound. There is no catch-up
    rubber-banding: `DIFF` is fixed for the match, so a blown-out match stays
    blown out. Flagged in Appendix C as a design decision nobody has made
    explicitly.
  - SHOT CLOCK: negative — 24 s, reset by a change of possession or a rim, and
    it drives the AI into a shot below 2.5 s from up to 520 units out.

- **Debug (`HOLD C`):** the overlay draws what actually exists, which is the
  point of it: a magenta sprite rect (art, and nothing in the game reads it), a
  cyan BAR for `p.h` (a height with no width beside it), a yellow circle at
  r=38 for the steal, orange at r=40 for the shove, green at `12 + h*0.08` for a
  loose-ball pickup — and over each head, the FIRST gate of `steal()` that says
  no, in that function's own order. Geometry is the small half of a contest; the
  label is the answer. `spriteBox` is shared with the renderer so the box cannot
  drift from the picture.

## G-5 Content inventory

- **Levels/zones:** 1 court x 4 arenas (one filmed plate each) x 4:00 of game
  clock. Clips: 4.35 s / 5.37 s / 5.83 s / 5.27 s, 848x478, 21.8 MB total.
- **Biomes/environment sets:** 4, each a real location filmed on the ground it
  is: `hoops-plate1..4.mp4`. They carry no mechanical difference — same court,
  same hoops, same markings — and differ only in the pan each clip holds
  (`PLATE_PAN`), which is absorbed per clip by its own LUT. Two further backdrop
  modes exist in code and are unreachable in this build: plain white
  (`STAGE_WHITE`) and a fully drawn arena with a procedural crowd, ad boards
  reading BASQUETITO and a floorboard court. Nothing deletes them; `drawCourt`
  returns before reaching them.
- **Characters:** 8 across 4 teams, 2 per team, all playable and all drivable by
  the AI. There is no HP and no damage, so those columns are replaced with the
  numbers that DO decide a contest. Speed is not a per-character stat — every
  character runs at `RUN` 170 / `TURBO` 255; what a character changes is CONTEST
  GEOMETRY (through `h`) and gait.

  | Name | Team | `h` (world units) | Contest reach (`h`x1.25) | Pickup radius (`12+h*0.08`) | Gait (`runRate`) | Sprite source |
  |---|---|---:|---:|---:|---:|---|
  | COCO | BATIDÃO | 50 | 62.5 | 16.0 | 1.3, 6 frames | baked atlas (batidão de côco) |
  | STRONG | BATIDÃO | 50 | 62.5 | 16.0 | 1.3, 6 frames | baked atlas |
  | LARANJA | SABOROSA | 43 | 53.8 | 15.4 | 0.9, 4 frames | `hoops-frutas.png` (main game 9x5 pack) |
  | BERINJELA | SABOROSA | 56 | 70.0 | 16.5 | 0.9, 4 frames | `hoops-frutas.png` |
  | ESPETO | DA RUA DE TRÁS | 50 | 62.5 | 16.0 | 1.3, 6 frames | `espeto-beat-game.png`, in place |
  | CHARUTOBI | DA RUA DE TRÁS | 47 | 58.8 | 15.8 | 1.3, 6 frames | `charutobi-beat-game.png`, in place |
  | BARATA | DONOS DA BOLA | 101 | 126.3 | 20.1 | 0.8, 6 frames | baked atlas |
  | BARATA 2 | DONOS DA BOLA | 101 | 126.3 | 20.1 | 0.8, 6 frames | baked atlas |

  `h` is DERIVED, not chosen: it is the character's drawn height in atlas pixels
  x `SPR_UNIT` 0.48, so "how tall is this character" is answered by the art. One
  scale for every pack is what keeps the cockroaches genuinely twice a coconut.
  The one exception is the hedgehogs, scaled by 0.765 (`SPR_SCALE`) as a PAIR
  because the team read too big — anchored on ESPETO so he lands exactly on a
  coconut and CHARUTOBI stays the 7% shorter he is actually drawn.

- **Teams:** 4. The key in `ROSTERS` IS the name on the scoreboard, because two
  names for one team is how a rename half-lands. All four are words the artist
  drew on `saborosa-basquetito-texto-01`.

  | Team | Who they are | Role |
  |---|---|---|
  | BATIDÃO | the coconuts, from the beat 'em up | the player's side, in every mode but `1P VS 2P` |
  | DA RUA DE TRÁS | ESPETO and CHARUTOBI, the beat 'em up's own enemies | story match 1 |
  | SABOROSA | LARANJA and BERINJELA, out of the main game's 9x5 packs | story match 2, and the standard exhibition opponent |
  | DONOS DA BOLA | the two cockroaches | the BOSS team: story match 4, and the only pair at `h` 101 |

- **Bosses:** 1 — DONOS DA BOLA, and they are a boss by MEASUREMENT rather than
  by a stat block. At `h` 101 their contest reach is 126 units, so once either
  roach is 15 units off the floor it clears the 110-unit shoulder of a coconut
  at the top of its jump shot and the block test passes; their loose-ball pickup
  radius is 20.1 against a coconut's 16.0; and they are met at `hard`, where
  every dial in `DIFF` is 1.0. No phases: the fight is a basketball match.
- **Player progression items:** 0 weapons, 3 abilities, 1 temporary power-up,
  0 passive upgrades, 0 collectibles. Abilities: TURBO (a 0–100 resource, not an
  unlock), DUNK (turbo + shoot inside 125 units), SHOVE (turbo + pass inside 40
  units). Power-up: ON FIRE, earned in play and never bought. Nothing persists
  between matches or sessions — there is no save file of any kind.
- **NPCs:** none. The crowd is a 760x96 canvas generated once from a fixed seed
  and the current build never draws it.
- **Front-end screens:** 10 scenes — `logo` (the crawling vermin with the
  SABOROSA logo), `splash` (BASQUETITO), `title` (INÍCIO / JOGAR / OPÇÕES),
  `modes` (MODO DE JOGO), `rules` (the 11-line how-to-play under the JOGAR
  heading), `arena` (ESCOLHA SUA ARENA), `play`, `break`, `over`, `zeramento`
  (CAMPEÃO). The court keeps playing AI-vs-AI behind all of them, which is what
  makes the arena screen a live preview rather than a list — the plate only
  scrubs when the camera moves, so a frozen court would show a frozen arena.
- **Shared assets (a dependency, not a copy):** DA RUA DE TRÁS point at
  `assets-v2/beatemup-dungeon/*.png` themselves, the vermin splash reads
  `assets-v2/flying-dungeon/*` in place, and the digit art being wired now reads
  `batidao-timeattack-game.png` in place. A second copy would fork cut numbers that were paid for once
  already and let the two games drift; the cost is that moving those files
  breaks BASQUETITO.
- **Art sheets:** 5 masters (`saborosa-basquetito-poster-02`, `texto-01` to
  `texto-04`). Cut so far: poster-02 (the hoop and the four ball squashes) and
  texto-03 (logo, three menu words, cursor, three mode names, two select
  headings, JOGAR DE NOVO?). Not yet cut: texto-01 (team names), texto-02
  (VENCEU, FIM DE JOGO, the `TIME ___ VENCEU` phrase — `TIME` is a separate drawn
  word on purpose), texto-04.

## G-6 Win, lose, progression

- **Victory condition:** `scene = 'over'` with `SC[your team] > SC[other]` at the
  end of the last quarter — reached from `endQuarter` only when
  `quarter >= QUARTERS` AND the scores differ. A tie forces a 60 s overtime, and
  overtimes repeat without limit until one side leads at the buzzer. The card
  reads `FINAL`, the score, and `<TEAM> WIN!`.
  In story mode, `afterMatch` then checks the run BEFORE the win: a win advances
  to the next opponent, and winning all four sets `scene = 'zeramento'` — the
  CAMPEÃO screen, 4/4, JOGAR DE NOVO?. That screen is the game's only ending.
- **Defeat condition:** losing a story match. There is no HP, no timer death and
  nothing to fall off: `SC[0] <= SC[1]` at the final buzzer sets `runMatch = -1`
  and returns to the title. **Penalty: the whole run.** No checkpoint, no
  continue, no retry of the match you lost — which is a 20-minute loss and the
  harshest number in this document (Appendix C).
  An exhibition (`1P VS 2P`) has no defeat state at all beyond the FINAL card.
- **Difficulty curve:** story mode is the curve, and it is a RULE rather than a
  table — first match `easy`, last `hard`, everything between `medium`
  (`storyDiff`), so adding a fifth match needs no second edit.

  | # | Opponent | Arena | `DIFF` | New pattern introduced |
  |---|---|---|---|---|
  | 1 | DA RUA DE TRÁS (`h` 50/47) | 1 | easy (shot -0.20, dials 0.30–0.45) | the whole game: shoot, time the release, steal, rebound, against a defence that reaches at 0.40 |
  | 2 | SABOROSA (`h` 43/56) | 2 | medium (shot -0.09, dials 0.65–0.75) | mismatched bodies — a 56-unit eggplant contests what a 43-unit orange cannot |
  | 3 | BATIDÃO (`h` 50/50) | 3 | medium | the MIRROR: identical kit, identical reach, so only play separates you. The away side borrows `MIRROR_HUD` cyan — the minimum needed to read the score, not a costume |
  | 4 | DONOS DA BOLA (`h` 101) | 4 | hard (all dials 1.0) | nothing new: it COMBINES the height advantage with 1.0 dials, exactly as the last fifth of a run should |

  The numeric scaling across the run is `DIFF`: steal frequency x2.5, shove x3.3,
  block x2.5 and contest-jump x2.2 from match 1 to match 4, plus a +0.20 swing
  in the opponent's shot chance.
- **Replay factor:** score chase and roster chase, not progression. Nothing
  unlocks and nothing saves. What changes on replay is chosen by the player:
  3 modes, 4 teams for player 1 (keys `1`–`4`, live even mid-match, because
  `setLineup` re-skins the four standing player objects rather than replacing
  them), 4 arenas (keys `5`–`8`, a hot swap that costs one frame once the clip is
  cached), and 3 difficulties reachable through story mode's position rule.

## G-7 Scope guards

- **Explicitly OUT of scope** :
  1. Online multiplayer of any kind — two players share one keyboard.
  2. Real basketball rules: fouls, free throws, out-of-bounds, travelling,
     goaltending, shot-clock violations beyond the turnover that already exists.
  3. Save files, profiles, unlocks, stats and season structure. Story mode is a
     variable (`runMatch`), not a save.
  4. Player substitution or switching the controlled player mid-match.
  5. Gamepad support (batidão de côco has it; this does not).
  6. A mobile-first touch layout. The touch buttons exist; tuning them does not.
  7. A fifth team and any character not already drawn for another game in this
     repo.
  8. Localization work: the drawn lettering is Portuguese and the set type is
     English, and that mix ships.
- **Content cut order**  (if the schedule slips, in this order):
  1. Arenas 3 and 4 (G-5: 4 → 2 biomes). Each is ~5.5 MB and carries no
     mechanical difference; the LUT work is already done, so this is the cheapest
     cut and the most reversible.
  2. The `2P VS COM` mode (G-5: 3 modes → 2). It is one `ctrl` assignment in
     `startGame`, so it is also the cheapest to put back.
  3. Story mode's mirror match (G-6: 4 matches → 3), which is the one match with
     no new pattern of its own.
  4. DONOS DA BOLA as a playable pick (G-5: 4 teams → 3 selectable), keeping them
     as the boss only.
  - **Do not cut:** the filmed backdrop, the 2-on-2 shape, ON FIRE, or the
    hand-drawn lettering. Each is load-bearing for the identity in G-1 — and the
    backdrop in particular cannot be replaced by a stitched panorama: that was
    built, tried and rejected on the beat 'em up's street, because flattening the
    shot bakes the grain in and it stops reading as footage.

## G-8 Art and audio direction

- **Visual style:** hand-drawn ink-and-flat-fill characters, photographed
  backdrops, and pixel-font UI, composited at three different resampling
  policies on purpose:
  - The game canvas is 400x225 logical px blown up to 1280x720
    (`VIEW` = 3.2) with `image-rendering: pixelated` — right for sprites.
  - The plate gets its OWN canvas at the clip's native 848x478, blitted 1:1 and
    upscaled once, SMOOTHLY — because nearest-neighbour resampling a photograph
    twice is what made the first version look grainy.
  - Sprites and lettering are drawn with `imageSmoothingEnabled = true`, since
    the art is ink, not pixel art.
  Numeric constraints: baked character atlas 1024x3122; `SPR_UNIT` 0.48 world
  units per atlas px, ONE scale for the whole cast; per-pack draw scale allowed
  only as a declared exception (`SPR_SCALE`); every pack declares which way it is
  drawn (`SPR_FLIP`) rather than assuming; font sizes snapped to a whole device
  pixel (`txt`), because Press Start 2P on an 8px grid at VIEW 3.2 would
  otherwise return stems of different widths.
  **Art as drawn.** Nothing is normalised to even the cast out: a character's
  size, its frame count and its gait are facts about the drawing. A pack with no
  fallen pose is TIPPED OVER at draw time (`SPR_ROLL`) rather than given a new
  frame, because a downed fruit that looks like a standing fruit is a state the
  player cannot see.
- **Palette:** per team, 4 declared colours — jersey, shorts, trim, and a HUD
  colour whose only job is telling the two scores apart. UI set: gold `#ffd23f`
  (scores and callouts), red `#ff5560` (prompts and the shot clock under 5),
  cyan `#7de0ff` (information), orange `#ff7a1a` (fire and dunks), P1 marker
  `#ffe14a`, P2 marker `#4ad8ff`, veil `#080412` at 0.42 / 0.66 / 0.86 as you
  go deeper into the front end, court lines `#efe6f6`.
- **Guidance language:**

  | Signal class | Fixed visual code |
  |---|---|
  | which body is yours | a chevron over the head in the pad's colour (P1 gold, P2 cyan) plus the pad number |
  | who has the ball | the ball drawn at the carrier's hand, bobbing 0–22 units; and the camera follows them, so the backdrop moves only for the side in possession |
  | turbo left | a 40x5 bar per player: green above 30, amber below, solid orange when on fire |
  | on fire | flame particles off the body at 8 Hz, a particle trail off the shot, and a one-off `<NAME> IS ON FIRE!` 500 ms after the third basket |
  | knocked down | the pack's own down frames (or the frame rotated a quarter turn) for 1.1 s, with a blinking marker |
  | shot timing | `PERFECT` green / `EARLY`-`LATE` grey, floating over the shooter and rising 30 units as it fades |
  | contest won | `REJECTED!` red, `STOLEN!` / `PICKED OFF!` cyan, `BOARD!` white over the player who won it |
  | basket | a centred callout drawn from the pool for its kind (dunk / three / two), a cheer, and a 2 px canvas shake |
  | objective | the rim is the only interactable in the game; the near half of the ring is redrawn AFTER the ball so a made shot drops THROUGH it |
  | front end, focus | the selected line at full alpha and the drawn cursor hung off its left edge; unselected lines at 0.55 |
  | any number the player reads | hand-drawn ink, in two families out of batidão's TIME ATTACK pack: card digits assembled glyph by glyph (`num`) for anything that needs padding or has no ceiling — scores, the clock, the shot clock — and whole-number tiles with the pack's own slash (`ratio`) for a count like `3 / 4`. The colon is the dot of the pack's own `VAI!`, cut out and stacked twice, because the pack has no colon and two squares drawn in code would announce themselves next to the ink. Every draw falls back to type if the sheet fails: a sheet that will not load costs the look, never the readout |

  **The ink brings its own colour, and that is a rule.** The digits are yellow
  with a black outline because that is how they were drawn, so `num` ignores a
  colour argument. The one exception is the shot clock, whose colour is a
  gameplay signal rather than decoration: under 5 seconds it is reddened by a
  `multiply` pass that turns the yellow fill red and leaves the black outline
  black, instead of repainting the drawing as a silhouette.
  One clash: `#ff5560` carries both "press a key" and "the shot clock is under
  5 seconds". They never share a screen, so it reads, but it is one code with two
  meanings (Appendix B.6).
- **Audio:**
  - Music: 6 tracks, `<audio>` elements at volume 0.55, looped, one per role —
    `game-basquete` on the front end, `game-1..4` one per arena, `game-menu` on
    the zeramento. The FILE is named after the song and the table names the JOB,
    so today's running order is never baked into an asset. Masters delivered
    2026-12-04 as 260 kbps AAC; what ships is 128 kbps MP3 at -16 LUFS through
    `tools/compress-beat-soundtrack.py`, 19.3 MB on disk. The first track is
    asked for before any gesture has been made, so `mus.want` remembers what
    SHOULD be playing and `initAudio` retries it on every key and tap — and the
    vermin screen WAITS for a press for exactly this reason, so that the gesture
    always happens once before any music is requested.
  - SFX: 11 one-shots, all SYNTHESIZED in code from Web Audio oscillators and
    filtered noise (`bounce`, `swish`, `rim`, `dunk`, `buzzer`, `steal`, `pass`,
    `shove`, `jump`, `cheer`, `fire`). No sample files exist; source: generated.
- **Impact feedback:** `shake` translates the game canvas by up to 2 px and the
  plate by 0.5% for 0.15 s (shove, block), 0.2 s (dunk block) or 0.35 s (a made
  dunk). See Appendix C.3 — screen shake was refused on feel in the sibling
  games, and nobody has confirmed it for this one.
- **Performance budget** (this project's own, replacing the rows of the web tier
  that describe a 3D renderer):

  | Metric | Budget | Where it stands |
  |---|---|---|
  | Frame rate, sustained | 60 FPS at 1280x720 on a 2020 integrated GPU | one 848x478 video blit plus ~200 canvas ops per frame; the loop clamps `dt` to 33 ms |
  | Triangles / draw calls / lights | not applicable — 2D canvas, no GPU scene | — |
  | Texture max dimension | 2048 px | largest sheet is 1024x3122 tall; width is within budget |
  | Initial download, to first screen | <= 2.5 MB | ~2.1 MB (610 KB document + 1.5 MB vermin plates) |
  | Download to first tip-off | <= 12 MB | ~10.5 MB (+ 2.6 MB of sheets, 4.4 MB plate 1, 3.5 MB front music) |
  | Each further arena | <= 6.5 MB, fetched on demand and cached for the session | 4.4 / 5.6 / 6.3 / 5.6 MB |
  | Total content | ~47 MB, none of it required up front | 21.8 MB video + 19.3 MB music + 4.0 MB art + 1.5 MB splash + 0.6 MB document |
  | Memory growth over 10 min | flat after warm-up, except the deliberate ~22 MB of cached plate blobs (never revoked, so a swap stays free) | as stated |

## Assumptions log

- G-1 player fantasy → written from the roster and the feature set → 2026-12-04 .
- G-1 aesthetic targets → Challenge + Fellowship, inferred from the run's single-defeat rule and the three two-player modes → 2026-12-04 .
- G-1 reference games → *NBA Jam* is the user's own stated model; *NBA Street Vol. 2* is inferred from turbo-as-resource → 2026-12-04 .
- G-2 browser baseline → Chromium/Firefox 2020+, chosen as the oldest engines with the Blob-seek and `<audio>` behaviour the plate and the music rely on → 2026-12-04 .
- G-2 performance tier → the web column, with the 3D rows replaced by this project's own budget as §4 of `engine-guidelines.md` permits → 2026-12-04 .
- G-2 audience → 8+, casual, no genre familiarity; nothing in the repo states an audience → 2026-12-04 .
- G-2 session length → derived arithmetically from `QUARTERS`, `QLEN`, `pendingInb`, `startT` and `breakT`; NOT measured in play → 2026-12-04 .
- G-2 total playtime → 1–3 h, from the content count against no unlocks or saves → 2026-12-04 .
- G-7 out-of-scope list → assembled from what the code deliberately does not do and from the artist's stated rules; nobody has signed it off as a scope guard → 2026-12-04 .
- G-7 cut order → ordered by cost-to-restore against mechanical loss → 2026-12-04 .

---

## Appendix A — Constant index

Every number this document leans on, with the name to grep. All lengths are
world units unless stated; the court is 940 x 500.

| Constant | Value | Governs |
|---|---:|---|
| `W`, `H` | 400, 225 | logical canvas; `VIEW` 3.2 scales it to 1280x720 |
| `CL`, `CD` | 940, 500 | court length and depth |
| `FAR`, `NEAR` | 94, 208 | the 114 screen px that 500 units of depth compress into |
| `PERSP_MID`, `PERSP_SPAN` | 0.7, 0.28 | sprite scale 0.56 (back) to 0.84 (front) |
| `HOOPS` | x 52 / 888, z 250 | both rims, at mid-depth |
| `RIM_Y` | 100 | rim height; the hoop art is scaled to put the drawn rim here |
| `THREE` | 237 | three-point radius from the rim |
| `G` | 900 | gravity, players and ball |
| `RUN`, `TURBO` | 170, 255 | ground speed; `MOVE_Z` 1.85 on the depth axis |
| `MOVE_Z` | 1.85 | depth multiplier = 60% of horizontal AS SEEN |
| `GAIT_PX` | 24 | world px travelled per animation unit |
| `QUARTERS`, `QLEN`, `OTLEN` | 2, 120, 60 | match structure, in seconds |
| `SPR_UNIT` | 0.48 | world units per atlas pixel, for the whole cast |
| `SPR_SCALE` | 0.765 (hedgehogs) | the ONE declared exception to art-as-drawn |
| `CAM_DEAD`, `CAM_MAXSPD` | 70, 300 | camera deadzone and speed ceiling |
| `cam.x` clamp | 222–718 | one 496-unit sweep |
| `PLATE_PARALLAX` | 0.55 | camera sweep to clip pan; clamps to 1.0 on all four clips |
| `PLATE_GAIN` | 4 | the gain with which play rate closes drift (measured against 1.2) |
| `PLATE_DEAD`, `PLATE_BACKDEAD` | 0.034 | one video frame; the hold-vs-seek hysteresis |
| `PLATE_RESYNC`, `PLATE_MAXRATE` | 0.4, 8 | seek threshold, play-rate ceiling |
| `WHIFF_CD` | 0.16 | what a swipe at nothing costs |
| steal / shove reach | 38 / 40 | `steal()`, `shove()` |
| steal / shove / dunk-block odds | 0.24 / 0.25 / 0.35 | per valid attempt |
| block odds | 0.55, 0.75 on fire | `release()` |
| pass intercept | 0.45 | per opponent, once each |
| dunk make | 0.93, 1.0 on fire | `finishDunk` |
| fire threshold / duration | 3 makes / 4 makes | `scoreBasket` |
| turbo drain / refill | 40 / 10–18 per second | `updPlayer` |
| `MENU_CAP`, `FRONT_UNIT` | 20 px | the lettering pack's scale, fixed by a MENU LINE — not by the logo and not by the widest frame |
| `DIG_REF`, `TILE_REF` | height of a `0` | one target height per number slot; every other glyph keeps the size it was drawn at, so `1` stays narrower than `5` |
| `DIG_TRACK`, `DIG_SPACE`, `COLON_GAP` | 0.14, 0.55, 0.55 | number tracking, the width of a space and the air between the colon's two dots, all as fractions of the slot height |
| `SPLASH.holdMs` / `armMs` | 3000 / 250 | the vermin screen's timings (`holdMs` is now only the arming delay) |

## Appendix B — Contradictions and clashes found while reading the code

Reported, not fixed: another agent owns the file. Ordered by what a player would
notice first.

1. **P2's numpad keys fire the team-swap hotkeys.** `onKey` tests `TEAM_KEYS`
   and `STAGE_KEYS` OUTSIDE the scene chain, unconditionally, and `TEAM_KEYS`
   contains `Numpad1`–`Numpad4` — which are also P2's shoot, pass and turbo. In
   any two-player match on the numpad, shooting re-skins player 1's team
   mid-play. The `Digit1`–`4` overlap is deliberate and documented; the numpad
   overlap looks accidental.
2. **The rules screen is one match structure out of date.** `RULES` tells the
   player "4 quarters of 2:00" where `QUARTERS` is 2 — the constant was
   introduced on 2026-12-04 precisely because the number was hardcoded in five
   places, and this string is a sixth that was missed. It is the only place the
   game states its own length to the player.
3. **The debug overlay's own caption overstates its claim.** It says "players do
   not collide with each other at all", but `separate()` runs every tick and
   pushes any two bodies apart to 20% of each height. The claim is true of
   blocking collision and false of contact.
4. **`startGame` can be reached with `mode` 0.** `toTitle` sets `mode = 0` and
   `readCtrl` folds P2's keys into P1 whenever `mode < 2`, which is correct for
   the title's attract mode, but means mode 0 and mode 1 are indistinguishable at
   the input layer. Harmless today; it will stop being harmless if a fourth mode
   is numbered from 0.
5. **`HOOP_UNIT`, `RIM_R` and the net all derive from `GEAR_DROP`,** which is
   pasted build output. A re-cut of `hoops-gear.png` that is not pasted back
   leaves the rim art, the ball-through-rim split and the net silently
   disagreeing with `RIM_Y` — and nothing checks it at runtime.
6. **`#ff5560` means two things** (prompt / shot clock under 5). They never
   co-occur, so it reads, but it breaks the one-code-one-meaning rule in G-8.

## Appendix C — Open threads for the user and the artist

1. **The digits are in; the WORDS around them are the remaining gap.** `num`
   and `ratio` now draw the HUD score, the quarter number, the game clock, the
   shot clock, the break card's scores, the FINAL score, the arena count and the
   zeramento's `4 / 4`. What is still Press Start 2P is every LETTER beside
   them — `Q`, `OT`, `HALFTIME`, `END OF REGULATION`, `FINAL`, `CAMPEÃO`, the
   team names, the eight player names and the whole rules screen — and most of
   those words are drawn on `texto-02`, which is uncut (C.6). Two consequences
   worth keeping: the mixed lines are now MEASURED and laid out as one block
   (`txtW` + `numW`) rather than each piece centred, because the clock loses a
   digit at 0:59 and would otherwise shuffle the label under it; and the FINAL
   card has lost its dash, since the pack has no dash and nothing to borrow one
   from, so the two scores are spaced instead.
2. **Losing match 4 costs the whole 20-minute run.** There is no continue and no
   match retry, and `afterMatch` returns to the title. Decide deliberately
   whether that is the intent; a single `startMatch(runMatch)` is the retry.
3. **This game shakes the screen** (`shake`, on shove, block and dunk) even
   though the effect was refused on feel in the sibling games. It has never been
   confirmed for BASQUETITO. One line to remove, one line to keep.
4. **No catch-up mechanic exists.** `DIFF` is fixed for the match, so a lead
   compounds until the only brake is the possession the scorer gives up. Worth a
   decision rather than a discovery.
5. **Team names are settled and drawn; player names are not.** The eight
   characters are named only in set type (`ROSTERS`), and the debug overlay is
   the only place a name is sized against the art.
6. **`texto-01`, `texto-02` and `texto-04` are not cut yet.** `texto-02` in
   particular carries VENCEU, FIM DE JOGO and the `TIME ___ VENCEU` phrase, which
   is what the FINAL and zeramento cards are currently spelling in set type.
7. **`ESCOLHA SEU TIME` is a drawn heading with no screen behind it.** The rule it
   would serve already exists and is enforced in `startGame`: you pick a side in
   `1P VS 2P` and nowhere else.
8. **`package.sh` now exists** (landed 2026-12-04 22:54, uncommitted) and the
   cross-project paths in G-5 are the reason it derives its copy list from
   `index.html` instead of listing files: a list written by hand in this folder
   would ship a game missing two of its four teams, its numbers and its splash.
   What is still unproven is the OUTPUT — nobody has unzipped `dist/` and played
   it from a `file://` page or an itch embed yet, which is the only test that
   catches a rewritten base path.
