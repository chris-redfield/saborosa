#!/usr/bin/env python3
"""
BASQUETITO's hand-drawn numbers -- a READING of batidao's TIME ATTACK pack,
not a copy of it.

⚠️ THIS TOOL CUTS NOTHING AND WRITES NO PNG. The digits were drawn, cut and
   shipped months ago for the beat 'em up's TIME ATTACK mode; they live in
   assets-v2/beatemup-dungeon/batidao-timeattack-game.png and BASQUETITO reads
   that file IN PLACE, the same way DA RUA DE TRAS reads the beat 'em up's own
   fighter atlases. A second copy here would fork art that two games share, and
   a re-cut over there would then reach only one of them. All this tool emits is
   a paste-ready table of rectangles INTO that sheet -- because the game is a
   single file opened off the disk with no server, so it cannot fetch() the JSON
   that sits beside the PNG.

WHAT IT TAKES, and why those and not the others:

  b0..b9   THE ASSEMBLED CARD DIGITS, for the score, the clock and the shot
           clock. A whole-number tile cannot be zero-padded and BASQUETITO's
           clock is M:SS, so `2:07` out of tiles would read `2:7`; and a tile
           pack stops at 100 while an assembled number does not stop.
  n0..n100 THE WHOLE-NUMBER TILES, one drawing per number, for `3 / 4` and
           nothing else. BOTH FAMILIES, THEN -- and that is not indecision, it
           is the sheet. The artist drew 0..100 at HUD size and only 0..9 at
           card size, and TIME ATTACK reads that asymmetry as an instruction:
           47 is one drawing, so pick it whole. A counter like `3 / 4` is the
           exact case the tiles were drawn for -- small, never padded, and the
           same `a / b` batidao itself sets with them.
  slash    ⚠️ AND THE SLASH IS WHY THE TILES HAD TO COME TOO. It is 77px tall
           against a tile's 65 and a card digit's 152, so beside a card digit
           it renders at half height and reads as a stray mark. That is not an
           accident to correct by scaling it up -- build-timeattack-words.py
           cuts it on the SAME ROW as n0..n9, and time-attack.js only ever
           draws it between two `_wNum` tiles. It is a member of the tile
           family. Nothing here is rescaled to match anything else; the frames
           are put back with the relatives they were drawn beside.

⚠️ AND A COLON, WHICH THE PACK DOES NOT HAVE. The clock is M:SS and there is no
   colon anywhere in those 123 frames -- nor a full stop, nor a dash. Rather
   than draw one in code (two squares next to this ink would announce
   themselves), it is BORROWED: the dot of the `!` in the pack's own VAI! frame
   is a round hand-inked blob, and two of them stacked is a colon in the same
   hand, the same ink and the same wobble as the digits beside it.

   The blob touches the `I` of VAI on its left and the `!`'s stem above it, so
   it cannot be found by flood fill -- the whole word is one connected mass of
   ink. It is found by cutting in from a corner instead: everything right of
   the I's stem and below the !'s stem IS the dot. Those two bounds are the
   only hand-measured numbers in this file, so the result is CHECKED rather
   than trusted -- the blob is a disc, so its box must come out square, and a
   re-cut of the pack that moves anything will fail that assert loudly instead
   of quietly emitting a rectangle with a stem in it.

Writes:  assets-v2/hoops-dungeon/hoops-digits.js   (paste-ready DIG_META)
"""
import json, os, sys
from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PACK = os.path.join(ROOT, 'assets-v2/beatemup-dungeon/batidao-timeattack-sprites.json')
SHEET = os.path.join(ROOT, 'assets-v2/beatemup-dungeon/batidao-timeattack-game.png')
OUT_JS = os.path.join(ROOT, 'assets-v2/hoops-dungeon/hoops-digits.js')

# The two hand-measured bounds, in the `vai` frame's OWN pixels: the right edge
# of the I's stem, and a row in the clear gap between the !'s stem and the dot.
# Everything right of the first and below the second is the dot and nothing
# else. Both are asserted below, not trusted.
DOT_X_MIN, DOT_Y_MIN = 382, 164
DOT_SQUARE_TOL = 4          # it is a disc: w and h must agree within this


def dot_rect(sheet, f):
    """The ! dot's rectangle, in the sheet's own coordinates."""
    px = sheet.crop((f['x'], f['y'], f['x'] + f['w'], f['y'] + f['h'])).load()
    xs, ys = [], []
    for y in range(DOT_Y_MIN, f['h']):
        for x in range(DOT_X_MIN, f['w']):
            if px[x, y][3] > 128:
                xs.append(x); ys.append(y)
    if not xs:
        sys.exit('no ink right of x=%d / below y=%d in `vai` -- the pack moved; '
                 're-measure DOT_X_MIN/DOT_Y_MIN against the frame' % (DOT_X_MIN, DOT_Y_MIN))
    w, h = max(xs) - min(xs) + 1, max(ys) - min(ys) + 1
    if abs(w - h) > DOT_SQUARE_TOL:
        sys.exit('the `vai` dot came out %dx%d, which is not a disc -- the cut is '
                 'catching a stem. Re-measure DOT_X_MIN/DOT_Y_MIN.' % (w, h))
    print('  colon dot: %dx%d at %d,%d in the sheet (square to %dpx)'
          % (w, h, f['x'] + min(xs), f['y'] + min(ys), abs(w - h)))
    return [f['x'] + min(xs), f['y'] + min(ys), w, h]


def main():
    defs = json.load(open(PACK))['frames']
    sheet = Image.open(SHEET).convert('RGBA')
    print('reading %s (%dx%d, %d frames)'
          % (os.path.basename(SHEET), sheet.width, sheet.height, len(defs)))

    meta = {}
    for d in range(10):
        f = defs['b%d' % d]
        meta[str(d)] = [f['x'], f['y'], f['w'], f['h']]
    meta['dot'] = dot_rect(sheet, defs['vai'])
    # the tile family: one drawing per whole number, plus the slash that was cut
    # beside them. Keyed `t<n>` so the game cannot reach for one by accident.
    tiles = {}
    for n in range(101):
        f = defs['n%d' % n]
        tiles['t%d' % n] = [f['x'], f['y'], f['w'], f['h']]
    f = defs['slash']
    tiles['/'] = [f['x'], f['y'], f['w'], f['h']]

    # The pack's reference height: a ZERO. The game states one target height per
    # slot and every other glyph inherits whatever size it was drawn at, so `1`
    # stays narrower than `5` and `5` keeps its overshoot. Nothing is normalised.
    print('  reference: a zero is %dx%d; `1` is %dx%d, `5` is %dx%d -- as drawn'
          % (meta['0'][2], meta['0'][3], meta['1'][2], meta['1'][3],
             meta['5'][2], meta['5'][3]))

    print('  the slash is %dx%d -- a tile is %dx%d and a card digit %dx%d, which '
          'is why it goes with the tiles' % (tiles['/'][2], tiles['/'][3],
          tiles['t0'][2], tiles['t0'][3], meta['0'][2], meta['0'][3]))

    def table(d, order):
        return ','.join('"%s":[%s]' % (k, ','.join(str(v) for v in d[k])) for k in order)
    open(OUT_JS, 'w').write(
        '// generated by tools/build-hoops-digits.py -- do not hand-edit\n'
        '// [sx,sy,w,h] INTO assets-v2/beatemup-dungeon/batidao-timeattack-game.png,\n'
        '// which BASQUETITO reads in place. `dot` is half a colon: see the tool.\n'
        'const DIG_META={%s};\n'
        '// the whole-number tiles and the slash cut beside them: a `3 / 4`.\n'
        'const TILE_META={%s};\n'
        % (table(meta, [str(d) for d in range(10)] + ['dot']),
           table(tiles, ['t%d' % n for n in range(101)] + ['/'])))
    print('wrote', OUT_JS)


if __name__ == '__main__':
    main()
