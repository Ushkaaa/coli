"""kadr_000: first rendered frame next to the drone reference. usage: python compare0.py <render.png> <reference.jpg> <out_dir>"""
import sys
from PIL import Image, ImageDraw
r = Image.open(sys.argv[1]).convert('RGB').resize((1920, 1080), Image.LANCZOS)
ref = Image.open(sys.argv[2]).convert('RGB').resize((1920, 1080), Image.LANCZOS)
out = sys.argv[3]
side = Image.new('RGB', (3840, 1080))
side.paste(r, (0, 0))
side.paste(ref, (1920, 0))
side.save(out + '/kadr_000.png')
# same frame, left half = render, right half = reference (checks that the lines continue across the seam)
split = ref.copy()
split.paste(r.crop((0, 0, 960, 1080)), (0, 0))
ImageDraw.Draw(split).line([(960, 0), (960, 1080)], fill=(255, 255, 0), width=1)
split.save(out + '/kadr_000_split.png')
Image.blend(r, ref, 0.5).save(out + '/kadr_000_overlay.png')
