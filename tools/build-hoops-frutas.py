#!/usr/bin/env python3
"""
Cuts the FRUTAS -- LARANJA and BERINJELA -- out of the MAIN GAME's 9x5 packs and
packs them into one atlas for hoops-dungeon.

WHAT THESE PACKS ARE. `saborosa-elementos-*-game.png` are Painted Isle character
packs: 9 columns x 5 rows, frame (row, col) = frames[row*9 + col], with the rects
already authored in the matching `-sprites.json`. This tool does NOT re-cut them;
it reads those rects, which is the whole reason it is short.

  ROWS ARE FACINGS, front to back:
      0 down (at the camera)  1 down_left  2 LEFT  3 up_left  4 up (away)
  COLUMNS ARE POSES. beatemup-dungeon/src/config.js POSE names them:
      0 idle/walk   1 jab   2 straight   3 hurt/down   5,6,7 finisher
    4 and 8 are unassigned there and are free here.

  ONLY ROW 2 IS CUT. hoops is a side-on game, so the side-on facing is the only
  one it can use; the other four rows are left in the source packs for whenever
  the court gets a front-on camera. All NINE columns of it are cut even though
  the pose map uses seven, so re-mapping a pose costs an edit in the game and not
  a re-run of this tool.

⚠️ THESE CHARACTERS HAVE NO LEGS, so there is no run cycle to find. The game
   invents one out of the body squash between the poses -- see ANIM in the game.
   Nothing here can fix that; it is a fact about the drawings.

⚠️ THE ANCHOR IS MEASURED ON THE BODY, NEVER THE FRAME BBOX. Column 5 throws an
   arm clear over the head with the palm open, which makes that frame both taller
   and wider on one side. Centre a frame on its bbox and the fruit slides sideways
   the moment it raises its arm -- the same bug the beat 'em up's coconut cutter
   exists to avoid. The body colour is unique within each pack (the palettes are
   permuted between them: LARANJA is a yellow body with red gloves and tan leaves,
   BERINJELA a tan body with yellow gloves and a red stalk), so the body mask is
   just "pixels of the body colour", and the anchor is its horizontal centroid and
   its ground line.

Writes:  assets-v2/hoops-dungeon/hoops-frutas.png
         assets-v2/hoops-dungeon/hoops-frutas.js   (paste-ready FRU_META)
"""
import io, json, os, sys
from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUTDIR = os.path.join(ROOT, 'assets-v2', 'hoops-dungeon')
ROW = 2            # the side-on facing
PAD = 2            # transparent gutter between packed frames

# name in the game  ->  (source stem, body colour)
PACKS = [
    ('laranja',   'saborosa-elementos-laranja-game',  (0xff, 0xea, 0x3e)),
    ('berinjela', 'saborosa-elementos-eggplant-game', (0xc8, 0xbb, 0x9b)),
]
TOL = 40           # per-channel tolerance; the art is flat but PNG has fringes


def body_mask(px, w, h, col):
    """Pixels of the pack's body colour. Unique to the body -- see the header."""
    m = bytearray(w * h)
    for y in range(h):
        for x in range(w):
            r, g, b, a = px[x, y]
            if a > 128 and abs(r - col[0]) < TOL and abs(g - col[1]) < TOL and abs(b - col[2]) < TOL:
                m[y * w + x] = 1
    return m


def anchor(im, col):
    """(ax, ay, body_top, body_bottom) in frame pixels.

    ax  horizontal centroid of the body
    ay  the GROUND LINE: the body's lowest row, carried down through the black
        outline that wraps it, so the fruit stands on the floor instead of
        floating the thickness of its own ink above it.
    """
    w, h = im.size
    px = im.load()
    m = body_mask(px, w, h, col)
    xs = [x for y in range(h) for x in range(w) if m[y * w + x]]
    ys = [y for y in range(h) for x in range(w) if m[y * w + x]]
    if not xs:
        raise SystemExit('no body pixels -- wrong body colour for this pack?')
    ax = sum(xs) / len(xs)
    x0, x1 = min(xs), max(xs)
    bot = max(ys)
    # carry the ground line down through the outline: keep going while the row is
    # still mostly ink across the body's own width, at most 6 rows.
    span = max(1, x1 - x0 + 1)
    for _ in range(6):
        y = bot + 1
        if y >= h:
            break
        opaque = sum(1 for x in range(x0, x1 + 1) if px[x, y][3] > 128)
        if opaque * 2 < span:
            break
        bot = y
    return ax, bot + 1.0, min(ys), bot


def main():
    packs, sheets = {}, {}
    for name, stem, col in PACKS:
        png = os.path.join(ROOT, 'assets', stem + '.png')
        js = os.path.join(ROOT, 'assets', stem.replace('-game', '-sprites') + '.json')
        img = Image.open(png).convert('RGBA')
        d = json.load(io.open(js, encoding='utf-8'))
        cols = d['cols']
        if d['rows'] <= ROW:
            raise SystemExit('%s has no row %d' % (stem, ROW))
        out = []
        for c in range(cols):
            f = d['frames'][ROW * cols + c]
            cell = img.crop((f['x'], f['y'], f['x'] + f['w'], f['y'] + f['h']))
            bb = cell.getbbox()                      # trim the authored padding
            if bb is None:
                raise SystemExit('%s row %d col %d is empty' % (stem, ROW, c))
            cell = cell.crop(bb)
            ax, ay, btop, bbot = anchor(cell, col)
            out.append({'im': cell, 'ax': ax, 'ay': ay,
                        'bodyH': bbot - btop + 1, 'frameH': cell.size[1]})
        packs[name] = out
        sheets[name] = stem
        print('%-10s %d frames  idle frame %d px tall, of which body %d px'
              % (name, len(out), out[0]['frameH'], out[0]['bodyH']))

    # --- pack: one shelf per character, frames in column order ---
    W = max(sum(f['im'].size[0] + PAD for f in fs) for fs in packs.values()) + PAD
    rows = [(n, fs, max(f['im'].size[1] for f in fs)) for n, fs in packs.items()]
    H = sum(r[2] + PAD for r in rows) + PAD
    atlas = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    meta, y = {}, PAD
    for name, fs, rh in rows:
        x = PAD
        meta[name] = []
        for f in fs:
            w, h = f['im'].size
            atlas.paste(f['im'], (x, y))
            meta[name].append([x, y, w, h, round(f['ax'], 1), round(f['ay'], 1)])
            x += w + PAD
        y += rh + PAD

    os.makedirs(OUTDIR, exist_ok=True)
    ap = os.path.join(OUTDIR, 'hoops-frutas.png')
    atlas.save(ap, optimize=True)

    # THE SIDE-ON IDLE FRAME HEIGHT, which is what p.h is derived from in the
    # game -- NOT the body height measured for the anchor. p.h is the full
    # silhouette: it sets the shadow, where a held ball sits, the player marker
    # and the block reach, so the leaves and the stalk count. Measuring the body
    # instead would put LARANJA's logical head 34px below her real one and she
    # could never be blocked. The existing packs are measured the same way
    # (coco 105, barata 210 source px).
    tall = {n: int(round(fs[0]['frameH'])) for n, fs in packs.items()}
    body = {n: int(round(fs[0]['bodyH'])) for n, fs in packs.items()}
    jp = os.path.join(OUTDIR, 'hoops-frutas.js')
    with io.open(jp, 'w', encoding='utf-8') as fh:
        fh.write('// generated by tools/build-hoops-frutas.py -- do not hand-edit\n')
        fh.write('// [sx,sy,w,h,ax,ay] per frame; index IS the source column (pose)\n')
        fh.write('const FRU_META=' + json.dumps(meta, separators=(',', ':')) + ';\n')
        fh.write('// side-on idle FRAME height in atlas px -- p.h comes from this\n')
        fh.write('const FRU_TALL=' + json.dumps(tall, separators=(',', ':')) + ';\n')
        fh.write('// body-only height, recorded for reference; NOT used for p.h\n')
        fh.write('const FRU_BODY=' + json.dumps(body, separators=(',', ':')) + ';\n')
    print('\natlas  %s  %dx%d  %d KB' % (ap, W, H, os.path.getsize(ap) // 1024))
    print('meta   %s' % jp)
    print('idle frame heights', tall, ' body-only', body)


if __name__ == '__main__':
    main()
