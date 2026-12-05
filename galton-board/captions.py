"""Captions in the short-video manner: heavy type, stacked lines, one accented word, a hard outline so they read over anything."""
from PIL import Image, ImageDraw, ImageFont, ImageFilter
AV = "/System/Library/Fonts/Avenir Next.ttc"; AVC = "/System/Library/Fonts/Avenir Next Condensed.ttc"
ACC = (255, 214, 64)
STYLES = {"A": dict(font=AV, index=8, size=92, caps=False, box=False, stroke=0.09),
          "B": dict(font=AV, index=0, size=76, caps=False, box=True, stroke=0.0),
          "C": dict(font=AVC, index=8, size=128, caps=True, box=False, stroke=0.08)}


def draw(im, lines, style="A", y=0.13, alpha=1.0, scale=1.0, words=None):
    """lines: text with *accented* words; words = how many words are shown so far (None = all)"""
    W, H = im.size; k = W / 1080; st = STYLES[style]; size = st["size"] * k * scale
    toks = [[(w.strip("*"), w.startswith("*")) for w in (ln.upper() if st["caps"] else ln).split()] for ln in lines]
    f = ImageFont.truetype(st["font"], int(size), index=st["index"]); d0 = ImageDraw.Draw(im); sp = d0.textlength(" ", font=f)
    widest = max(sum(d0.textlength(w, font=f) for w, _ in t) + sp * (len(t) - 1) for t in toks)
    if widest > 0.90 * W: size *= 0.90 * W / widest; f = ImageFont.truetype(st["font"], int(size), index=st["index"]); sp = d0.textlength(" ", font=f)
    L = Image.new("RGBA", im.size, (0, 0, 0, 0)); S = Image.new("RGBA", im.size, (0, 0, 0, 0)); d = ImageDraw.Draw(L); ds = ImageDraw.Draw(S)
    lh = size * 1.16; yy = y * H; n = 0; sw = max(1, int(size * st["stroke"]))
    for t in toks:
        w_ = sum(d.textlength(w, font=f) for w, _ in t) + sp * (len(t) - 1); x = (W - w_) / 2
        if st["box"]:
            px, py = size * 0.32, size * 0.10
            if words is None or n < words: d.rounded_rectangle((x - px, yy - py, x + w_ + px, yy + lh * 0.98 + py * 0.2), radius=size * 0.22, fill=(12, 12, 14, 235))
        for w, acc in t:
            if words is None or n < words:
                col = ACC if acc else (255, 255, 255)
                if not st["box"]: ds.text((x, yy + size * 0.05), w, font=f, fill=(0, 0, 0, 200), stroke_width=sw, stroke_fill=(0, 0, 0, 200))
                d.text((x, yy), w, font=f, fill=col + (255,), stroke_width=0 if st["box"] else sw, stroke_fill=(10, 10, 12, 255))
            x += d.textlength(w, font=f) + sp; n += 1
        yy += lh
    out = Image.alpha_composite(S.filter(ImageFilter.GaussianBlur(size * 0.10)), L)
    if alpha < 1: out.putalpha(out.getchannel("A").point(lambda v: int(v * alpha)))
    return Image.alpha_composite(im.convert("RGBA"), out)
