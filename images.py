"""Kid-style scenes drawn locally with Pillow + Noto Color Emoji.
No external image service, so this step never fails because of rate limits."""
import glob
import random
import re
import subprocess
import config
from PIL import Image, ImageDraw, ImageFont

W, H = config.WIDTH, config.HEIGHT

from emoji_table import E

PALETTES = [
    ((255, 214, 224), (255, 240, 200)),  # pink -> cream
    ((190, 228, 255), (225, 245, 255)),  # sky
    ((200, 245, 210), (240, 255, 220)),  # mint
    ((255, 224, 178), (255, 245, 220)),  # peach
    ((220, 205, 255), (245, 235, 255)),  # lavender
    ((255, 245, 180), (255, 252, 225)),  # lemon
]
NIGHT = ((35, 40, 95), (90, 70, 140))
NIGHT_WORDS = ["night", "moon", "sleep", "bed", "dream", "ليل", "قمر", "نوم", "سرير"]


def _find(text, limit=6, chars_only=None):
    """Return emoji found in text, ordered by first appearance."""
    t = text.lower()
    hits = {}
    for is_char, en, ar, emoji in E:
        if chars_only is not None and bool(is_char) != chars_only:
            continue
        pos = None
        for k in en:
            m = re.search(r"\b" + re.escape(k) + r"\b", t)
            if m and (pos is None or m.start() < pos):
                pos = m.start()
        for k in ar:
            i = t.find(k)
            if i >= 0 and (pos is None or i < pos):
                pos = i
        if pos is not None and emoji not in hits:
            hits[emoji] = pos
    return [e for e, _ in sorted(hits.items(), key=lambda x: x[1])][:limit]


# ---------- emoji rendering ----------
_font_path = None
_cache = {}


def _emoji_font():
    global _font_path
    if _font_path is None:
        def look():
            c = glob.glob("/usr/share/fonts/**/*Emoji*.ttf", recursive=True)
            return c[0] if c else ""
        _font_path = look()
        if not _font_path:
            try:
                subprocess.run(["sudo", "apt-get", "install", "-y", "fonts-noto-color-emoji"],
                               capture_output=True, timeout=240)
            except Exception as e:  # noqa: BLE001
                print(f"[images] could not install emoji font: {e}")
            _font_path = look()
    return _font_path


def _smiley(size):
    img = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    d.ellipse([size * .05, size * .05, size * .95, size * .95], fill=(255, 205, 60, 255), outline=(230, 160, 20, 255), width=max(4, size // 40))
    for cx in (.35, .65):
        d.ellipse([size * (cx - .06), size * .32, size * (cx + .06), size * .5], fill=(60, 40, 20, 255))
    d.arc([size * .27, size * .4, size * .73, size * .78], 20, 160, fill=(60, 40, 20, 255), width=max(5, size // 28))
    return img


def emoji_img(ch, size):
    key = (ch, size)
    if key in _cache:
        return _cache[key]
    ch = ch.replace("\ufe0f", "")
    out = None
    path = _emoji_font()
    if path:
        try:
            font = ImageFont.truetype(path, 109)
            tmp = Image.new("RGBA", (220, 220), (0, 0, 0, 0))
            ImageDraw.Draw(tmp).text((20, 20), ch, font=font, embedded_color=True)
            box = tmp.getbbox()
            if box:
                tmp = tmp.crop(box)
                r = size / max(tmp.size)
                out = tmp.resize((max(1, int(tmp.width * r)), max(1, int(tmp.height * r))), Image.LANCZOS)
        except Exception as e:  # noqa: BLE001
            print(f"[images] emoji render failed for {ch!r}: {e}")
    if out is None:
        out = _smiley(size)
    _cache[key] = out
    return out


def _paste(img, ch, cx, cy, size, shadow=True):
    e = emoji_img(ch, size)
    x, y = int(cx - e.width / 2), int(cy - e.height / 2)
    if shadow:
        sh = Image.new("RGBA", e.size, (0, 0, 0, 0))
        sh.putalpha(e.getchannel("A").point(lambda a: int(a * 0.18)))
        img.paste(sh, (x + 10, y + 14), sh)
    img.paste(e, (x, y), e)


# ---------- scene drawing ----------
def _background(idx, night, rnd):
    top, bot = NIGHT if night else PALETTES[idx % len(PALETTES)]
    img = Image.new("RGBA", (W, H))
    d = ImageDraw.Draw(img)
    for y in range(H):
        t = y / H
        d.line([(0, y), (W, y)], fill=tuple(int(top[i] * (1 - t) + bot[i] * t) for i in range(3)) + (255,))
    ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    od = ImageDraw.Draw(ov)
    for _ in range(6):
        x, y, r = rnd.randint(0, W), rnd.randint(100, 1200), rnd.randint(90, 260)
        od.ellipse([x - r, y - r, x + r, y + r], fill=(255, 255, 255, 40))
    if night:
        for _ in range(40):
            x, y, r = rnd.randint(0, W), rnd.randint(0, 1100), rnd.randint(2, 6)
            od.ellipse([x - r, y - r, x + r, y + r], fill=(255, 255, 220, 220))
    img = Image.alpha_composite(img, ov)
    # grass hills
    hd = ImageDraw.Draw(img)
    g1, g2 = ((60, 70, 120), (45, 55, 100)) if night else ((132, 204, 120), (98, 178, 98))
    hd.ellipse([-400, 1420, 760, 2400], fill=g1 + (255,))
    hd.ellipse([300, 1500, 1500, 2450], fill=g2 + (255,))
    return img


def draw_scene(hero, scene, idx, story_text):
    rnd = random.Random(idx * 7919 + 13)
    text = scene.get("image_prompt", "") + " " + scene.get("narration", "")
    night = any(w in text.lower() for w in NIGHT_WORDS)
    img = _background(idx, night, rnd)

    extras = [e for e in _find(scene.get("image_prompt", ""), 8) if e != hero]
    if len(extras) < 2:
        extras += [e for e in _find(scene.get("narration", ""), 8) if e != hero and e not in extras]
    sky_pool = {"🌞", "🌙", "⛅", "⭐", "🌈", "☔", "⛄", "🌅"}
    sky = next((e for e in extras if e in sky_pool), "🌙" if night else "⛅")
    extras = [e for e in extras if e != sky][:2]

    _paste(img, sky, rnd.choice([220, 860]), 300 + rnd.randint(0, 80), 230, shadow=False)
    hx = 540 + rnd.randint(-40, 40)
    _paste(img, hero, hx, 880, 600)
    spots = [(230, 1230), (850, 1230)]
    rnd.shuffle(spots)
    for e, (x, y) in zip(extras, spots):
        _paste(img, e, x, y, 290)
    return img.convert("RGB")


def make_images(story, out_dir):
    heroes = _find(story.get("style_prefix", ""), 1, chars_only=True) \
        or _find(" ".join(s.get("image_prompt", "") for s in story["scenes"]), 1, chars_only=True) \
        or ["⭐"]
    hero = heroes[0]
    print(f"[images] hero={hero} emoji font={'yes' if _emoji_font() else 'NO (using smiley fallback)'}")
    paths = []
    for i, scene in enumerate(story["scenes"]):
        img = draw_scene(hero, scene, i, "")
        p = out_dir / f"scene_{i:02d}.jpg"
        img.save(p, quality=92)
        paths.append(p)
    return paths
