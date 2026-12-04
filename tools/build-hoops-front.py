#!/usr/bin/env python3
"""
Cuts BASQUETITO's front end -- the logo, the menu, the mode list and the two
select-screen headings -- out of `saborosa-basquetito-texto-03.png`.

THE SHEET IS ONE COLUMN OF LINES, so the cut is a row cut, with two exceptions
that are both handled by measuring rather than by hand-placed rectangles:

  ⚠️ TWO ROWS ARRIVE SPLIT AND MUST BE PUT BACK. A descender (the `?` of JOGAR
  DE NOVO?, and the ball behind the logo) drops into the gap below its line and
  leaves a 30-50 px sliver of its own. Cutting on "a row with no ink" therefore
  produces 13 bands for 11 lines, and the two orphans are NOT lines -- they are
  the bottoms of the lines above and below them. Anything under MIN_BAND is
  merged into whichever neighbour it is closer to.

  ⚠️ THE CURSOR SHARES A ROW WITH `JOGAR` and cannot be split off by gap: the
  space between the cursor and the J is 59 px, and so is the space between two
  words anywhere else on the sheet. It is split off by COLOUR instead -- the
  cursor is the only red thing above the logo, everything else up there is
  yellow -- which is a fact about the drawing rather than a threshold that
  happens to work today.

⚠️ ONE SCALE FOR THE WHOLE SHEET, which is the standing rule here: the artist
   drew the logo eight times the height of a menu word and that ratio is the
   design. Nothing is normalised against anything else. CUT is the single
   factor, picked so the pack is about 4x the pixels the game will draw -- the
   game renders through setTransform(2,..) with smoothing on -- and the GAME
   owns the on-screen size, as one constant derived from a named target height.

Writes:  assets-v2/hoops-dungeon/hoops-front.png
         assets-v2/hoops-dungeon/hoops-front.js   (paste-ready FRONT_META)
"""
import argparse, os, sys
import numpy as np
from PIL import Image
Image.MAX_IMAGE_PIXELS = None

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(ROOT, 'assets-v2/hoops-dungeon/saborosa-basquetito-texto-03.png')
OUT_PNG = os.path.join(ROOT, 'assets-v2/hoops-dungeon/hoops-front.png')
OUT_JS = os.path.join(ROOT, 'assets-v2/hoops-dungeon/hoops-front.js')

# The lines, top to bottom, exactly as they sit on the sheet. The tool refuses
# to write if the sheet stops producing this many, which is the whole point of
# naming them here rather than counting them at runtime.
LINES = ['inicio', 'jogar', 'opcoes', 'escolhaTime', 'escolhaArena',
         'jogarDeNovo', 'modoDeJogo', 'mode1v2p', 'mode1vcom', 'mode2vcom', 'logo']
ROW_THR = 60      # ink per row below this is a descender, not a line
MIN_BAND = 80     # a band shorter than this is an orphan descender, never a line
PAD = 2


def bands(profile, thr):
    out, s = [], None
    for i, v in enumerate(profile):
        if v > thr and s is None: s = i
        elif v <= thr and s is not None: out.append([s, i - 1]); s = None
    if s is not None: out.append([s, len(profile) - 1])
    return out


def resize_rgba(im, size):
    """Premultiplied downscale -- the master's transparent pixels are white
    underneath, and a plain resize averages that white into every edge."""
    a = np.asarray(im).astype(np.float64)
    a[..., :3] *= a[..., 3:4] / 255.0
    pm = Image.fromarray(a.round().clip(0, 255).astype(np.uint8), 'RGBA').resize(size, Image.LANCZOS)
    b = np.asarray(pm).astype(np.float64)
    al = b[..., 3:4]
    b[..., :3] = np.where(al > 0, b[..., :3] * 255.0 / np.maximum(al, 1e-6), 0)
    return Image.fromarray(b.round().clip(0, 255).astype(np.uint8), 'RGBA')


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--cut', type=float, default=0.5,
                    help='the ONE scale the whole sheet is cut at (default 0.5)')
    ap.add_argument('--dry-run', action='store_true')
    a = ap.parse_args()

    im = Image.open(SRC).convert('RGBA')
    arr = np.asarray(im)
    al, rgb = arr[..., 3], arr[..., :3].astype(int)
    mx, mn = rgb.max(2), rgb.min(2)
    ink = (al > 40) & ((mx < 235) | ((mx - mn) > 28))
    print('master %dx%d' % im.size)

    rb = bands(ink.sum(1), ROW_THR)

    def xspan(y0, y1):
        xs = np.nonzero(ink[y0:y1 + 1].sum(0))[0]
        return (int(xs.min()), int(xs.max())) if len(xs) else None

    # ⚠️ AN ORPHAN GOES TO THE LINE WHOSE X-SPAN CONTAINS IT, not to the one it
    # is vertically nearer. The tail of `JOGAR DE NOVO?` sits 12 rows under its
    # own line and 3 rows above MODO DE JOGO, so "nearest" handed it downwards --
    # and since it reaches 300 px further right than MODO DE JOGO does, it
    # stretched that frame's box and hung a stray mark in the air beside the
    # heading on screen. Which line a descender came off is a question about
    # WHERE IT IS ACROSS THE PAGE; distance only breaks a genuine tie.
    merged = []
    for b in rb:
        if b[1] - b[0] + 1 >= MIN_BAND:
            merged.append(b); continue
        prev = merged[-1] if merged else None
        nxt = next((x for x in rb if x[0] > b[1] and x[1] - x[0] + 1 >= MIN_BAND), None)
        sx = xspan(*b)
        def holds(band):
            if band is None or sx is None: return False
            bs = xspan(*band)
            return bs is not None and bs[0] <= sx[0] and sx[1] <= bs[1]
        hp, hn = holds(prev), holds(nxt)
        if hp != hn:
            take_prev = hp
        else:
            dp = b[0] - prev[1] if prev else 10 ** 9
            dn = nxt[0] - b[1] if nxt else 10 ** 9
            take_prev = dp <= dn and prev is not None
        if take_prev and prev: prev[1] = b[1]
        elif nxt: nxt[0] = b[0]
        elif prev: prev[1] = b[1]
    if len(merged) != len(LINES):
        sys.exit('expected %d lines, the sheet gave %d bands %r -- re-read it before cutting'
                 % (len(LINES), len(merged), merged))

    R, G, B = rgb[..., 0], rgb[..., 1], rgb[..., 2]
    red = (al > 40) & (R > 150) & (R - G > 60) & (R - B > 60)

    def tight(mask, y0, y1):
        sub = mask[y0:y1 + 1]
        ys, xs = np.nonzero(sub)
        if not len(xs): return None
        return (int(xs.min()), int(y0 + ys.min()), int(xs.max()), int(y0 + ys.max()))

    crops = []          # (name, x0, y0, x1, y1)
    for name, (y0, y1) in zip(LINES, merged):
        if name == 'jogar':
            # the cursor is the red on this row; the word is everything else
            cur = tight(red, y0, y1)
            if cur is None: sys.exit('no red cursor found on the JOGAR row')
            # ⚠️ THE RED IS THE FILL, NOT THE SHAPE. The cursor is a red triangle
            # drawn inside a BLACK outline like everything else on the sheet, so
            # blanking only the red columns leaves two slivers of outline behind
            # and `jogar` comes back still carrying them. Grow out from the red to
            # the first empty column on each side: that is the whole cursor.
            cols = ink[y0:y1 + 1].sum(0)
            lo = cur[0]
            while lo > 0 and cols[lo - 1] > 0: lo -= 1
            hi = cur[2]
            while hi < len(cols) - 1 and cols[hi + 1] > 0: hi += 1
            word = ink.copy(); word[:, :hi + 1] = False
            w = tight(word, y0, y1)
            crops.append(('cursor', lo, cur[1], hi, cur[3]))
            crops.append(('jogar', *w))
        else:
            crops.append((name, *tight(ink, y0, y1)))

    k = a.cut
    tiles = []
    for name, x0, y0, x1, y1 in crops:
        w, h = x1 - x0 + 1, y1 - y0 + 1
        tiles.append((name, resize_rgba(Image.fromarray(arr[y0:y1 + 1, x0:x1 + 1]),
                                        (max(1, round(w * k)), max(1, round(h * k))))))
        print('  %-13s %5d x %-5d -> %4d x %-4d' % (name, w, h, tiles[-1][1].size[0], tiles[-1][1].size[1]))

    # shelf-pack: widest first, into a sheet as wide as the widest tile
    tiles.sort(key=lambda t: -t[1].size[1])
    SW = max(t[1].size[0] for t in tiles) + PAD * 2
    x = y = PAD; rowh = 0; meta = {}
    for name, t in tiles:
        w, h = t.size
        if x + w + PAD > SW: x = PAD; y += rowh + PAD; rowh = 0
        meta[name] = [x, y, w, h]
        x += w + PAD; rowh = max(rowh, h)
    SH = y + rowh + PAD
    sheet = Image.new('RGBA', (SW, SH), (0, 0, 0, 0))
    for name, t in tiles:
        sheet.paste(t, (meta[name][0], meta[name][1]), t)
    if a.dry_run:
        print('dry run: sheet would be %dx%d' % (SW, SH)); return
    sheet.save(OUT_PNG, optimize=True)
    print('wrote %s  %dx%d  %.1f KB' % (OUT_PNG, SW, SH, os.path.getsize(OUT_PNG) / 1024))

    body = ','.join('"%s":[%s]' % (n, ','.join(str(v) for v in meta[n])) for n in
                    ['logo', 'inicio', 'jogar', 'opcoes', 'cursor', 'modoDeJogo',
                     'mode1v2p', 'mode1vcom', 'mode2vcom', 'escolhaTime',
                     'escolhaArena', 'jogarDeNovo'])
    open(OUT_JS, 'w').write(
        '// generated by tools/build-hoops-front.py -- do not hand-edit\n'
        '// [sx,sy,w,h] per line, cut at ONE scale (%.3f of the master)\n'
        'const FRONT_META={%s};\n' % (k, body))
    print('wrote', OUT_JS)


if __name__ == '__main__':
    main()
