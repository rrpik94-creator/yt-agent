"""Scene images from Pollinations (free, no key). Falls back to a simple drawn card."""
import io
import random
import time
import urllib.parse
import requests
from PIL import Image, ImageDraw, ImageOps
import config

W, H = config.WIDTH, config.HEIGHT


def _pollinations(prompt, seed):
    url = "https://image.pollinations.ai/prompt/" + urllib.parse.quote(prompt[:700])
    r = requests.get(
        url,
        params={"width": W, "height": H, "seed": seed, "nologo": "true", "model": "flux"},
        timeout=150,
    )
    r.raise_for_status()
    if len(r.content) < 5000:
        raise ValueError("image too small")
    img = Image.open(io.BytesIO(r.content)).convert("RGB")
    return ImageOps.fit(img, (W, H))


def _fallback(seed):
    rnd = random.Random(seed)
    top = tuple(rnd.randint(150, 255) for _ in range(3))
    bot = tuple(rnd.randint(120, 230) for _ in range(3))
    img = Image.new("RGB", (W, H))
    d = ImageDraw.Draw(img)
    for y in range(H):
        t = y / H
        d.line([(0, y), (W, y)], fill=tuple(int(top[i] * (1 - t) + bot[i] * t) for i in range(3)))
    for _ in range(7):
        x, y, r = rnd.randint(0, W), rnd.randint(0, H), rnd.randint(80, 260)
        d.ellipse([x - r, y - r, x + r, y + r], fill=tuple(min(255, c + 25) for c in top))
    return img


def make_images(story, out_dir):
    base_seed = random.randint(1, 10_000_000)
    paths, fallbacks = [], 0
    for i, scene in enumerate(story["scenes"]):
        prompt = f"{story['style_prefix']}, {scene['image_prompt']}, vertical 9:16, no text"
        img = None
        for attempt in range(4):
            try:
                img = _pollinations(prompt, base_seed)  # same seed helps character consistency
                break
            except Exception as e:  # noqa: BLE001
                print(f"[images] scene {i} attempt {attempt + 1} failed: {e}")
                time.sleep(6 * (attempt + 1))
        if img is None:
            img, fallbacks = _fallback(base_seed + i), fallbacks + 1
        p = out_dir / f"scene_{i:02d}.jpg"
        img.save(p, quality=92)
        paths.append(p)
        time.sleep(4)  # be gentle with the free service
    if fallbacks > len(paths) // 2:
        raise RuntimeError(f"Too many image failures ({fallbacks}/{len(paths)}), aborting this run")
    return paths
