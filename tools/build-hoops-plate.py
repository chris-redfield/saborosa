#!/usr/bin/env python3
"""Cut the hoops court's backdrop out of the desert plate, and MEASURE ITS PAN.

The basketball game (hoops-dungeon/index.html) does what the beat 'em up does:
the mp4 IS the backdrop, drawn stationary filling the canvas and scrubbed by
camera position. Walking the ball right winds the shot forward; carrying it
back winds it back. See beatemup-dungeon/src/backdrop.js `_drawVideo` for the
drive this game's `drawPlate` is a port of.

Two things make this tool different from tools/build-desert-plate.py, and both
come from the same fact: THIS GAME'S CAMERA IS BOUNDED. A beat 'em up walks
forward through a level and the plate is paced against that walk in px/second.
A court is 496 camera px wide and the camera sweeps back and forth across it
forever, so the whole shot has to fit inside one sweep, and every part of the
sweep has to be worth the same amount of pan.

1. ⚠️ THE STATIC HEAD IS THE BUG THIS TOOL EXISTS TO KILL. The first cut of
   this backdrop was "the first 5 s of desert-plate.mp4", and the shot does not
   start panning at 0 s -- measured here, frames 0..14 are DEAD STILL and
   15..26 are the camera accelerating:

       step (src px/frame), frames 0..33
       0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 1 1 2 2 3 3 3 4 4 4 5 6 6 6 6 6 6 6 6

   Map camera position linearly onto that and the first 11% of the court is a
   backdrop PINNED TO A SINGLE FRAME: the player runs and the desert does not
   move, then it lurches into motion. There is a matching dead tail (the shot
   decelerates from frame 747 and stops at 756), so the far end of the court
   would stick too. The window below is chosen to sit entirely inside the
   steady middle, and `check_window` FAILS THE BUILD if it does not -- the
   whole point is that this cannot be reintroduced by nudging a frame number.

2. THE PAN IS NOT UNIFORM EVEN INSIDE THE STEADY STRETCH -- it runs 3 to 6 px
   a frame. A beat 'em up can absorb that: it paces the plate in px/second and
   a little drift just means the shot is briefly a few px ahead. A bounded
   sweep cannot, because the error never gets a chance to wash out -- the same
   stretch of court always lands on the same wrong part of the shot, so one end
   of the floor reads slow and the other fast.

   SO THE SYNC HERE IS A CURVE, NOT A NUMBER. This tool measures cumulative pan
   per frame on the OUTPUT file and emits PLATE_LUT: the time at which the shot
   has panned each 1/128th of its total travel. The game inverts the camera
   through that table, so equal camera travel buys equal pan ANYWHERE on the
   court. `worldPxPerSecond` is the beat 'em up's one-number version of exactly
   this, and it works there because that shot is paced against an open-ended
   walk rather than squeezed into a fixed sweep.

   This is why the video is NOT re-timed to a uniform pan: re-timing means
   resampling frames, which either repeats them (a visible hitch) or drops
   them. Measuring instead leaves the footage exactly as shot and puts the
   correction in a lookup table that costs 129 integers.

⚠️ A STITCHED PANORAMA IS NOT AN OPTION HERE AND MUST NOT BE PROPOSED. It is
cheaper on paper -- one static texture, no per-frame blit, no seeking at all --
and it was built, tried and REJECTED on the beat 'em up's street
(tools/build-plate-panorama.py, and the ruling in
beatemup-dungeon/src/config-notes.md N0037). Flattening the shot bakes the
grain into the strip so it slides instead of shimmering, and the plate stops
reading as footage. The plate is the moving footage; that is the point of it.

⚠️ ALL-INTRA IS A TRAP HERE, AND THE FIRST CUT OF THIS TOOL FELL IN IT. The
reasoning looked airtight: this camera reverses on every change of possession, a
reverse is a SEEK because no browser implements a negative playbackRate, and a
seek decodes from the previous keyframe -- so one keyframe per frame makes that
decode exactly one frame. All true, and all beside the point, because all-intra
turned out to be both BIGGER and BLURRIER than a short GOP. Measured by SSIM
against a lossless cut of the same source window, 130 frames at native 848x478:

      GOP 1   crf 22   6197 KB   SSIM 0.944
      GOP 1   crf 26   3880 KB   SSIM 0.884
      GOP 3   crf 22   5340 KB   SSIM 0.981
      GOP 4   crf 20   5167 KB   SSIM 0.988
      GOP 6   crf 20   4271 KB   SSIM 0.984     <- chosen
      GOP 6   crf 18   5165 KB   SSIM 0.988
      GOP 12  crf 22   2665 KB   SSIM 0.983

   At a fixed CRF, x264 gives every I-frame the same quantizer and an all-intra
   file has nothing else -- while a short GOP spends almost nothing on the P
   frames of a slow pan and buys fidelity with the savings. So GOP 1 pays twice:
   more bytes AND a worse picture. GOP 6 is the compromise taken: 0.984 against
   the source, and a backward step decodes at most six frames -- half the budget
   the beat 'em up's own reversing street plate ships with (GOP 12).

   ⚠️ READ THAT SSIM AGAINST THE SOURCE, NOT AGAINST A MASTER. The 1920x1080
   master this shot came from is GONE from the repo; desert-plate.mp4 (crf 32) is
   all there is, so this tool is a SECOND generation by necessity and 0.984 means
   "adds almost nothing to what the beat 'em up already ships", not "0.984 of the
   camera original".

NATIVE RESOLUTION, NOT THE CANVAS SIZE. An earlier cut scaled to 800x450 to sit
1:1 on hoops-dungeon's 800x450 backing store, which threw away 11% of the width
before the browser ever saw it. The plate is no longer drawn through the game
canvas at all -- it is a <video> element behind it, scaled by the compositor --
so the right size is the source's own 848x478 and the display scale is the
browser's problem. See the VIDEO STAGE comment in hoops-dungeon/index.html.

Output:
  assets-v2/hoops-dungeon/hoops-plate.mp4   848x478, GOP 6, crf 20, ~4.3 MB
  ...and PLATE_PAN + PLATE_LUT printed for pasting into hoops-dungeon/index.html
"""
import glob
import os
import subprocess
import tempfile

import io
import json
import re
import sys

import numpy as np
from PIL import Image

OUT_FMT = 'assets-v2/hoops-dungeon/hoops-plate%d.mp4'
RAW_FMT = 'assets-v2/hoops-dungeon/hoops-plate%d-raw.mp4'
JS_OUT = 'assets-v2/hoops-dungeon/hoops-plates.js'

# ⚠️ EVERY PLATE GOES THROUGH THIS SAME PIPELINE, and the reason there is a table
# rather than a second tool is that each stage needs its OWN measured LUT. The
# clips differ in length, in frame rate and in how fast the shot travels, so a
# LUT built for one plate drives another at the wrong speed. There is no shared
# "px per second" to lean on -- see the module docstring.
#
# ⚠️ PLATES 2-4 ARRIVED AS RAW EXPORTS AND ALL THREE HAD A DEAD HEAD -- the exact
# fault this tool was written to catch. Measured on arrival (2026-12-03):
#
#   plate2  220 frames, pan +531 px, 55 stalled frames from 0
#   plate3  219 frames, pan +425 px, 44 stalled from 0, and 2 BACKWARD steps at
#           196-197 (the shot settling at the end)
#   plate4  202 frames, pan +572 px, 44 stalled from 0
#
# They also shipped with ONE keyframe each and `moov` at the END of the file,
# which is unseekable over http (see the faststart note below). So they are
# sources, not plates, however they are named.
#
# `window` is inclusive, in SOURCE frame numbers, and for 2-4 it is the longest
# run the shot travels at >= 2 px/frame, found by search rather than by eye.
# `src` is resolved against RAW_FMT when it is None: the raw file the user
# dropped in is MOVED to `-raw` on first run and read from there afterwards, so
# re-running is idempotent and nothing the user supplied is overwritten.
PLATES = [
    {'n': 1, 'src': 'assets-v2/beatemup-dungeon/desert-plate.mp4',
     'window': (41, 170)},
    {'n': 2, 'src': None, 'window': (41, 201)},
    {'n': 3, 'src': None, 'window': (16, 190)},
    {'n': 4, 'src': None, 'window': (25, 182)},
]

# PLATE 1's window, kept here with its reasoning; the table above carries it.
# In SOURCE frame numbers, inclusive. Picked by searching the steady
# region for the stretch with the smallest step deviation (std 0.77 px/frame
# here, against 3..9 across the whole shot). It clears the dead head (0..14) and
# the acceleration ramp (15..26) with room to spare, and ends far from the
# deceleration at 747.
#
# IT IS LONGER THAN PARALLAX 0.40 NEEDS, ON PURPOSE -- it carries 550 px of pan
# against the 397 that parallax asks for. PLATE_PARALLAX is a taste knob and the
# game clamps it to the pan the clip actually holds, so the extra 39% is the room
# to turn it up to ~0.55 without re-running this tool. It costs ~500 KB of the
# file; shorten the window if that matters more than the knob.
# (the numbers live in PLATES; this line is the record of where they came from)

W, H = 848, 478       # every plate's own size; nothing is resampled here
# ⚠️ LOWERING THIS DOES NOT FIX A PAN TO THE LEFT. It is the obvious lever and
# it was measured and REJECTED on 2026-12-03, so do not spend the file size again.
#
# The reasoning that looked sound: a video cannot play backwards, so going left is
# one SEEK per tick, and a seek decodes from the previous keyframe -- KEYINT frames
# back. Halve KEYINT, halve the work. The beat 'em up's one reversing room does
# ship GOP 3 for exactly this reason.
#
# What a sustained left sweep in the real game actually measured (2 runs each,
# % = share of ticks where the DISPLAYED picture did not change):
#
#   KEYINT 6  (4.17 MB)   seeking 80-82%   frozen 52%   pan served 552-576px
#   KEYINT 3  (6.19 MB)   seeking    86%   frozen 53%   pan served 580-588px
#   KEYINT 2  (8.25 MB)   seeking    86%   frozen 54%   pan served 556-568px
#   KEYINT 1  (7.36 MB)   seeking    48%   frozen 46%   pan served 556-564px
#
# 3 and 2 are no better than 6 -- slightly worse. All-intra does halve the time
# spent mid-seek, but still leaves 46% of ticks unchanged and costs +3.2 MB (+76%).
# So the cost is the SEEK PIPELINE, not the decode distance, and GOP cannot buy it.
#
# ⚠️ AND READ THE "frozen" FIGURE AGAINST ITS FLOOR BEFORE CALLING IT A FAULT.
# The clip is 130 frames over 4.346s = 29.9 fps. A 60 fps game sampling a 30 fps
# source sees an unchanged picture on half its ticks BY CONSTRUCTION. At this sweep
# speed (1.67x) the floor is ~17% frozen; forward achieves 22%, reverse 48%. So
# reverse runs at about 62% of forward's cadence -- slower, not broken, and the
# TOTAL pan served is the same in both directions.
# Overridable from the environment so a ladder can be rebuilt without editing this.
KEYINT = int(os.environ.get('HOOPS_KEYINT', '6'))
CRF = 20
PRESET = 'slow'

# The game's camera, from hoops-dungeon/index.html. Used only to REPORT whether
# the window carries enough pan for the parallax the game asks for -- the game
# clamps to whatever the clip actually has, so a short window degrades to a
# weaker parallax rather than to a stuck backdrop.
CAM_SPAN = 718 - 222  # cam.x is clamped to this range
GAME_W = 400          # the logical width the backdrop's pan is expressed in
PARALLAX = 0.55       # hoops-dungeon PLATE_PARALLAX; a taste knob, see below

LUT_N = 128           # intervals in the emitted table (129 entries)

# ⚠️ NOT WHICHEVER ffmpeg IS FIRST ON PATH. A conda ffmpeg shadows the system one
# in this project's shells and is built without the encoders wanted here.
FFMPEG = '/usr/bin/ffmpeg' if os.path.exists('/usr/bin/ffmpeg') else 'ffmpeg'
FFPROBE = '/usr/bin/ffprobe' if os.path.exists('/usr/bin/ffprobe') else 'ffprobe'


def probe(path, entries):
    out = subprocess.run(
        [FFPROBE, '-v', 'error', '-show_entries', entries, '-of', 'csv=p=0',
         path], capture_output=True, text=True, check=True).stdout.strip()
    return out.splitlines()


def duration(path):
    return float(probe(path, 'format=duration')[0])


def pan(path, w=None):
    """Cumulative rightward pan per frame, in the file's own px, by phase
    correlation. Same method as tools/build-desert-plate.py."""
    with tempfile.TemporaryDirectory() as tmp:
        vf = ['-vf', f'scale={w}:-1'] if w else []
        subprocess.run([FFMPEG, '-v', 'error', '-i', path, *vf,
                        os.path.join(tmp, 'f%05d.png'), '-y'], check=True)
        files = sorted(glob.glob(os.path.join(tmp, 'f*.png')))
        if not files:
            raise SystemExit(f'no frames extracted from {path}')

        def gray(p):
            return np.array(Image.open(p).convert('L'), dtype=float)

        prev, cum, off = gray(files[0]), 0.0, [0.0]
        for p in files[1:]:
            cur = gray(p)
            a, b = np.fft.fft2(prev), np.fft.fft2(cur)
            r = a * np.conj(b)
            r /= np.abs(r) + 1e-9
            c = np.fft.ifft2(r).real
            _, ix = np.unravel_index(np.argmax(c), c.shape)
            if ix > c.shape[1] // 2:
                ix -= c.shape[1]
            cum += ix
            off.append(cum)
            prev = cur
    return np.array(off)


def check_window(off, FRAME_A, FRAME_B):
    """⚠️ THE GUARD THAT KEEPS THE STATIC HEAD OUT. The window must contain no
    frame where the shot has effectively stopped -- that is the whole bug. A
    stalled frame inside the window means some stretch of the court maps onto
    no pan at all, which is what the first version of this backdrop did."""
    step = np.diff(off)
    win = step[FRAME_A:FRAME_B]
    stalled = np.nonzero(win < 2)[0]
    print(f'window frames {FRAME_A}..{FRAME_B}: step min {win.min():.0f}, '
          f'max {win.max():.0f}, mean {win.mean():.2f}, std {win.std():.2f}')
    if len(stalled):
        bad = (stalled + FRAME_A)[:12]
        raise SystemExit(
            f'⚠️ the window contains {len(stalled)} stalled frame(s) '
            f'(step < 2 px) at source frames {bad.tolist()}. That is the '
            f'static-backdrop bug -- move FRAME_A/FRAME_B into the steady '
            f'middle of the shot.')


def resolve_src(e):
    """Where this plate's SOURCE is, moving a raw drop-in out of the way once.

    ⚠️ THE OUTPUT AND THE DROP-IN SHARE A NAME. Plates 2-4 were handed over as
    `hoops-plateN.mp4` -- the name the GAME loads -- but they are raw exports.
    Encoding over them in place would destroy the only copy of the source, and
    re-running would then re-cut an already-cut file with a window meant for the
    original. So the raw is moved to `-raw` the first time and read from there
    forever after. Idempotent, and nothing handed over is lost.
    """
    if e['src']:
        return e['src']
    raw, out = RAW_FMT % e['n'], OUT_FMT % e['n']
    if os.path.exists(raw):
        return raw
    if not os.path.exists(out):
        raise SystemExit(f'missing both {raw} and {out}')
    print(f'  moving the raw drop-in aside: {out} -> {raw}')
    os.rename(out, raw)
    return raw


def build(e):
    SRC, OUT = resolve_src(e), OUT_FMT % e['n']
    FRAME_A, FRAME_B = e['window']
    if not os.path.exists(SRC):
        raise SystemExit(f'missing {SRC}')
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    # probe() returns one LINE per stream, and csv puts both fields on it
    sw, sh = (int(v) for v in probe(SRC, 'stream=width,height')[0].split(','))
    if (sw, sh) != (W, H):
        raise SystemExit(f'{SRC} is {sw}x{sh}, not {W}x{H}: nothing here '
                         f'resamples, so the plates would not share a framing')

    print(f'measuring {SRC} ...')
    src_off = pan(SRC)
    src_step = np.diff(src_off)
    head = int(np.argmax(src_step >= 2))
    print(f'  {len(src_off)} frames, total pan {src_off[-1]:.0f} px')
    print(f'  ⚠️ dead head: frames 0..{head - 1} move < 2 px/frame '
          f'(this is what broke the first cut)')
    check_window(src_off, FRAME_A, FRAME_B)

    fps_num, fps_den = probe(SRC, 'stream=r_frame_rate')[0].split('/')
    fps = float(fps_num) / float(fps_den)

    subprocess.run(
        [FFMPEG, '-v', 'error', '-i', SRC, '-an',
         # NO scale filter: the window is taken at the source's native size.
         '-vf', f"select='between(n\\,{FRAME_A}\\,{FRAME_B})',"
                f'setpts=N/{fps}/TB',
         '-vsync', 'cfr', '-r', str(fps),
         '-c:v', 'libx264', '-crf', str(CRF), '-preset', PRESET,
         # ⚠️ `-sc_threshold 0` MATTERS. Left on, x264 also places keyframes on
         # scene cuts, so on filmed footage the spacing becomes whatever the shot
         # happens to do -- and the guarantee this file exists to make is a
         # CEILING on how far a backward seek has to decode.
         '-g', str(KEYINT), '-keyint_min', str(KEYINT), '-sc_threshold', '0',
         # ⚠️ FASTSTART IS NOT OPTIONAL FOR THIS PLATE, and leaving it off cost a
         # round of debugging that looked like a logic bug. Without it ffmpeg
         # writes the `moov` index AFTER the `mdat` payload, so a browser cannot
         # know where any frame is until it has the whole file -- and until then
         # `video.seekable` is EMPTY. Every seek then silently lands at 0: the
         # drive computes a correct target, writes currentTime, and the element
         # reports 0 back, so the backdrop pins to the first frame and never
         # moves. The beat 'em up's own plates ship moov-last and get away with
         # it because they are played forward far more than they are seeked;
         # this one is seeked on every change of possession.
         '-movflags', '+faststart',
         '-pix_fmt', 'yuv420p', OUT, '-y'], check=True)

    with open(OUT, 'rb') as fh:
        head = fh.read(64)
    if b'moov' not in head:
        raise SystemExit('⚠️ moov is not at the front: the plate will not be '
                         'seekable over http. Is -movflags +faststart set?')

    print(f'measuring {OUT} ...')
    out_off = pan(OUT)
    out_dur = duration(OUT)
    n = len(out_off)
    total = out_off[-1]
    if total <= 0:
        raise SystemExit('the output does not pan at all -- check the window')

    # ⚠️ FORCED MONOTONIC. A couple of frames can measure a px backwards (camera
    # shake, not travel). The table is INVERTED below, and a non-monotonic curve
    # inverts to a backdrop that jerks the wrong way for one frame.
    out_off = np.maximum.accumulate(out_off)
    total = out_off[-1]

    # Frame k sits at time k/fps in a CFR file. Invert: for each 1/LUT_N of the
    # total pan, the time at which the shot has travelled that far.
    times = np.arange(n) / fps
    want = np.linspace(0, total, LUT_N + 1)
    lut = np.interp(want, out_off, times)
    lut_ms = [int(round(v * 1000)) for v in lut]

    need = PARALLAX * CAM_SPAN * W / GAME_W
    print(f'  {n} frames, {out_dur:.3f}s, pan {total:.0f} px of the {W}-wide '
          f'picture')
    print(f'  parallax {PARALLAX} over a {CAM_SPAN}px camera sweep wants '
          f'{need:.0f} px of pan')
    if total < need * 0.98:
        print(f'  ⚠️ the window is SHORT: the game will clamp to '
              f'{total / (CAM_SPAN * W / GAME_W):.3f} parallax. Widen '
              f'FRAME_A/FRAME_B or lower PLATE_PARALLAX.')
    else:
        print(f'  ok: {total / need * 100:.0f}% of what parallax '
              f'{PARALLAX} needs')

    mb = os.path.getsize(OUT) / 1048576
    print(f'\n{OUT}  {out_dur:.3f}s at {W}x{H}, crf {CRF}, keyframe every '
          f'{KEYINT}, {mb:.2f} MB')

    return {'n': e['n'], 'pan': round(total * GAME_W / W, 1), 'lut': lut_ms,
            'seconds': round(out_dur, 3), 'mb': round(mb, 2)}


def main():
    want = [int(a) for a in sys.argv[1:] if a.isdigit()]
    todo = [e for e in PLATES if not want or e['n'] in want]
    built = {}
    # Anything not rebuilt this run keeps the numbers already in the generated
    # file, so building one plate does not blank the other three.
    if os.path.exists(JS_OUT):
        prev = io.open(JS_OUT, encoding='utf-8').read()
        m = re.search(r'const PLATE_BUILD=(\{.*?\});', prev, re.S)
        if m:
            built = {int(k): v for k, v in json.loads(m.group(1)).items()}
    for e in todo:
        print(f'\n===== plate {e["n"]} =====')
        r = build(e)
        built[e['n']] = r

    ns = sorted(built)
    if ns != [p['n'] for p in PLATES]:
        print(f'\n⚠️ only plates {ns} have been built; the game expects '
              f'{[p["n"] for p in PLATES]}. Run with no arguments to do them all.')
    with io.open(JS_OUT, 'w', encoding='utf-8') as fh:
        fh.write('// generated by tools/build-hoops-plate.py -- do not hand-edit\n')
        fh.write('// one entry per stage; a LUT is NOT transferable between clips\n')
        fh.write('const PLATE_SRC=[' + ','.join(
            "'../assets-v2/hoops-dungeon/hoops-plate%d.mp4'" % n for n in ns) + '];\n')
        fh.write('const PLATE_PAN=[' + ','.join(
            str(built[n]['pan']) for n in ns) + '];\n')
        fh.write('const PLATE_LUT=[' + ','.join(
            '[' + ','.join(str(v) for v in built[n]['lut']) + ']' for n in ns) + '];\n')
        fh.write('const PLATE_BUILD=' + json.dumps(built, separators=(',', ':')) + ';\n')
    print(f'\nwrote {JS_OUT}')
    for n in ns:
        b = built[n]
        print(f'  plate{n}  pan {b["pan"]:6.1f} game px   {b["seconds"]:.3f}s '
              f'  {b["mb"]:.2f} MB')


if __name__ == '__main__':
    main()
