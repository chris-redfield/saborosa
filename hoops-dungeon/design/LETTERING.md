# LETTERING — what is ink, what is still type

Version: 4 · Date: 2026-12-05 · Status: live checklist

**What this document is.** BASQUETITO is being moved off its pixel font onto the
artist's hand lettering, one string at a time. This is the ledger: every piece of
text the player can see, whether it is drawn yet, and — for the ones that are
not — whether the art already exists or still has to be drawn.

Every claim here is checkable. Grep the key in `index.html`; the packs are
`WORD_META` (texto-02), `DUNK_META` (texto-04), `NAME_META` (texto-01),
`FRONT_META` (texto-03) and `TILE_META` (batidão's number tiles).

**Version 2 — everything that had art is now wired.** There is nothing left in
section 2. What remains in section 3 needs the artist to draw it.

---

## 1. Done — drawn

| what | pack | key |
|---|---|---|
| Logo, INÍCIO, JOGAR, OPÇÕES | FRONT | `logo` `inicio` `jogar` `opcoes` |
| MODO DE JOGO + the three mode names | FRONT | `modoDeJogo` `mode1vcom` `mode1v2p` `mode2vcom` |
| ESCOLHA SEU TIME, ESCOLHA UMA ARENA | FRONT | `escolhaTime` `escolhaArena` |
| JOGAR DE NOVO?, menu cursor | FRONT | `jogarDeNovo` `cursor` |
| All four team names | NAME | `batidao` `saborosa` `daRuaDeTras` `donosDaBola` |
| All eight player names | NAME | `lebron` `ipaneima` `juixy` `erkpa` `jiraia` `narutobi` `duda` `didi` |
| Every digit — score, clock, shot clock, counters | TILE | `t0`..`t100`, `/` |
| P1 / P2 head markers | WORD | `p1` `p2` |
| TEMPO (HUD period label) | WORD | `tempo` |
| CESTA! PONTO! SEXTA! SEXTOU! | WORD | `cesta` `ponto` `sexta` `sextou` |
| Eleven dunk calls | DUNK | `enterrada` … `bora` |
| ARRASÔ! / TÁ COM TUDO!! — caught fire | DUNK | `arraso` `taComTudo` |
| **FINAL** — full-time card | WORD | `final` |
| **`<NAME>` VENCEU** — full-time card | NAME + WORD | `venceu` |
| **VAI!** — tip-off | WORD | `vai` |
| **MEIO TEMPO** — halftime card | WORD | `meioTempo` |
| **PRIMEIRO/SEGUNDO/TERCEIRO/QUARTO QUARTO** — tip-off call, and the halftime card when it is not half time | WORD | `quartoKey()` |
| **FIM DE JOGO** — end of regulation into overtime | WORD | `fimDeJogo` |
| **TOMA!** — a steal | DUNK | `toma` |
| **ARRASÔ!** — a perfectly timed shot release | DUNK | `arraso` |
| **EITCHA!!!** / **EITA** — released too early / too late | DUNK | `eitcha` `eita`* |
| **PERDEU!** — a block | WORD | `perdeu` |
| **TOMA!** — a pass intercepted | DUNK | `toma` |
| **MANDOU MAL!** — a shot rattles out | DUNK | `mandouMal` |
| **PERDEU TEMPO** — shot-clock violation | WORD + WORD | `perdeu` + `tempo` |
| **ENTER** — the prompt, splash and full-time card | DUNK | `enter`* |
| **PARÔ!** — the pause overlay | PAUSE | `paro` (batidão's own sheet) |
| **TEMPO DEMAIS!!** — overtime, at the extra period's tip-off | WORD + DUNK | `tempo` + `demais`* |
| **▲ ▼** — the arena screen's up/down hint | FRONT | `cursor`, turned |

\* `eita` and `enter` are **derived frames** — rectangles over EITA POHA!!! and
ENTERRADA!!!! on the same sheet, adding no pixels. `eita` cuts at the 37px gap
between the two words; `enter` at x=434, where the two Rs of ENTERRADA touch
over just 5px of ink — the narrowest neck in the line; `demais` at the 74px gap
after BRUTAL. Both are declared in
`tools/build-hoops-words.py` under `subs=`, so they are generated, not typed.


⚠️ **`toma` does THREE jobs** (dunk call, steal, intercepted pass) and
`arraso` two (fire streak, perfect release). `perdeu` does two (a block, and
half of PERDEU TEMPO). `toma` is both a dunk call and
the steal call; `arraso` is both a fire-streak word and the perfect-release call.
Assigned by the artist on 2026-12-05. If it ever reads as repetition, the fix is
one name in `DUNK_CLAIMED`.

⚠️ **`DUNK_CLAIMED` replaced "the bag is the pack".** That rule held while every
frame on texto-04 was a way of saying ENTERRADA. `mandouMal` is a MISS word the
artist had kept OFF the sheet until it was given a job, and `eita`/`enter` are
not whole lines at all — dealing any of the three as a dunk call would be
nonsense. They are subtracted by name, so the cutter stays the one place the
words are named. The dunk bag is 11.

---

## 2. Ready to swap — **empty**

Every string with existing art is wired. Still cut and unused, if a use is ever
wanted: `saborosaSports`, `player1`, `player2`, `timeA`, `timeB`, `perdeu` (the
pair to `venceu` — would give a losing side its own card), `inicioDeJogo`, and
the four `*Tempo` frames.

⚠️ `TIME ___ VENCEU` is a phrase with a **hole** and would need the gaps measured
off the master the way batidão's RODADA XX is. `<name> VENCEU` needs none of
that, which is what shipped.

---

## 3. Needs art — nothing the player sees

Everything on screen is the artist's hand now, except by decision:

| typed | where | why |
|---|---|---|
| `ANY KEY` + the rules body | the rules screen | set aside; prose at 5px would not read hand-lettered |
| `BASQUETITO` | courtside ad boards, 8px repeated | it reads as texture, not a word |
| `STAGE n`, `COURT LINES ON/OFF`, the C overlay | dev keys | never player-facing |

⚠️ **The typed `FINAL`, `GO!`, `WIN!`, `PRESS ENTER`, `PAUSED` and `UP / DOWN`
still in the source are FALLBACKS, not leftovers.** `drawArt` (and `drawArrow`)
return 0 when a sheet has not loaded and the typed line stands in, so the game
is playable before its art arrives. Do not "finish" them.

### Dropped rather than lettered
`BOARD!` — the rebound call. Removed 2026-12-05; a rebound is the one event here
that needed no announcing.

## 4. The rule every swap follows

Each drawn word needs an on-screen **unit**, and the unit is a judgement made on
screen rather than a dpi shared between scans — the five masters were captured
separately and their pixel sizes are not comparable.

```
ARROW: 9 / FRONT_META.cursor[2]   -- cursor[2] is the frame WIDTH, which a
                                     quarter turn makes its screen HEIGHT
MARK_UNIT    = 21 / WORD_META.p1[3]              P1 over a head
TEMPO_UNIT   = 11 / WORD_META.tempo[3]           the HUD's period label
SCORE_UNIT   = 27 / WORD_META.cesta[3]           CESTA! in the banner
DUNK_UNIT    = 31 / DUNK_META.toma[3]            TOMA! in the same banner
SAY_FIRE     = 17 / DUNK_META.toma[3]            the fire line's word
END_UNIT     = 16 / WORD_META.final[3]           FINAL
WIN_UNIT     = 16 / WORD_META.venceu[3]          VENCEU
VAI_UNIT     = 18 / WORD_META.vai[3]             VAI!
BREAK_UNIT   = 15 / WORD_META.meioTempo[3]       the halftime phrase
QUARTER_UNIT = 20 / WORD_META.primeiroQuarto[3]  the quarter announcement
CALL_UNIT    = 11 / DUNK_META.toma[3]            the floating calls
```

Three rules that have already cost time here:

- **Keep the typed line as a fallback.** `drawArt` returns 0 when the sheet has
  not loaded; every swap is `if(!drawArt(...)) txt(...)`. The game stays
  playable before its art arrives, and `FINAL`, `GO!` and `WIN!` still appear in
  the source for exactly that reason.
- **A frame is anchored on its CENTRE, `txt` on its TOP.** Converting a typed
  `y` means adding half the frame's drawn height, not nudging until it looks
  right.
- **The break and full-time cards are drawn AFTER the floating texts**, and
  their panel covers y 60–140. A world-space call under that panel is invisible
  — which looked exactly like the call not firing while it was being built.
