#!/usr/bin/env python3
"""
Brings the ESPETOS -- ESPETO and CHARUTOBI, the two hedgehogs -- into
hoops-dungeon by REUSING the beat 'em up's existing cut, untouched.

⚠️ THIS TOOL CUTS NOTHING AND WRITES NO IMAGE, and that is the point. Both
characters were already cut out of their 6974x8557 masters by
tools/build-beat-enemy-defs.py, which is where the hard-won numbers live
(`bodyMinRun` 80 for both, because a ball of spikes hangs its lowest spine 39px
BELOW its feet and the shared 6 put the ground line on a spike tip). Re-cutting
here would fork those numbers and the two games would drift apart. hoops loads
`espeto-beat-game.png` and `charutobi-beat-game.png` as they are.

THE FORMATS ALREADY AGREE. A beat 'em up ragged frame is
{x, y, w, h, ax, ay, bh} and a hoops frame is [sx, sy, w, h, ax, ay] -- the same
six numbers, the same meaning, anchor included. So this is a field reorder.

WHAT IT DOES DECIDE is `p.h`, and the choice matters:

  ⚠️ p.h COMES FROM `bodyH`, NOT THE FRAME HEIGHT. This is the OPPOSITE of the
  FRUTAS, and the difference is real rather than a style preference. A fruit's
  leaves are the top of its silhouette, so its frame height IS its height. A
  hedgehog's spikes radiate in every direction -- the topmost spike is not a
  head, and the lowest hangs under the feet. The beat 'em up already answered
  this by sizing on `bodyH`, and the anchors in these very defs were measured
  against the body for the same reason. Taking the frame instead would make
  ESPETO 82 world units tall against a coconut's 50, sized by his hair.

Writes: assets-v2/hoops-dungeon/hoops-espetos.js  (paste-ready ESP_META)
"""
import io, json, os, re, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(ROOT, 'assets-v2', 'beatemup-dungeon')
OUT = os.path.join(ROOT, 'assets-v2', 'hoops-dungeon', 'hoops-espetos.js')
SPR_UNIT = 0.48        # must match the game's own constant

# name in hoops -> the beat 'em up defs it reuses
PACKS = [('espeto', 'espeto-beat'), ('charutobi', 'charutobi-beat')]

# ⚠️ WHERE EACH DEATH ROW STOPS BEING A BODY AND BECOMES A BURST. These are the
# `centreFrom` values out of tools/build-beat-enemy-defs.py: from this POSITION in
# the `death` animation onward, the frames are an explosion and their anchor is
# the frame's own CENTRE, not the ground. A burst has no feet.
#
# ⚠️ DRAWING ONE OF THOSE ON A GROUND ANCHOR IS WRONG TWICE -- wrong picture and
# wrong position -- and it is an easy mistake to make from a contact sheet,
# because the frame just before the burst is the SWELL (he puffs into a ball of
# spikes) and looks like a usable pose. It happened on the first pass here:
# CHARUTOBI's shove was set to f20, one past his swell at f19, so his shove was
# literally his own death explosion. Hence the check below.
CENTRE_FROM = {'espeto-beat': 6, 'charutobi-beat': 7}

# ⚠️ THE ESPETOS ARE SCALED DOWN TO THE COCONUTS, ON THE USER'S INSTRUCTION. Left
# at the art's own size they stand 66 and 61 world units against a coconut's 50,
# and the user called the team too big.
#
# ⚠️ ONE FACTOR FOR BOTH PACKS, NOT ONE EACH. Normalising each hedgehog to 105
# separately would ALSO erase the 7% that ESPETO is genuinely drawn taller than
# CHARUTOBI -- that difference is in the art and is not an error. Anchoring the
# single factor on ESPETO puts him exactly on the coconut and leaves CHARUTOBI a
# little shorter, which is what the drawings say.
# ⚠️ 0.85 OF THE COCONUT SINCE 2026-12-05, asked for as "make the team 15%
# smaller". It is written as the coconut's 105 TIMES the factor, not as the
# number 89.25, so that the thing this is anchored to stays visible: if the
# coconut is ever recut, the hedgehogs still come out 15% under it instead of
# silently drifting to some other ratio.
TARGET_BODY_PX = 105.0 * 0.85   # the coconut's ROSTERS entry, less 15%
SCALE_ANCHOR = 'espeto-beat'
# A frame anchored on its centre has ay near h/2; a grounded one near h. The two
# packs average .90 and .94, so .80 separates them with room to spare. Used only
# to CROSS-CHECK the numbers above, never to replace them -- it misses the first
# burst frames of espeto, whose anchors land at .80+ anyway.
GROUNDED_MIN = 0.80
# the animations hoops actually reads, so the report shows what is available
WANT = ('idle', 'walk', 'jump', 'airPunch', 'knockdown')


def check_game(burst, tall=None):
    """Refuse to pass if the GAME names a burst frame in a pose map.

    The tool validates the game rather than the other way round because the pose
    maps are hand-written and the forbidden set is derived. Cheap, and it is the
    only thing standing between a plausible-looking contact sheet and a hedgehog
    whose shove is an explosion.
    """
    g = os.path.join(ROOT, 'hoops-dungeon', 'index.html')
    if not os.path.exists(g):
        print('  (no game to check)'); return True
    s = io.open(g, encoding='utf-8').read()
    ok = True
    # ROSTERS carries the height as a literal because it is declared long before
    # this file's constants are. Literal plus check beats literal alone.
    #
    # ⚠️ MATCHED ON THE PACK NAME, NEVER ON THE DISPLAY NAME. It used to require
    # 'ESPETO' ... 'espeto',105] -- which held only while the character was
    # CALLED Espeto. On 2026-12-05 he became JIRAIA and the regex stopped
    # matching, so this check printed "no ROSTERS entry" and passed, verifying
    # nothing on the very edit that resized him. The pack is what this tool
    # owns and computes for; the display name is the artist's and will move
    # again.
    for name, want in (tall or {}).items():
        m = re.search(r"'" + name + r"',(\d+)\]", s)
        if not m:
            print('  %-10s no ROSTERS entry' % name); continue
        if int(m.group(1)) != want:
            print('  ⚠️ ROSTERS has %s at %s atlas px, this tool says %d'
                  % (name, m.group(1), want))
            ok = False
    for name, bad in burst.items():
        m = re.search(r'ANIM\.' + name + r'=\{(.*?)\};', s, re.S)
        if not m:
            print('  %-10s not wired into the game yet' % name); continue
        used = set()
        for key, arr in re.findall(r'(\w+):\[([0-9,\s]*)\]', m.group(1)):
            for n in [x for x in arr.replace(' ', '').split(',') if x]:
                if int(n) in bad:
                    print('  ⚠️ %s.%s USES BURST FRAME %s -- anchored on its centre,'
                          ' not the ground' % (name, key, n))
                    ok = False
                used.add(int(n))
        print('  %-10s uses %2d frames, none of %s' % (name, len(used), sorted(bad))
              if ok else '')
    return ok


def main():
    meta, native, tall, anims, burst, scale = {}, {}, {}, {}, {}, {}
    anchor_body = json.load(io.open(os.path.join(
        SRC, SCALE_ANCHOR + '-sprites.json'), encoding='utf-8'))['bodyH']
    factor = TARGET_BODY_PX / anchor_body
    for name, base in PACKS:
        p = os.path.join(SRC, base + '-sprites.json')
        d = json.load(io.open(p, encoding='utf-8'))
        F = d['frames']
        meta[name] = [[f['x'], f['y'], f['w'], f['h'],
                       round(f['ax'], 1), round(f['ay'], 1)] for f in F]
        # 'right' matches the baked hoops sheet, so the flip factor is +1
        native[name] = 1 if d.get('native', 'right') == 'right' else -1
        # ⚠️ IN ATLAS PIXELS, like every other entry in the game's ROSTERS table
        # (coco 105, barata 210, laranja 90). The game multiplies by SPR_UNIT
        # itself; doing it here too halved both hedgehogs on the first run.
        tall[name] = int(round(d['bodyH'] * factor))
        scale[name] = round(factor, 5)
        anims[name] = {k: v for k, v in d['anims'].items() if k in WANT}
        death = d['anims']['death']
        burst[name] = sorted(set(death[CENTRE_FROM[base]:]))
        odd = {i for i, f in enumerate(F) if f['ay'] / f['h'] < GROUNDED_MIN}
        assert odd <= set(burst[name]), (
            '%s: frame(s) %s are not ground-anchored but are not in the burst set '
            '-- CENTRE_FROM is wrong' % (name, sorted(odd - set(burst[name]))))
        print('%-10s %2d frames  native=%-5s bodyH=%5.1f atlas px -> p.h %d'
              % (name, len(F), d.get('native'), d['bodyH'],
                 round(tall[name] * SPR_UNIT)))
        for k in WANT:
            if k in d['anims']:
                print('     %-10s %s' % (k, d['anims'][k]))

    with io.open(OUT, 'w', encoding='utf-8') as fh:
        fh.write('// generated by tools/build-hoops-espetos.py -- do not hand-edit\n')
        fh.write('// REUSED AS IS from beatemup-dungeon; no image is written by that tool\n')
        fh.write('const ESP_META=' + json.dumps(meta, separators=(',', ':')) + ';\n')
        fh.write('// native side as the beat em up measured it: 1 right, -1 left\n')
        fh.write('const ESP_NATIVE=' + json.dumps(native, separators=(',', ':')) + ';\n')
        fh.write('// ATLAS PX from bodyH (NOT the frame); the game applies SPR_UNIT\n')
        fh.write('const ESP_TALL=' + json.dumps(tall, separators=(',', ':')) + ';\n')
        fh.write('// the source animations hoops draws from, for reference only\n')
        fh.write('// ' + json.dumps(anims, separators=(',', ':')) + '\n')
        fh.write('// per-pack DRAW scale, so the team matches the coconuts\n')
        fh.write('const ESP_SCALE=' + json.dumps(scale, separators=(',', ':')) + ';\n')
        fh.write('// burst frames -- centre-anchored, NEVER usable as a pose\n')
        fh.write('const ESP_BURST=' + json.dumps(burst, separators=(',', ':')) + ';\n')
    print('\nmeta  %s  (%d KB)' % (OUT, os.path.getsize(OUT) // 1024))
    print('burst (off limits):', burst)
    print('checking the game\'s pose maps:')
    if not check_game(burst, tall):
        sys.exit('FAILED: the game and this tool disagree -- see above')


if __name__ == '__main__':
    main()
