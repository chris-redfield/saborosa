#!/usr/bin/env bash
#
# package.sh — assemble a self-contained itch.io build of BASQUETITO.
#
# Dev runs against the repo's shared assets (../assets-v2), so this folder stays
# lean and three games keep ONE copy of the art they share: the hedgehogs and the
# hand-drawn numbers are the beat 'em up's own files, and the splash is the
# flying dungeon's. This copies exactly what the game asks for, rewrites the one
# base path, and zips the result — so dist/ runs standalone with no repo around.
#
# THE COPY LIST IS DERIVED, NOT WRITTEN HERE. It comes from evaluating three
# declarations out of index.html — SRC, PLATE_SRC and MUSIC_DIR/MUSIC — which
# are the same declarations the game itself loads from. That is deliberate and
# it is the whole point of this script's design: the flying dungeon's package.sh
# carries a hand-written `cp` line per asset folder, and its STATE.md records
# what that cost — a folder was added, the copy line was not, dev kept working
# because it read the repo, and every packaged build shipped WITHOUT FLY
# SPRITES. Nothing catches that by eye, because a working dev run and a broken
# zip differ only in a path.
#
# BASQUETITO is one HTML file with no manifest module to import, so "derived"
# is enforced from the other end as well: the script REFUSES TO BUILD if it
# finds an `'../assets` literal anywhere in index.html outside those three
# declarations. Deriving a list from a table nobody is obliged to use would
# reproduce the flying dungeon's bug with extra steps.
#
# Add assets to SRC in index.html. This script needs no edit, ever.
#
# Usage:  ./package.sh          (from anywhere)
# Output: dist/  and  basquetito-itch.zip
#
set -euo pipefail

here="$(cd "$(dirname "$0")" && pwd)"
root="$(cd "$here/.." && pwd)"
dist="$here/dist"
zipname="basquetito-itch.zip"
html="$here/index.html"

command -v node >/dev/null 2>&1 || { echo "ERROR: node is required (it evaluates the manifest)"; exit 1; }

# The manifest reader. Prints one repo-relative path per line, and fails loudly
# rather than printing a short list, because a short list is the bug this whole
# script exists to prevent.
manifest() {
  node -e '
    const fs = require("fs");
    const s = fs.readFileSync(process.argv[1], "utf8");

    // The three declarations that own every path in the game. Each is pure
    // data -- no DOM, no canvas -- so node can evaluate the GAME SOURCE itself
    // instead of a copy of it that someone has to remember to update.
    const WANT = {
      SRC:       /^const SRC=\{[\s\S]*?\n\};$/m,
      PLATE_SRC: /^const PLATE_SRC=\[[\s\S]*?\];$/m,
      MUSIC_DIR: /^const MUSIC_DIR=.*?;$/m,
      MUSIC:     /^const MUSIC=\{[\s\S]*?\};$/m,
    };
    const src = [];
    for (const [name, re] of Object.entries(WANT)) {
      const m = s.match(re);
      if (!m) {
        console.error("ERROR: could not find `const " + name + "` in index.html.");
        console.error("       The pattern in package.sh no longer matches the file —");
        console.error("       most likely someone reformatted that declaration.");
        process.exit(1);
      }
      src.push(m[0]);
    }

    // ⚠️ AND NOW THE OTHER HALF: a path written anywhere else would be loaded by
    // the game and missed by this list, which is exactly the failure mode. So
    // the four declarations are cut OUT of the document and whatever `../assets`
    // literals remain are a build-stopping error.
    let rest = s;
    for (const t of src) rest = rest.replace(t, "");
    const stray = rest.split("\n")
      .map((l, i) => [i + 1, l])
      // \x27 is an apostrophe: writing it literally would close the single
      // quotes this whole node program is wrapped in, which is a shell error
      // several lines away from the line that caused it.
      .filter(([, l]) => /["\x27]\.\.\/assets/.test(l));
    if (stray.length) {
      console.error("ERROR: asset paths written outside SRC / PLATE_SRC / MUSIC:");
      for (const [n, l] of stray) console.error("  index.html:" + n + ": " + l.trim());
      console.error("Move them into the SRC table at the top of the sprites section.");
      process.exit(1);
    }

    // MUSIC is flattened generically rather than by naming its keys, so a
    // seventh track added to it is copied without touching this script.
    const list = eval(src.join("\n") +
      ";Object.values(SRC).flat()" +
      ".concat(PLATE_SRC)" +
      ".concat(Object.values(MUSIC).flat().map(k => MUSIC_DIR + k + \".mp3\"))");

    for (const p of list) {
      if (!p.startsWith("../")) { console.error("ERROR: not a repo path: " + p); process.exit(1); }
      console.log(p.slice(3));          // "../assets-v2/x" -> "assets-v2/x"
    }
  ' "$html"
}

echo "==> reading the manifest out of index.html"
mapfile -t files < <(manifest)
[ "${#files[@]}" -gt 0 ] || { echo "ERROR: the manifest came back empty"; exit 1; }
echo "    ${#files[@]} files named"

# Every one must exist in the repo BEFORE anything is copied, so a typo stops
# the build instead of producing a dist/ that is quietly missing a plate.
bad=0
for f in "${files[@]}"; do
  [ -f "$root/$f" ] || { echo "   MISSING IN REPO: $f"; bad=1; }
done
[ "$bad" -eq 0 ] || { echo "ERROR: the game asks for files that are not here"; exit 1; }

echo "==> cleaning"
rm -rf "$dist" "$here/$zipname"
mkdir -p "$dist"

echo "==> code"
cp "$html" "$dist/index.html"

# ⚠️ NOTHING ELSE FROM THIS FOLDER. index.html is the whole game — the sprite
# sheet is base64 inside it — so a build is one file plus the manifest's assets.
# Copying the folder wholesale would ship dist/ into itself, and any scratch
# file left lying about next to it.

echo "==> assets"
# Sub-paths are PRESERVED, so assets-v2/ is mirrored into the build rather than
# flattened — which is what lets the rewrite below be a single rule.
for f in "${files[@]}"; do
  mkdir -p "$dist/$(dirname "$f")"
  cp "$root/$f" "$dist/$f"
done
echo "    ${#files[@]} files copied"

# ------------------------------------------------------------- rewrite -----
echo "==> rewriting asset paths"
sed -i "s#\.\./assets-v2/#./assets-v2/#g" "$dist/index.html"

# VERIFY THE REWRITE LANDED. A sed whose pattern no longer matches does nothing
# and says nothing — the build then silently keeps '../assets-v2/', works
# perfectly when opened from the repo, and 404s everything on itch. This is the
# single most likely way for this script to break.
grep -qF "'./assets-v2/" "$dist/index.html" || {
  echo "ERROR: rewrite failed — no './assets-v2/' in dist/index.html."
  echo "       The pattern in this script no longer matches index.html."
  exit 1
}
! grep -qE "['\"]\.\./assets" "$dist/index.html" || {
  echo "ERROR: dist/index.html still points outside the build:"
  grep -nE "['\"]\.\./assets" "$dist/index.html"
  exit 1
}

# -------------------------------------------------------------- verify -----
# Every path the game will now request must exist inside dist/. This is the
# check that would have caught the flying dungeon's missing fly sprites, and it
# is run against the REWRITTEN file rather than against the manifest — so it
# tests what the build will actually ask for, not what we meant it to ask for.
echo "==> verifying the build is self-contained"
bad=0
while read -r p; do
  [ -f "$dist/$p" ] || { echo "   MISSING IN BUILD: $p"; bad=1; }
done < <(grep -oE "['\"]\./assets-v2/[^'\"]*\.(png|webp|jpg|mp4|mp3)" "$dist/index.html" |
         sed "s#^['\"]\./##" | sort -u)
# The music and the vermin are built by concatenation, so they never appear as
# whole literals above — they are checked from the manifest instead.
for f in "${files[@]}"; do
  [ -f "$dist/$f" ] || { echo "   MISSING IN BUILD: $f"; bad=1; }
done
[ "$bad" -eq 0 ] || { echo "ERROR: build is incomplete"; exit 1; }

# itch's one hard requirement: index.html at the TOP LEVEL of the zip.
[ -f "$dist/index.html" ] || { echo "ERROR: no index.html at the top of dist/"; exit 1; }

# A heads-up rather than an error: the typed lettering comes off the Google
# Fonts CDN, so the build is self-contained in its ASSETS but not in its font.
# itch serves over the network anyway; offline it falls back to monospace, and
# every typed line in the game is measured rather than counted, so it reflows
# instead of overlapping.
grep -q "fonts.googleapis.com" "$dist/index.html" &&
  echo "    note: Press Start 2P still loads from the Google Fonts CDN"

# ----------------------------------------------------------------- zip -----
if command -v zip >/dev/null 2>&1; then
  ( cd "$dist" && zip -qr "../$zipname" . )
  size="$(du -h "$here/$zipname" | cut -f1)"
  count="$(find "$dist" -type f | wc -l | tr -d ' ')"
  echo
  echo "Built: $dist"
  echo "Zip:   $here/$zipname   ($size, $count files)"
  echo
  echo "Upload the ZIP to itch.io and set the project kind to HTML."
  echo "Embed: 1280x720, fullscreen ON, mobile OFF, autostart OFF."
else
  echo "Built: $dist  (zip not installed — zip the CONTENTS of dist/ yourself)"
fi
