#!/usr/bin/env python3
"""
Cuts the HOOP and the BALL out of `saborosa-basquetito-poster-02.png` and packs
them into one small atlas for hoops-dungeon. These two replace CODE, not
lettering: the game drew both with canvas primitives (`drawHoop`, `drawBall`).

WHAT IS ACTUALLY ON THE POSTER, measured rather than eyeballed:

  TWO HOOP UNITS, and the right one is a PIXEL-EXACT MIRROR of the left
  (`numpy.array_equal(right, left[:, ::-1])` is True). So only the LEFT is cut
  and the game flips it, which is what `drawHoop` already did with its `d`.

  SIX BASKETBALLS, and they are ONE DRAWING. Every ball is exactly 329 px wide
  and they differ only in height -- 331, 314, 294, 264, 294, 314 -- and
  re-scaling any of them vertically onto any other lands at IoU 0.994-0.998.
  Balls 5 and 6 are in addition pixel-exact horizontal mirrors of 3 and 2.
  So the row is a SQUASH CYCLE of one ball: four distinct frames, round to
  flattest, with the last two frames being free flips. Four are cut; the flip
  is the game's to do.

⚠️ THE TWO OBJECTS DO NOT SHARE A SCALE, and that is not a violation of the
   one-scale-per-pack rule -- they are two objects posed on a page at
   presentation size, not one pack. Each is scaled by what it has to agree with
   in the world:

     THE HOOP is anchored on its RIM and scaled by RIM HEIGHT. The game's whole
     vertical geometry (shot arcs, `yEnd` on a dunk, the block reach) is built
     on RIM_Y, so the one thing the drawing may not get wrong is how far the rim
     sits above the floor. The tool therefore records, in packed pixels, the rim
     hole's centre and the floor line; the game divides RIM_Y by the gap between
     them and gets its own world-units-per-art-pixel. Nothing here needs to know
     RIM_Y, and moving RIM_Y re-scales the hoop correctly for free.

     THE BALL cannot be scaled that way -- it has no landmark the world shares --
     so the game sizes it with one knob and this tool only has to deliver the
     frames at ONE shared scale, because the frame heights ARE the squash.

⚠️ THE ANCHOR IS THE RIM HOLE, NOT THE FRAME BBOX AND NOT THE RIM'S OUTER BOX.
   The ring is drawn thicker on the backboard side (it swells into the bracket),
   so its outer box centre sits 18 px left of the hole it is drawn around. The
   ball falls through the HOLE, so the hole's centre is the point that has to
   land on `proj(h.x, RIM_Y, h.z)`.

The ground line is the lowest ink in the frame: the base coil tapers to a point
and that point is what rests on the floor.

Writes:  assets-v2/hoops-dungeon/hoops-gear.png
         assets-v2/hoops-dungeon/hoops-gear.js   (paste-ready GEAR_META)
"""
import os, sys
import numpy as np
from PIL import Image
Image.MAX_IMAGE_PIXELS = None          # the masters are ~11 MPx; Pillow balks otherwise

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC  = os.path.join(ROOT, 'assets-v2/hoops-dungeon/saborosa-basquetito-poster-02.png')
OUT_PNG = os.path.join(ROOT, 'assets-v2/hoops-dungeon/hoops-gear.png')
OUT_JS  = os.path.join(ROOT, 'assets-v2/hoops-dungeon/hoops-gear.js')

# HOW MUCH RESOLUTION TO KEEP. The game renders through setTransform(2,...) and
# draws sprites with smoothing ON, so the target is device pixels x a little
# headroom. The hoop covers ~207 device px of height, the ball ~25; both are cut
# at about 2.5x that so a later size change does not need a re-run.
HOOP_H = 520
BALL_W = 96
PAD    = 2                              # transparent gutter, so smoothing cannot sample a neighbour


def bands(profile, thr=0):
    out, s = [], None
    for i, v in enumerate(profile):
        if v > thr and s is None: s = i
        elif v <= thr and s is not None: out.append((s, i - 1)); s = None
    if s is not None: out.append((s, len(profile) - 1))
    return out


def resize_rgba(im, size):
    """Downscale WITHOUT the white halo. The master's transparent pixels are
    white underneath, so a plain resize averages that white into every edge and
    the ink comes back fringed. Premultiply, resize, then divide the colour back
    out where there is any alpha left."""
    a = np.asarray(im).astype(np.float64)
    a[..., :3] *= a[..., 3:4] / 255.0
    pm = Image.fromarray(a.round().clip(0, 255).astype(np.uint8), 'RGBA').resize(size, Image.LANCZOS)
    b = np.asarray(pm).astype(np.float64)
    al = b[..., 3:4]
    b[..., :3] = np.where(al > 0, b[..., :3] * 255.0 / np.maximum(al, 1e-6), 0)
    return Image.fromarray(b.round().clip(0, 255).astype(np.uint8), 'RGBA')


def hole_of(opaque, x_from):
    """The rim's opening: transparency that the outside cannot reach. Flood the
    frame's border through the transparent pixels; whatever transparency is left
    right of `x_from` is enclosed by the ring."""
    from collections import deque
    H, W = opaque.shape
    free, seen = ~opaque, np.zeros(opaque.shape, bool)
    dq = deque()
    for x in range(W):
        for y in (0, H - 1):
            if free[y, x] and not seen[y, x]: seen[y, x] = True; dq.append((y, x))
    for y in range(H):
        for x in (0, W - 1):
            if free[y, x] and not seen[y, x]: seen[y, x] = True; dq.append((y, x))
    while dq:
        y, x = dq.popleft()
        for dy, dx in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            ny, nx = y + dy, x + dx
            if 0 <= ny < H and 0 <= nx < W and free[ny, nx] and not seen[ny, nx]:
                seen[ny, nx] = True; dq.append((ny, nx))
    h = free & ~seen
    h[:, :x_from] = False
    return h


def main():
    if not os.path.exists(SRC): sys.exit('missing master: ' + SRC)
    master = Image.open(SRC).convert('RGBA')
    arr = np.asarray(master)
    rgb, al = arr[..., :3].astype(np.int16), arr[..., 3]
    mx, mn = rgb.max(2), rgb.min(2)
    ink = (al > 40) & ((mx < 235) | ((mx - mn) > 28))
    print('master %dx%d' % master.size)

    rows = bands(ink.sum(1))
    if len(rows) != 2: sys.exit('expected 2 row bands (balls, hoops), got %r' % (rows,))
    (by0, by1), (hy0, hy1) = rows

    # ---- the hoops --------------------------------------------------------
    hb = bands(ink[hy0:hy1 + 1].sum(0))
    if len(hb) != 2: sys.exit('expected 2 hoop units, got %r' % (hb,))
    (lx0, lx1), (rx0, rx1) = hb
    left  = arr[hy0:hy1 + 1, lx0:lx1 + 1]
    right = arr[hy0:hy1 + 1, rx0:rx1 + 1]
    if left.shape != right.shape or not np.array_equal(right, left[:, ::-1]):
        sys.exit('THE RIGHT HOOP IS NO LONGER AN EXACT MIRROR OF THE LEFT -- the game '
                 'flips one frame, so cut both or fix the master')
    print('hoop   %dx%d  (right verified as an exact mirror -- one frame cut)' % (left.shape[1], left.shape[0]))

    op = left[..., 3] > 40
    r, g, b = (left[..., i].astype(int) for i in range(3))
    slate = op & (abs(r - 56) < 34) & (abs(g - 56) < 34) & (b > r + 14) & (b < 120)

    hole = hole_of(op, int(left.shape[1] * 0.57))
    hys, hxs = np.nonzero(hole)
    if len(hxs) < 2000: sys.exit('could not find the rim opening (%d px)' % len(hxs))
    rim_cx = (hxs.min() + hxs.max()) / 2.0
    rim_cy = (hys.min() + hys.max()) / 2.0
    rim_in = hxs.max() - hxs.min() + 1          # the opening the ball drops through
    rim_ht = hys.max() - hys.min() + 1          # ...and how deep it reads, which is the
                                                # ring's foreshortening AS DRAWN. The game
                                                # hangs the net off these two, not off its
                                                # own projection, so the net cannot drift
                                                # away from the ring it is tied to.

    # THE RING'S OUTER BOX, which is what hides the net. The ink is far thicker
    # than the hole is deep (the ring reads 201 px tall around a 113 px opening),
    # and the band between the two is solid: a strand passing behind it is not
    # visible. The game needs the outer half-depth to know where that band ends.
    rim_ink = (op & (r > 140) & (r - g > 60))     # the ring's red ink
    rim_ink[:, :int(left.shape[1] * 0.57)] = False
    rys = np.nonzero(rim_ink.sum(1) > 0)[0]
    rxs = np.nonzero(rim_ink.sum(0) > 0)[0]
    rim_out = int(rys.max() - rys.min() + 1)
    # THE RING'S OUTER BOX RELATIVE TO THE ANCHOR. The game splits the ring into
    # a far half and a near half so a ball can pass THROUGH it, and the near
    # half is clipped out of the same frame -- which needs to know where the
    # ring is inside it. Relative to the hole's centre, because that is the
    # point the whole frame is positioned by.
    rim_box_raw = (int(rxs.min()) - rim_cx, int(rys.min()) - rim_cy,
                   int(rxs.max()) - rim_cx, int(rys.max()) - rim_cy)

    ground = int(np.nonzero(op.sum(1) > 0)[0].max())

    # the vertical shaft only: below the cross arm, above the base coil
    lo, hi = int(ground * 0.57), int(ground * 0.78)
    pc = np.nonzero(slate[lo:hi].sum(0) > 100)[0]
    pole_cx = (pc.min() + pc.max()) / 2.0 if len(pc) else rim_cx

    # ---- the balls --------------------------------------------------------
    bb = bands(ink[by0:by1 + 1].sum(0))
    if len(bb) != 6: sys.exit('expected 6 balls, got %d' % len(bb))
    balls = []
    for (x0, x1) in bb:
        sub = ink[by0:by1 + 1, x0:x1 + 1]
        rr = bands(sub.sum(1))
        balls.append((x0, by0 + rr[0][0], x1, by0 + rr[-1][1]))
    widths = {x1 - x0 + 1 for x0, _, x1, _ in balls}
    if len(widths) != 1:
        sys.exit('the balls no longer share one width (%r) -- they are meant to be '
                 'one drawing squashed, so re-read the sheet before cutting' % (widths,))
    heights = [y1 - y0 + 1 for _, y0, _, y1 in balls]
    # keep the distinct heights in drawn order; 5 and 6 are flips of 3 and 2
    keep, seen_h = [], set()
    for i, h in enumerate(heights):
        if h in seen_h: continue
        seen_h.add(h); keep.append(i)
    print('balls  w=%d  heights=%r  -> cutting %d distinct frames %r'
          % (widths.pop(), heights, len(keep), keep))

    # ---- pack -------------------------------------------------------------
    hs = HOOP_H / left.shape[0]
    hw, hh = max(1, round(left.shape[1] * hs)), HOOP_H
    hoop_im = resize_rgba(Image.fromarray(left), (hw, hh))

    bs = BALL_W / (balls[0][2] - balls[0][0] + 1)
    ball_ims, ball_src = [], []
    for i in keep:
        x0, y0, x1, y1 = balls[i]
        w, h = round((x1 - x0 + 1) * bs), round((y1 - y0 + 1) * bs)
        ball_ims.append(resize_rgba(Image.fromarray(arr[y0:y1 + 1, x0:x1 + 1]), (w, h)))
        ball_src.append((x1 - x0 + 1, y1 - y0 + 1))

    row2_h = max(im.size[1] for im in ball_ims)
    W = max(hw, sum(im.size[0] + PAD for im in ball_ims)) + PAD
    H = hh + PAD * 2 + row2_h + PAD
    sheet = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    sheet.paste(hoop_im, (PAD, PAD), hoop_im)
    meta_hoop = [PAD, PAD, hw, hh, round(rim_cx * hs, 1), round(rim_cy * hs, 1)]
    bx = PAD
    by = hh + PAD * 3
    meta_ball = []
    for im in ball_ims:
        sheet.paste(im, (bx, by), im)
        # the ball is anchored on its own centre: the squash is symmetric about it
        meta_ball.append([bx, by, im.size[0], im.size[1],
                          round(im.size[0] / 2, 1), round(im.size[1] / 2, 1)])
        bx += im.size[0] + PAD
    sheet.save(OUT_PNG)
    print('wrote %s  %dx%d  %.1f KB' % (OUT_PNG, W, H, os.path.getsize(OUT_PNG) / 1024))

    g_y   = round(ground * hs, 1)
    p_x   = round(pole_cx * hs, 1)
    rim_w = round(rim_in * hs, 1)
    rim_h = round(rim_ht * hs, 1)
    rim_o = round(rim_out * hs, 1)
    rim_box = [round(float(v) * hs, 1) for v in rim_box_raw]
    drop  = round(g_y - meta_hoop[5], 1)
    js = (
      "// generated by tools/build-hoops-gear.py -- do not hand-edit\n"
      "// [sx,sy,w,h,ax,ay]; the anchor is the RIM HOLE's centre on the hoop and\n"
      "// the ball's own centre on a ball.\n"
      "const GEAR_META=%s;\n" % _fmt({'hoop': meta_hoop, 'ball': meta_ball}) +
      "// floor line and pole centre, in the hoop frame's own pixels. The game turns\n"
      "// GEAR_DROP into world units by dividing RIM_Y by it, which is the hoop's\n"
      "// whole scale: the rim is drawn this far above the floor it stands on.\n"
      "const GEAR_DROP=%s, GEAR_POLE_X=%s;\n" % (drop, p_x) +
      "// the ring's opening in the same pixels, across and deep. The net is tied to\n"
      "// these: a net drawn from the game's own projection instead would sit at a\n"
      "// slightly different squash than the ring the artist drew, and show it.\n"
      "// ...and the whole ring's depth including its ink, which is what the net\n"
      "// hides behind: nothing between the hole and this is see-through.\n"
      "const GEAR_RIM_W=%s, GEAR_RIM_H=%s, GEAR_RIM_OH=%s;\n" % (rim_w, rim_h, rim_o) +
      "// the ring's outer box [x0,y0,x1,y1] in frame px, measured FROM THE ANCHOR.\n"
      "// The game clips the near half out of this to draw it after the ball.\n"
      "const GEAR_RIM_BOX=%s;\n" % (rim_box,) +

      "// ball frames: roundest first, flattest last -- the squash, as drawn.\n"
    )
    open(OUT_JS, 'w').write(js)
    print('wrote', OUT_JS)
    print('  rim hole centre in frame px: (%.1f, %.1f)' % (meta_hoop[4], meta_hoop[5]))
    print('  floor %.1f px below it, pole centre at x=%.1f, opening %.1f x %.1f px' % (drop, p_x, rim_w, rim_h))
    print('  => at RIM_Y=100 the hoop is %.1f world units tall and the opening is %.1f wide'
          % (hh / drop * 100, rim_w / drop * 100))


def _fmt(d):
    parts = []
    for k, v in d.items():
        if isinstance(v[0], list):
            parts.append('"%s":[%s]' % (k, ','.join('[' + ','.join(str(n) for n in f) + ']' for f in v)))
        else:
            parts.append('"%s":[%s]' % (k, ','.join(str(n) for n in v)))
    return '{' + ','.join(parts) + '}'


if __name__ == '__main__':
    main()
