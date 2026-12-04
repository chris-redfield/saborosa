#!/usr/bin/env python3
"""
LOSSLESSLY re-encode a flat-colour master as a palette PNG. No pixel changes,
no downscale: the file gets smaller because it stops being stored the expensive
way, not because anything was thrown away.

⚠️ THIS IS NOT shrink-master.py AND DOES NOT REPLACE IT. That one crops and
DOWNSCALES, which is the right answer for a photograph or for a sheet whose
frames are never drawn near full size. This one is for art that is flat: drawn
in a handful of solid colours with hard edges, where there is nothing to lose
in the first place. Reach for that one when the master has more pixels than the
game can use, and this one when it has more BYTES than its pixels need.

WHY THE WIN IS SO LARGE. The basquetito sheets arrived as 8-bit RGBA -- four
bytes a pixel for images that contain four to twenty-four distinct colours. The
whole of `texto-02` is #F1CC1F, #000000, that same black at a=233, and nothing
(a=0). Stored as a palette with 2-bit indices that is sixteen times less data
before a single byte of deflate, and deflate then has a far easier job because
neighbouring pixels are equal integers rather than four correlated channels.

  python3 tools/repack-flat-master.py assets-v2/hoops-dungeon/*.png
  python3 tools/repack-flat-master.py <file> --dry-run      # measure, write nothing

⚠️ IT REFUSES RATHER THAN DEGRADES. Over 256 distinct RGBA values there is no
lossless palette, and the tool says so and skips the file instead of quantising
it -- quantising is a different decision and it is the user's, not this tool's.
A photograph or an anti-aliased render will hit that and should go through
shrink-master.py instead.

⚠️ EVERY WRITE IS VERIFIED BEFORE IT REPLACES ANYTHING. The repacked file is
decoded back to RGBA and compared against the original array; one differing
pixel and the file is left alone. The original is only unlinked after that
comparison passes, so a bug here costs a temp file and not a master.

ALPHA IS PART OF THE PALETTE, not a separate mask. These sheets carry ink at
a=233 as well as solid ink, so a single transparent index would not do: the
palette is built over RGBA tuples and the alphas go out as a tRNS array. The
palette is ordered so every non-opaque entry comes first, which lets tRNS stop
at the last one instead of carrying a run of 255s.
"""
import argparse, os, subprocess, sys, tempfile
import numpy as np
from PIL import Image
Image.MAX_IMAGE_PIXELS = None


def repack(path, dry_run=False, zopfli=True, quiet=False):
    before = os.path.getsize(path)
    src = Image.open(path)
    rgba = np.asarray(src.convert('RGBA'))
    h, w = rgba.shape[:2]
    flat = rgba.reshape(-1, 4)

    # one integer per pixel, so "distinct colour" is a plain np.unique
    packed = (flat[:, 0].astype(np.uint32) << 24 | flat[:, 1].astype(np.uint32) << 16 |
              flat[:, 2].astype(np.uint32) << 8 | flat[:, 3].astype(np.uint32))
    vals = np.unique(packed)
    if len(vals) > 256:
        print('%-34s SKIPPED: %d distinct RGBA values, no lossless palette exists'
              % (os.path.basename(path), len(vals)))
        return False

    cols = np.stack([(vals >> 24) & 255, (vals >> 16) & 255,
                     (vals >> 8) & 255, vals & 255], 1).astype(np.uint8)
    # `vals` is sorted, so this is each pixel's index into it
    pos = np.searchsorted(vals, packed)
    # non-opaque first, so the tRNS array can stop early. Reordering the palette
    # means remapping every pixel through the INVERSE permutation -- `order` says
    # where each new slot reads from, and the pixels need the other direction.
    order = np.argsort(cols[:, 3] == 255, kind='stable')
    inv = np.empty(len(order), np.int64); inv[order] = np.arange(len(order))
    cols = cols[order]
    idx = inv[pos].astype(np.uint8).reshape(h, w)

    n = len(cols)
    bits = 1 if n <= 2 else 2 if n <= 4 else 4 if n <= 16 else 8
    out = Image.frombytes('P', (w, h), idx.tobytes())
    pal = np.zeros((256, 3), np.uint8); pal[:n] = cols[:, :3]
    out.putpalette(pal.tobytes())
    alphas = cols[:, 3]
    keep = int(np.nonzero(alphas != 255)[0].max()) + 1 if (alphas != 255).any() else 0

    tmp = tempfile.mktemp(suffix='.png', dir=os.path.dirname(os.path.abspath(path)))
    kw = dict(optimize=True, bits=bits)
    if keep: kw['transparency'] = bytes(alphas[:keep].tolist())
    out.save(tmp, 'PNG', **kw)

    if zopfli:
        z = tmp + '.z.png'
        try:
            subprocess.run(['zopflipng', '-y', '--filters=p', tmp, z],
                           check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            if os.path.getsize(z) < os.path.getsize(tmp):
                os.replace(z, tmp)
            elif os.path.exists(z): os.unlink(z)
        except (FileNotFoundError, subprocess.CalledProcessError):
            if os.path.exists(z): os.unlink(z)

    # ⚠️ the gate: identical pixels or the master is not touched
    check = np.asarray(Image.open(tmp).convert('RGBA'))
    if check.shape != rgba.shape or not np.array_equal(check, rgba):
        os.unlink(tmp)
        print('%-34s FAILED verification -- left untouched' % os.path.basename(path))
        return False

    after = os.path.getsize(tmp)
    if dry_run:
        os.unlink(tmp)
    else:
        os.replace(tmp, path)
    if not quiet:
        print('%-34s %4d colours, %d-bit  %7.1f MB -> %6.2f MB  (%.1fx)%s'
              % (os.path.basename(path), n, bits, before / 1048576, after / 1048576,
                 before / max(after, 1), '   [dry run]' if dry_run else ''))
    return True


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('paths', nargs='+')
    ap.add_argument('--dry-run', action='store_true', help='measure and write nothing')
    ap.add_argument('--no-zopfli', action='store_true', help='skip the slow second pass')
    a = ap.parse_args()
    tot_b = tot_a = 0
    for p in a.paths:
        if not os.path.exists(p): print('missing:', p); continue
        b = os.path.getsize(p)
        if repack(p, a.dry_run, not a.no_zopfli):
            tot_b += b; tot_a += os.path.getsize(p)
    if tot_b and not a.dry_run:
        print('TOTAL  %.1f MB -> %.1f MB  (%.1fx, %.1f MB saved)'
              % (tot_b / 1048576, tot_a / 1048576, tot_b / max(tot_a, 1), (tot_b - tot_a) / 1048576))


if __name__ == '__main__':
    main()
