"""Side-by-side board: our frame next to reference stills, same height, labelled.
usage: uv run --with pillow python tools/compare_refs.py OUT.png ours.png ref1.png [ref2.png ...]"""
import sys
from PIL import Image, ImageDraw
out, imgs = sys.argv[1], sys.argv[2:]
H = 960
tiles = []
for i, p in enumerate(imgs):
    im = Image.open(p).convert("RGB"); im = im.resize((int(im.width * H / im.height), H))
    d = ImageDraw.Draw(im); lab = "OURS" if i == 0 else p.split("/")[-1].replace(".png", "")
    d.rectangle((0, 0, 14 + 8 * len(lab), 26), fill=(0, 0, 0)); d.text((7, 7), lab, fill=(255, 255, 255))
    tiles.append(im)
board = Image.new("RGB", (sum(t.width for t in tiles) + 10 * (len(tiles) - 1), H), (20, 20, 20))
x = 0
for t in tiles: board.paste(t, (x, 0)); x += t.width + 10
board.save(out)
