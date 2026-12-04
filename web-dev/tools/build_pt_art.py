#!/usr/bin/env python3
"""build_pt_art.py <repo root> [pack] [tables] [ui] [img] [movie] [subs]: the Portuguese translators' menus, words, pictures and movies -> web/assets/pt.

The lines are build_pt.py's (pt/text.json, from the translators' scenes); this adds what else their pack has and the port shows, and then lists all of
it in pt/index.json (run it after build_pt.py, whose index names the lines alone).

The pack (2026-12-03) is Fate Café's and HanabiWorks' (credited in ABOUT, welcome.js, and web/README.md), unpacked beside the repo root as ../ptbr-pack
(nothing in it is run): scripts/TL and deepluna_db.json (build_pt.py's), romfs (the translated allui and parts archives), ui (allui's textures already
decoded to PNG, named as build_ui.py names them), cg (story pictures), movie (H.264; re-encoded here to AV1 as the port's other movies are).

Portuguese is of the English's kind (the Tsukihimates scripts, its lines numbered as the port's), so what is kept is what is not the English's.

  pt/system.json, gallery.json, flowchart.json   the keys of the port's tables that differ: built as the English's are (build_system.py and its two
                          fellows) from the Tsukihimates layer with the pack's allui and parts over it. The help bar's cells are measured from the
                          picture, so they and the picture go together.
  pt/ui/<pack>/<texture>.webp   the interface pictures that are not the English's
  pt/img/<name>.avif      the story pictures the port draws that they translated, at the port's size
  pt/movie/<name>.mp4     the movies with Portuguese words: the openings, the chapter titles and the first title picture (LEFT_OUT: the rest)
  pt/subs/prologue.json   the lines of their prologue, which the port sets over the Japanese one (subs.js, languages.js `borrows`): from
                          web-dev/data/pt_prologue_subs.json, read off their movie
"""
import filecmp
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, "../../web-research/tools"))
LAYER = "_pt_2026_12"
os.environ["TSUKI_LAYER"] = LAYER     # every tool that opens the dump from here on reads the Portuguese layer (below)

ASSETS = os.path.normpath(os.path.join(HERE, "../../web/assets"))
PT = os.path.join(ASSETS, "pt")


def make_layer(root, pack):
    """mods/japan/_pt_2026_12/romfs: the Tsukihimates layer (links) with the pack's allui and parts over it, named with _ so the native build skips it."""
    top = os.path.join(root, "mods/japan", LAYER, "romfs")
    base = os.path.join(root, "mods/japan/tsukihimates_patch/romfs")
    shutil.rmtree(top, ignore_errors=True)
    for d, _, fs in os.walk(base):
        rel = os.path.relpath(d, base)
        for f in fs:
            os.makedirs(os.path.join(top, rel), exist_ok=True)
            os.symlink(os.path.join(d, f), os.path.join(top, rel, f))
    for f in sorted(os.listdir(os.path.join(pack, "romfs"))):
        dst = os.path.join(top, f)
        if os.path.lexists(dst):
            os.remove(dst)
        os.symlink(os.path.join(pack, "romfs", f), dst)
    with open(os.path.join(root, "mods/japan", LAYER, "README.txt"), "w") as f:
        f.write("The Tsukihimates layer (symlinks) with the Portuguese pack's allui and parts (ptbr-pack/romfs, 2026-12-03) over it.\n"
                "Named with _ so the native PC build skips it. Read by web-dev/tools/build_pt_art.py.\n")


def build_tables(root):
    import build_flowchart
    import build_gallery
    import build_system
    tmp = os.path.join(PT, ".build")
    shutil.rmtree(tmp, ignore_errors=True)
    os.makedirs(tmp)
    mine = json.loads(json.dumps(build_system.build(Path(root), out=tmp)))
    base = json.load(open(os.path.join(ASSETS, "system.json")))
    over = {k: v for k, v in mine.items() if base.get(k) != v and k not in ("messagesSource", "imageSizes")}
    with open(os.path.join(PT, "system.json"), "w") as f:
        json.dump(over, f, ensure_ascii=False, separators=(",", ":"))
    print("system: keys of its own:", ", ".join(over))
    build_gallery.build(Path(root), out=PT)
    build_flowchart.build(Path(root), out=PT)
    for name in ("gallery.json", "flowchart.json"):
        if filecmp.cmp(os.path.join(PT, name), os.path.join(ASSETS, name), shallow=False):
            os.remove(os.path.join(PT, name))
            print(name, "is the English's")
    shutil.rmtree(tmp, ignore_errors=True)
    shutil.rmtree(os.path.join(PT, "ui", "CG_THUMB_PARTS_JA"), ignore_errors=True)   # (the atlas build_gallery.py writes: the English's)


def same_picture(a, b, limit=0.0001):
    import build_ja
    return build_ja.same_picture(a, b, limit)


def build_ui(root, pack):
    """The interface pictures of the pack that the port shows and the English does not, decoded from its archive as the English's are."""
    import build_ui as ui
    tmp = os.path.join(PT, ".build")
    shutil.rmtree(tmp, ignore_errors=True)
    os.makedirs(tmp)
    manifest = os.path.join(tmp, "manifest.json")
    ui.main(root, out=os.path.join(tmp, "ui"), manifest=manifest)
    base, mine = json.load(open(ui.MANIFEST)), json.load(open(manifest))
    sized = [(k, t, wh, base[k][t]) for k, v in mine.items() for t, wh in v.items() if base.get(k, {}).get(t) not in (None, wh)]
    if sized:
        print("interface pictures of another size than the English's:", sized)
    dest = os.path.join(PT, "ui")
    shutil.rmtree(dest, ignore_errors=True)
    kept, unused = 0, []
    for p in sorted(os.listdir(os.path.join(tmp, "ui"))):
        for f in sorted(os.listdir(os.path.join(tmp, "ui", p))):
            a, b = os.path.join(tmp, "ui", p, f), os.path.join(ASSETS, "ui", p, f)
            if not os.path.exists(b):
                unused.append(f"{p}/{f}")
                continue
            if filecmp.cmp(a, b, shallow=False) or same_picture(a, b):
                continue
            os.makedirs(os.path.join(dest, p), exist_ok=True)
            shutil.move(a, os.path.join(dest, p, f))
            kept += 1
    shutil.rmtree(tmp, ignore_errors=True)
    print("ui:", kept, "pictures are Portuguese's own;", len(unused), "the port does not use")
    # the pack's own PNGs of them, as a check on the decoding
    import numpy as np
    from PIL import Image
    off = []
    for p in sorted(os.listdir(os.path.join(pack, "ui"))):
        d = os.path.join(pack, "ui", p)
        if not os.path.isdir(d):
            continue
        for f in sorted(os.listdir(d)):
            mine_ = os.path.join(dest, p, f[:-4] + ".webp")
            if f.endswith(".png") and os.path.exists(mine_):
                x, y = np.asarray(Image.open(os.path.join(d, f)).convert("RGBA")).astype(int), np.asarray(Image.open(mine_).convert("RGBA")).astype(int)
                if x.shape != y.shape or (abs(x - y).max(axis=2) * ((x[..., 3] > 0) | (y[..., 3] > 0))).max() > 2:
                    off.append(f"{p}/{f}")
    print("ui: differs from the pack's own PNG:", off)


def build_img(root, pack):
    import convert
    import needed
    from PIL import Image
    want = needed.needed(ASSETS)["images"]
    dest = os.path.join(PT, "img")
    shutil.rmtree(dest, ignore_errors=True)
    os.makedirs(dest)
    made, unused, sized = 0, [], []
    for d in ("allpac", "allpaccg"):
        for f in sorted(os.listdir(os.path.join(pack, "cg", d))):
            key = f.rsplit(".", 1)[0].upper()
            if key not in want:
                unused.append(key)
                continue
            im = Image.open(os.path.join(pack, "cg", d, f)).convert("RGBA")
            s = convert.scales().get(key, [0, 0, 1.0])
            w, h = max(1, round(s[0] * s[2])) or im.width, max(1, round(s[1] * s[2])) or im.height
            if not s[0]:
                w, h = im.size
            if (im.width, im.height) != (s[0], s[1]):
                sized.append((key, im.size, (s[0], s[1])))  # (three: the archive has the name twice, and the pack has the second, larger copy, which
                #                                             the game never shows: made the size of the one it does)
            sm = im if (w, h) == im.size else im.convert("RGBa").resize((w, h), Image.LANCZOS).convert("RGBA")
            convert.save_avif(sm, os.path.join(dest, key + ".avif"))
            made += 1
    print("img:", made, "pictures are Portuguese's own,", len(sized), "resized to the game's canvas", sized, ";", len(unused), "the port never draws")


def encode_movie(src, out):
    """As convert.make_movie: AV1 at the port's quality and size cap, the sound copied as it is."""
    import convert
    import math
    tmp = f"{out}.{os.getpid()}.tmp.mp4"
    try:
        crf = convert.MOVIE_CRF
        while True:
            subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-y", "-i", src, "-map", "0:v:0", "-map", "0:a?", "-c:v", "libsvtav1", "-preset", "5",
                            "-crf", str(crf), "-svtav1-params", "tune=0:enable-tf=0", "-g", "240", "-pix_fmt", "yuv420p", "-c:a", "copy",
                            "-movflags", "+faststart", tmp], check=True, env={**os.environ, "SVT_LOG": "1"})
            size = os.path.getsize(tmp)
            if size <= convert.MOVIE_MAX or crf >= 50:
                break
            crf = min(50, crf + max(1, math.ceil(math.log(0.93 * convert.MOVIE_MAX / size) / math.log(0.945))))
        if size > convert.MOVIE_MAX:
            raise ValueError(f"{out}: {size} bytes at quality {crf}, over {convert.MOVIE_MAX}")
        os.replace(tmp, out)                 # (always AV1: the port's movies are AV1 only, whatever the source's size)
    finally:
        if os.path.exists(tmp):
            os.unlink(tmp)
    return crf


# The pack's movies with no Portuguese words for the player: the endings (their songs have no Portuguese lyrics; the staff's names and the team's credits are
# all that changes) and the pictures behind the title and the logo at the start (the team's logo alone). The English ones play instead (the user, 2026-12-03:
# "dont add the ones where there's no pt subtitle"; the chapter titles, all in Portuguese, stay, and the first title picture, with the team's logo).
# The prologue is the Japanese one, 1280 wide, with their lines burned in: the lines are set over the port's own Japanese prologue instead (build_subs; the
# user, 2026-12-03: "Switch to subtitles").
LEFT_OUT = {"prologue.mp4", "TM_CI.mp4", "ed01_arc.mp4", "ed02_ciel.mp4", "ed03_ciel.mp4", "titlebg2.mp4", "titlebg3.mp4", "titlebg4.mp4"}


def build_movies(root, pack):
    from concurrent.futures import ThreadPoolExecutor
    dest = os.path.join(PT, "movie")
    os.makedirs(dest, exist_ok=True)
    names = sorted(f for f in os.listdir(os.path.join(pack, "movie")) if f.endswith(".mp4") and f not in LEFT_OUT)
    todo = [n for n in names if os.path.exists(os.path.join(ASSETS, "movie", n)) and not os.path.exists(os.path.join(dest, n))]
    print("movie:", len(names), "of the pack's taken,", len(todo), "to encode", flush=True)

    def one(n):
        crf = encode_movie(os.path.join(pack, "movie", n), os.path.join(dest, n))
        print("  ", n, round(os.path.getsize(os.path.join(dest, n)) / 1e6, 1), "MB, quality", crf, flush=True)
    with ThreadPoolExecutor(2) as pool:
        list(pool.map(one, todo))


def build_subs():
    data = json.loads(Path(HERE, "../data/pt_prologue_subs.json").read_text(encoding="utf-8"))
    out = {k: data[k] for k in ("fps", "frames", "style", "subs")}
    os.makedirs(os.path.join(PT, "subs"), exist_ok=True)
    Path(PT, "subs", "prologue.json").write_text(json.dumps(out, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    print("subs:", len(out["subs"]), "lines of the prologue", flush=True)


def write_index():
    files = []
    for d, dirs, fs in os.walk(PT):
        dirs[:] = sorted(x for x in dirs if not x.startswith(".") and x != "pack")
        for f in sorted(fs):
            rel = os.path.relpath(os.path.join(d, f), PT).replace(os.sep, "/")
            if rel != "index.json" and not f.startswith("."):
                files.append(rel)
    files.sort()
    with open(os.path.join(PT, "index.json"), "w") as f:
        json.dump({"files": files}, f, ensure_ascii=False, separators=(",", ":"))
    total = sum(os.path.getsize(os.path.join(PT, x)) for x in files)
    print("index:", len(files), "files,", round(total / 1e6, 1), "MB")


def main(argv):
    root = os.path.abspath(argv[1])
    rest = argv[2:]
    pack = os.path.join(root, "..", "ptbr-pack")
    if rest and os.path.isdir(rest[0]):
        pack = rest.pop(0)
    pack = os.path.abspath(pack)
    steps = set(rest) or {"tables", "ui", "img", "movie", "subs"}
    if steps - {"tables", "ui", "img", "movie", "subs"}:
        raise SystemExit(__doc__)
    os.makedirs(PT, exist_ok=True)
    if steps & {"tables", "ui"}:
        make_layer(root, pack)
    if "tables" in steps:
        build_tables(root)
    if "ui" in steps:
        build_ui(root, pack)
    if "img" in steps:
        build_img(root, pack)
    if "movie" in steps:
        build_movies(root, pack)
    if "subs" in steps:
        build_subs()
    write_index()


if __name__ == "__main__":
    main(sys.argv)
