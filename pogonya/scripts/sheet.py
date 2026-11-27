"""contact sheet: python sheet.py <out.jpg> <cols> <thumb_w> img1 img2 ..."""
import sys
from PIL import Image, ImageDraw
out, cols, tw = sys.argv[1], int(sys.argv[2]), int(sys.argv[3])
files = sys.argv[4:]
ims = [Image.open(f).convert('RGB') for f in files]
th = int(tw * ims[0].size[1] / ims[0].size[0])
rows = (len(ims) + cols - 1) // cols
sh = Image.new('RGB', (cols * tw, rows * th))
for i, (im, f) in enumerate(zip(ims, files)):
    im = im.resize((tw, th), Image.LANCZOS)
    d = ImageDraw.Draw(im)
    lab = f.split('_')[-1].split('.')[0]
    d.rectangle([0, 0, 118, 14], fill=(0, 0, 0))
    d.text((3, 2), f'f{lab} t={int(lab) / 24:.2f}s', fill=(255, 255, 0))
    sh.paste(im, ((i % cols) * tw, (i // cols) * th))
sh.save(out, quality=86)
