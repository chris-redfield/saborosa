#!/usr/bin/env python3
"""
BASQUETITO's hand lettering, out of two masters into two packs.

  saborosa-basquetito-texto-02.png -> hoops-words.png / WORD_META   (22 lines)
  saborosa-basquetito-texto-04.png -> hoops-dunk.png  / DUNK_META   (16 lines)

TWO PACKS AND NOT ONE, because they are two sheets and a pack is one scale. The
score words and the dunk words land in the SAME banner on screen, so they are
matched there, by each pack stating its own on-screen size -- not here, by
pretending two captures share a dpi. See [[wire_art_as_drawn]].

⚠️ THE TWO SHEETS NEED TWO DIFFERENT WAYS OF FINDING A LINE, and that is a fact
about the drawings rather than a preference:

  texto-02 is cut on ROWS WITH NO INK. It has 22 such bands and they are the 22
  lines -- but only because one line of it is deliberately TWO ROWS TALL: `P1`
  and `P2` have their pointing triangles drawn BELOW them, and the band holds
  together only because `VAI!` sits beside them and bridges the gap. Splitting
  that band on rows would orphan both triangles.

  texto-04 CANNOT be cut on rows, and 11 bands for 16 lines is how that shows
  up: its exclamation marks hang below the baseline far enough to overlap the
  ascenders of the line beneath, so the ink never clears a row between them.
  They do not TOUCH, though -- so the lines are found as CONNECTED COMPONENTS
  grouped by where their centres sit, which is a fact about the ink and not a
  threshold picked to work today.

⚠️ EITHER WAY THE COUNT IS ASSERTED AGAINST THE DECLARED NAMES. Every line is
named below in sheet order; if the cut finds a different number, the build stops
instead of silently shifting every name down by one and giving the game a word
that says something else.

⚠️ THREE OF texto-04's LINES ARE CUT AND NOT PACKED (the `-` prefix). ERROU
FEIO!!, ERRO BRUTAL!! and MANDOU MAL! are MISS words and the user excluded them
from the dunk bag. They are still named and still cut, because dropping them
from the list would break the ordering assert that protects the other thirteen.
⚠️ AND NOT PACKING THEM IS THE POINT -- a word that must never be dealt is kept
out by the SHAPE OF THE FILE, not by a condition in the draw code that the next
reader can delete. The bag is the pack; if it is not in the pack it cannot be
dealt. (The pause-words pack learnt this one the hard way.)

⚠️ THE POINTER IS IN THE ART. `p1` and `p2` are a label with a triangle under it,
and the triangle's TIP is where the marker has to touch the player's head. So
those two frames carry a measured anchor -- the centre of the ink in their very
last row -- instead of being centred like everything else. A frame centred on its
own box would float the tip wherever the label happens to be wide.

Writes:  assets-v2/hoops-dungeon/hoops-words.png + hoops-words.js
         assets-v2/hoops-dungeon/hoops-dunk.png  + hoops-dunk.js
"""
import argparse, json, os, sys
import numpy as np
import cv2
from PIL import Image
Image.MAX_IMAGE_PIXELS = None

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DIR = os.path.join(ROOT, 'assets-v2/hoops-dungeon')

# Pieces smaller than this are specks in the master, not lettering. Printed when
# dropped -- a silently discarded piece is how an accent or a dot goes missing.
MIN_PIECE_PX = 400
PAD = 2

SHEETS = [
    dict(
        name='texto-02', src='saborosa-basquetito-texto-02.png',
        png='hoops-words.png', js='hoops-words.js', meta='WORD_META',
        method='rows', cut=0.5,
        # One entry per line, in sheet order. A line with several names is split
        # into that many pieces at its widest gaps -- NOT at a fixed gap width,
        # because `P1 P2` are 136px apart while the two words of PRIMEIRO TEMPO
        # are 91px apart, and a threshold between those two numbers is a
        # coincidence waiting to be re-cut.
        lines=[
            ['saborosaSports'],
            ['player1', 'player2'],
            ['p1', 'p2', 'vai'],
            ['meioTempo'],
            # ⚠️ SPLIT, AND THE RIGHT HALF IS THE ONE THE GAME USES. The HUD
            # label is `TEMPO 1`, not `PRIMEIRO TEMPO` -- the full phrase is
            # fourteen letters and it crowded the clock. So this one band gives
            # up its whole-phrase frame to yield the word TEMPO on its own,
            # which the game then pairs with a hand-drawn digit. The other
            # `* TEMPO` lines stay whole; re-splitting them would only pack the
            # same word four more times.
            ['primeiro', 'tempo'], ['segundoTempo'],
            ['terceiroTempo'], ['quartoTempo'],
            ['primeiroQuarto'], ['segundoQuarto'],
            ['terceiroQuarto'], ['quartoQuarto'],
            ['inicio'], ['inicioDeJogo'], ['final'], ['fimDeJogo'],
            ['timeA', 'perdeu'], ['timeB', 'venceu'],
            ['cesta'], ['ponto'], ['sexta'], ['sextou'],
        ],
        tips=['p1', 'p2'],
    ),
    dict(
        name='texto-01', src='saborosa-basquetito-texto-01.png',
        png='hoops-names.png', js='hoops-names.js', meta='NAME_META',
        method='cols', cut=0.5,
        # TWO COLUMNS, declared separately because they do not share a rhythm.
        columns=[
            # the teams
            [['time'], ['batidao'], ['saborosa'], ['ostras'], ['nitros'],
             ['malborao'], ['ninjos'], ['bonitus'], ['daRuaDeTras'],
             ['donosDaBola']],
            # the players -- cut and packed, not wired to anything yet
            [['ipaneima'], ['lebron'], ['erkpa'], ['juixy'], ['tom'],
             ['narutobi'], ['jiraia'], ['ninjo'], ['davinti'], ['diego'],
             ['crivo'], ['dibale'], ['duda'], ['didi'], ['nene']],
        ],
        tips=[],
    ),
    dict(
        name='texto-04', src='saborosa-basquetito-texto-04.png',
        png='hoops-dunk.png', js='hoops-dunk.js', meta='DUNK_META',
        method='blobs', cut=0.5,
        # ⚠️ DERIVED FRAMES: (name, parent, x0, x1) in the PARENT's own cut
        # pixels. They add no pixels to the sheet -- they are a rectangle
        # over a line that is already on it, trimmed to their own ink. Both
        # were asked for on 2026-12-05 and both cut at a real gap in the
        # drawing, not at a guess:
        #   eita  -- EITA POHA!!! has a 37px empty column between the words
        #   enter -- the two Rs of ENTERRADA touch over just 5px of ink at
        #            x=434, the narrowest neck in the whole line
        #   demais -- BRUTAL DEMAIS!! has a 74px empty column after BRUTAL
        subs=[('eita', 'eitaPoha', 0, 306), ('enter', 'enterrada', 0, 434),
              ('demais', 'brutalDemais', 679, 1320)],
        lines=[
            ['enterrada'], ['enterradaBrutal'], ['brutalDemais'],
            # ⚠️ mandouMal LOST ITS `-` ON 2026-12-05. The artist gave it a
            # job -- it is what the game says when a shot rattles out -- so
            # it has to be PACKED. The other two miss words keep theirs.
            # Packing it means the bag can no longer be `every key in the
            # pack`, so index.html subtracts it by name in DUNK_CLAIMED,
            # alongside the two fire words. That is weaker than the shape of
            # this file and it is the price of drawing the word at all.
            ['-errouFeio'], ['-erroBrutal'], ['mandouMal'],
            ['mandouBem'], ['otimo'], ['eitaPoha'], ['eitcha'], ['brabo'],
            ['toma'], ['detonou'], ['bora'], ['arraso'], ['taComTudo'],
        ],
        tips=[],
    ),
]


def mask_of(path):
    im = Image.open(path).convert('RGBA')
    a = np.array(im)
    ink = a[:, :, 3] > 128
    if a[:, :, 3].min() == 255:            # an opaque master: ink is the dark
        ink = a[:, :, :3].mean(2) < 230
    return im, ink


def runs(flags):
    """[(start, end)] of the True runs in a 1-D boolean array."""
    out, s = [], None
    for i, v in enumerate(flags):
        if v and s is None:
            s = i
        elif not v and s is not None:
            out.append((s, i - 1)); s = None
    if s is not None:
        out.append((s, len(flags) - 1))
    return out


def strips(ink, n):
    """Split the sheet into `n` column strips at its widest column gaps.

    texto-01 is laid out as TWO COLUMNS -- team names on the left, player names
    on the right -- and the two run to different rhythms, so a row cut across
    the whole sheet bundles a team name together with whatever player names
    happen to sit beside it. The gutter is 150px against 55px between words, so
    the split is taken at the widest gaps and PRINTED, not at a fixed width.
    """
    on = runs(ink.any(0))
    if n == 1:
        return [(on[0][0], on[-1][1])]
    gaps = sorted(((on[i + 1][0] - on[i][1], i) for i in range(len(on) - 1)),
                  reverse=True)[:n - 1]
    print('    column gutters of %s px' % sorted(g for g, _ in gaps))
    at = sorted(i for _, i in gaps)
    out, start = [], 0
    for i in at:
        out.append((on[start][0], on[i][1])); start = i + 1
    out.append((on[start][0], on[-1][1]))
    return out


def lines_by_rows(ink):
    # Bands with no ink between them: nothing from a neighbouring line can be
    # inside one, so these need no mask.
    return [(y0, y1) for y0, y1 in runs(ink.any(1))], None, None


def label_pieces(ink):
    """Every piece of ink on the sheet, with the label array that made them."""
    n, lab, stats, _ = cv2.connectedComponentsWithStats(
        ink.astype(np.uint8), connectivity=8)
    pieces, dropped = [], 0
    for i in range(1, n):
        x, y, w, h, area = stats[i]
        if area < MIN_PIECE_PX:
            dropped += 1
            continue
        pieces.append((y, y + h - 1, h, x, x + w - 1, i))
    if dropped:
        print('    dropped %d speck(s) under %d px' % (dropped, MIN_PIECE_PX))
    return lab, pieces


def group_lines(pieces, quiet=False):
    """
    Group pieces into lines.

    ⚠️ CENTRES ALONE DO NOT WORK, and the first attempt found 23 lines for 16 on
    texto-04. An exclamation mark is TWO pieces -- a stem and a dot -- and the
    dot sits entirely below the letters it belongs to, close enough to the next
    line to be nearer it by some measures. Worse, two consecutive lines of that
    sheet actually OVERLAP by 9px, so "merge what overlaps" fuses two real lines.

    So the lines are found from the LETTERS ONLY, and everything small is then
    posted to the line it belongs to. What counts as a letter is not a tuned
    number: the piece heights are plainly bimodal -- marks run 54-96px and
    letters 222-382 on texto-04, with nothing between -- so the cut is the
    MIDDLE OF THE WIDEST EMPTY RANGE, and a sheet where no such range exists
    stops the build instead of being guessed at.
    """
    hs = sorted(p[2] for p in pieces)
    span, lo, hi = max((hs[i + 1] - hs[i], hs[i], hs[i + 1])
                       for i in range(len(hs) - 1))
    if span < np.median(hs) * 0.3:
        # No marks worth separating: every piece is a letter.
        lo = hi = 0
        cut = 0
    else:
        cut = (lo + hi) / 2.0
    letters = [p for p in pieces if p[2] >= cut]
    marks = [p for p in pieces if p[2] < cut]
    if not quiet:
        print('    %d letters, %d marks%s' % (len(letters), len(marks),
              '' if cut else ' (no mark/letter split: one size of piece)'))

    letters.sort(key=lambda p: (p[0] + p[1]) / 2.0)
    gap = np.median([p[2] for p in letters]) * 0.5
    groups, cur = [], [letters[0]]
    for p in letters[1:]:
        if (p[0] + p[1]) / 2.0 - (cur[-1][0] + cur[-1][1]) / 2.0 > gap:
            groups.append(cur); cur = [p]
        else:
            cur.append(p)
    groups.append(cur)
    spans = [[min(p[0] for p in g), max(p[1] for p in g)] for g in groups]
    owned = [set(p[5] for p in g) for g in groups]
    line_of = {}
    for i, g in enumerate(groups):
        for p in g:
            line_of[p] = i

    # ⚠️ A MARK GOES TO THE GLYPH IT IS PART OF, AND THAT GLYPH IS IN ITS OWN
    # COLUMN. Posting marks to the nearest LINE was the second wrong answer:
    # the dot of MANDOU MAL!'s exclamation sits below that line and happens to
    # be nearer MANDOU BEM!'s letters, so it was cropped into MANDOU BEM! and
    # that frame drew with a stray dot floating over it. An exclamation's dot is
    # directly under its own stem and an accent is directly over its own letter,
    # so the mark is matched to the vertically nearest letter THAT OVERLAPS IT
    # HORIZONTALLY -- the one it is a piece of.
    for y0, y1, h, x0, x1, cid in marks:
        best, bd = None, None
        for p in letters:
            if p[4] < x0 or p[3] > x1:
                continue
            d = max(0, p[0] - y1) + max(0, y0 - p[1])
            if bd is None or d < bd:
                best, bd = p, d
        i = line_of[best] if best is not None else int(np.argmin(
            [max(0, a - y1) + max(0, y0 - b) for a, b in spans]))
        spans[i][0] = min(spans[i][0], y0)
        spans[i][1] = max(spans[i][1], y1)
        owned[i].add(cid)
    return [(a, b) for a, b in spans], owned


def lines_by_blobs(ink):
    lab, pieces = label_pieces(ink)
    spans, owned = group_lines(pieces)
    return spans, lab, owned


def split_cols(ink, y0, y1, count, sx0=None, sx1=None):
    """The band's `count` pieces, split at its `count-1` widest column gaps."""
    cols = ink[y0:y1 + 1].any(0)
    if sx0 is not None:              # keep a strip's band inside its own column
        cols = cols.copy()
        cols[:sx0] = False; cols[sx1 + 1:] = False
    on = runs(cols)
    if count == 1:
        return [(on[0][0], on[-1][1])]
    gaps = sorted(((on[i + 1][0] - on[i][1], i) for i in range(len(on) - 1)),
                  reverse=True)[:count - 1]
    at = sorted(i for _, i in gaps)
    pieces, start = [], 0
    for i in at:
        pieces.append((on[start][0], on[i][1])); start = i + 1
    pieces.append((on[start][0], on[-1][1]))
    print('      split at gaps of %s px' % sorted(g for g, _ in gaps))
    return pieces


def build(cfg, dry):
    src = os.path.join(DIR, cfg['src'])
    print('==> %s' % cfg['src'])
    im, ink = mask_of(src)
    print('    %dx%d' % im.size)

    if cfg['method'] == 'cols':
        # ⚠️ ONE LABELLING FOR THE WHOLE SHEET, then the pieces are handed out by
        # column. Labelling each strip separately would give every strip its own
        # id space, and the masks below are keyed by id. Each strip is grouped
        # and checked against its OWN names -- texto-01's two columns do not
        # share a rhythm, and DIEGO/CRIVO touch, so rows alone cannot cut it.
        lab, pieces = label_pieces(ink)
        found, owned, cols = [], [], []
        for (sx0, sx1), names in zip(strips(ink, len(cfg['columns'])),
                                     cfg['columns']):
            mine = [p for p in pieces if p[3] >= sx0 and p[4] <= sx1]
            got, own = group_lines(mine, quiet=True)
            print('    strip x %d-%d: %d lines, %d declared'
                  % (sx0, sx1, len(got), len(names)))
            if len(got) != len(names):
                for i, (a, b) in enumerate(got):
                    print('      %2d  y %5d-%5d' % (i, a, b))
                sys.exit('ERROR: strip x %d-%d cut %d lines but %d names are '
                         'declared.' % (sx0, sx1, len(got), len(names)))
            # The strip's own x bounds travel with each line, so split_cols
            # cannot wander into the neighbouring column.
            found += [(a, b, sx0, sx1) for a, b in got]
            owned += own
            cols += names
        cfg = dict(cfg, lines=cols)
    else:
        found, lab, owned = (lines_by_rows if cfg['method'] == 'rows'
                             else lines_by_blobs)(ink)
    want = len(cfg['lines'])
    print('    %s found %d lines, %d declared' % (cfg['method'], len(found), want))
    if len(found) != want:
        for i, (y0, y1) in enumerate(found):
            print('      %2d  y %5d-%5d' % (i, y0, y1))
        sys.exit('ERROR: %s cut %d lines but %d names are declared. The sheet or '
                 'the name list has moved -- fix one of them, do not renumber '
                 'blind.' % (cfg['src'], len(found), want))

    k = cfg['cut']
    tiles, meta = [], {}
    for li, (band, names) in enumerate(zip(found, cfg['lines'])):
        y0, y1 = band[0], band[1]
        parts = split_cols(ink, y0, y1, len(names),
                           band[2] if len(band) > 2 else None,
                           band[3] if len(band) > 2 else None)
        for name, (x0, x1) in zip(names, parts):
            # Trim each piece to its OWN ink: a column of a two-row band would
            # otherwise carry the full band height, which is how `VAI!` would
            # end up with two rows of empty space bolted under it.
            sub = ink[y0:y1 + 1, x0:x1 + 1]
            # ⚠️ A FRAME IS A RECTANGLE AND A LINE IS NOT. On texto-04 the lines
            # interleave, so MANDOU MAL!'s exclamation dot sits INSIDE the
            # rectangle that holds MANDOU BEM! -- and a raw crop copies it in,
            # giving that word a stray dot floating over it. Grouping the pieces
            # correctly does not fix that by itself: the pieces this line owns
            # have to be the only ones the crop keeps. So where the lines were
            # found as components, everything the line does not own is erased.
            if owned is not None:
                sub = sub & np.isin(lab[y0:y1 + 1, x0:x1 + 1], list(owned[li]))
            ry = np.where(sub.any(1))[0]
            rx = np.where(sub.any(0))[0]
            by0, by1 = y0 + ry.min(), y0 + ry.max()
            bx0, bx1 = x0 + rx.min(), x0 + rx.max()
            tile = im.crop((bx0, by0, bx1 + 1, by1 + 1))
            if owned is not None:
                keep = sub[ry.min():ry.max() + 1, rx.min():rx.max() + 1]
                a = np.array(tile)
                a[:, :, 3] = np.where(keep, a[:, :, 3], 0)
                tile = Image.fromarray(a)
            w, h = int(round(tile.width * k)), int(round(tile.height * k))
            tile = tile.resize((w, h), Image.LANCZOS)

            if name.startswith('-'):
                print('      %-16s %4dx%-4d  SKIPPED (excluded from the bag)'
                      % (name[1:], w, h))
                continue

            # The anchor. Centre for everything, except the two markers whose
            # triangle tip is the thing that has to land on a head.
            if name in cfg['tips']:
                last = np.where(sub.any(0) & sub[ry.max()])[0]
                ax = (x0 + last.mean() - bx0) * k
                ay = float(h)
                print('      %-16s %4dx%-4d  tip anchor at %.1f,%.1f'
                      % (name, w, h, ax, ay))
            else:
                ax, ay = w / 2.0, h / 2.0
                print('      %-16s %4dx%-4d' % (name, w, h))
            tiles.append((name, tile, round(ax, 1), round(ay, 1)))

    # Pack into rows.
    SW = 2048
    x = y = rowh = PAD
    for name, t, ax, ay in tiles:
        if x + t.width + PAD > SW:
            x = PAD; y += rowh + PAD; rowh = 0
        meta[name] = [x, y, t.width, t.height, ax, ay]
        x += t.width + PAD; rowh = max(rowh, t.height)
    SH = y + rowh + PAD
    # Derived frames, after packing because they are expressed against the
    # parent's place ON THE SHEET. Trimmed to their own ink so a word cut
    # off a line with descenders does not carry the line's full height.
    tile_of = {n: t for n, t, _, _ in tiles}
    subs = []
    for sname, parent, x0, x1 in cfg.get('subs', []):
        pt = tile_of[parent]
        if not (0 <= x0 < x1 <= pt.width):
            sys.exit('ERROR: sub %s wants x %d-%d of %s, which is %d wide'
                     % (sname, x0, x1, parent, pt.width))
        bb = pt.crop((x0, 0, x1, pt.height)).split()[-1].getbbox()
        if bb is None:
            sys.exit('ERROR: sub %s is empty' % sname)
        sx, sy = meta[parent][0] + x0 + bb[0], meta[parent][1] + bb[1]
        sw, sh = bb[2] - bb[0], bb[3] - bb[1]
        meta[sname] = [sx, sy, sw, sh, round(sw / 2.0, 1), round(sh / 2.0, 1)]
        subs.append(sname)
        print('      %-16s %4dx%-4d  derived from %s[%d:%d]'
              % (sname, sw, sh, parent, x0, x1))
    if dry:
        print('    dry run: sheet would be %dx%d' % (SW, SH)); return
    sheet = Image.new('RGBA', (SW, SH), (0, 0, 0, 0))
    for name, t, _, _ in tiles:
        sheet.paste(t, (meta[name][0], meta[name][1]), t)
    out_png = os.path.join(DIR, cfg['png'])
    sheet.save(out_png, optimize=True)
    print('    wrote %s  %dx%d  %.1f KB'
          % (cfg['png'], SW, SH, os.path.getsize(out_png) / 1024))

    body = ','.join('"%s":[%s]' % (n, ','.join(str(v) for v in meta[n]))
                    for n in [t[0] for t in tiles] + subs)
    open(os.path.join(DIR, cfg['js']), 'w').write(
        '// generated by tools/build-hoops-words.py -- do not hand-edit\n'
        '// [sx,sy,w,h,ax,ay] from %s, cut at ONE scale (%.3f of the master).\n'
        '// ax,ay is the frame centre, EXCEPT p1/p2 where it is the triangle tip.\n'
        'const %s={%s};\n' % (cfg['src'], k, cfg['meta'], body))
    print('    wrote %s' % cfg['js'])


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--dry-run', action='store_true')
    ap.add_argument('--only', help='texto-02 or texto-04')
    a = ap.parse_args()
    for cfg in SHEETS:
        if a.only and cfg['name'] != a.only:
            continue
        build(cfg, a.dry_run)


if __name__ == '__main__':
    main()
