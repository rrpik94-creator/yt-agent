"""Kid-style scenes drawn locally with Pillow + Noto Color Emoji.
No external image service, so this step never fails because of rate limits."""
import glob
import random
import re
import subprocess
import config
from PIL import Image, ImageDraw, ImageFont

W, H = config.WIDTH, config.HEIGHT

# (is_character, english keywords, arabic substrings, emoji)  -- emoji chosen without variation selectors
E = [
    (1, ["rabbit", "bunny", "hare"], ["أرنب", "ارنب"], "🐰"),
    (1, ["fox"], ["ثعلب"], "🦊"),
    (1, ["bear", "teddy"], ["دب"], "🐻"),
    (1, ["lion"], ["أسد", "اسد"], "🦁"),
    (1, ["cat", "kitten"], ["قطة", "قط "], "🐱"),
    (1, ["dog", "puppy"], ["كلب"], "🐶"),
    (1, ["bird", "sparrow", "birdie"], ["عصفور", "طائر", "طير"], "🐦"),
    (1, ["fish", "goldfish"], ["سمك"], "🐟"),
    (1, ["elephant"], ["فيل"], "🐘"),
    (1, ["monkey"], ["قرد"], "🐵"),
    (1, ["turtle", "tortoise"], ["سلحفاة", "سلحفاه"], "🐢"),
    (1, ["owl"], ["بومة"], "🦉"),
    (1, ["duck", "duckling"], ["بطة", "بطه"], "🦆"),
    (1, ["frog"], ["ضفدع"], "🐸"),
    (1, ["mouse", "mice"], ["فأر", "فار "], "🐭"),
    (1, ["pig", "piglet"], ["خنزير"], "🐷"),
    (1, ["cow", "calf"], ["بقرة", "بقره"], "🐮"),
    (1, ["horse", "pony"], ["حصان"], "🐴"),
    (1, ["sheep", "lamb"], ["خروف"], "🐑"),
    (1, ["butterfly"], ["فراشة", "فراشه"], "🦋"),
    (1, ["bee", "bees"], ["نحلة", "نحله"], "🐝"),
    (1, ["snail"], ["حلزون"], "🐌"),
    (1, ["penguin"], ["بطريق"], "🐧"),
    (1, ["giraffe"], ["زرافة"], "🦒"),
    (1, ["tiger"], ["نمر"], "🐯"),
    (1, ["panda"], ["باندا"], "🐼"),
    (1, ["koala"], [], "🐨"),
    (1, ["unicorn"], [], "🦄"),
    (1, ["dragon"], ["تنين"], "🐉"),
    (1, ["dinosaur"], ["ديناصور"], "🦖"),
    (1, ["whale"], ["حوت"], "🐳"),
    (1, ["octopus"], ["أخطبوط"], "🐙"),
    (1, ["hedgehog"], ["قنفذ"], "🦔"),
    (1, ["chicken", "hen", "rooster"], ["دجاجة", "ديك"], "🐔"),
    (1, ["chick"], ["كتكوت"], "🐣"),
    (1, ["wizard", "magician"], ["ساحر"], "🧙"),
    (1, ["fairy"], ["جنية"], "🧚"),
    (1, ["robot"], ["روبوت"], "🤖"),
    (1, ["girl", "princess"], ["بنت", "فتاة", "أميرة"], "👧"),
    (1, ["boy", "prince"], ["ولد", "فتى", "أمير "], "👦"),
    (1, ["king"], ["ملك"], "🤴"),
    (0, ["tree", "trees", "oak"], ["شجرة", "شجر"], "🌳"),
    (0, ["forest", "woods", "pine"], ["غابة", "غابه"], "🌲"),
    (0, ["flower", "flowers", "rose", "tulip"], ["زهرة", "زهور", "ورد"], "🌸"),
    (0, ["sunflower", "garden"], ["حديقة", "حديقه", "بستان"], "🌻"),
    (0, ["sun", "sunny", "sunshine", "sunlight"], ["شمس"], "🌞"),
    (0, ["sunset", "sunrise"], ["غروب", "شروق"], "🌅"),
    (0, ["moon", "night", "moonlight"], ["قمر", "ليل"], "🌙"),
    (0, ["star", "stars"], ["نجمة", "نجوم", "نجم"], "⭐"),
    (0, ["cloud", "clouds"], ["غيمة", "غيوم", "سحاب"], "⛅"),
    (0, ["rain", "umbrella", "rainy"], ["مطر"], "☔"),
    (0, ["rainbow"], ["قوس قزح"], "🌈"),
    (0, ["snow", "snowman", "winter"], ["ثلج", "شتاء"], "⛄"),
    (0, ["sea", "ocean", "wave", "waves", "river", "lake", "pond"], ["بحر", "نهر", "بحيرة", "بركة"], "🌊"),
    (0, ["mountain", "hill", "hills"], ["جبل", "تلة"], "🗻"),
    (0, ["beach", "island", "palm"], ["شاطئ", "جزيرة"], "🌴"),
    (0, ["mushroom"], ["فطر"], "🍄"),
    (0, ["leaf", "leaves"], ["ورقة", "أوراق"], "🍃"),
    (0, ["fire", "campfire"], ["نار"], "🔥"),
    (0, ["water", "drop", "drink"], ["ماء", "مياه"], "💧"),
    (0, ["apple"], ["تفاح"], "🍎"),
    (0, ["carrot", "carrots"], ["جزر"], "🥕"),
    (0, ["banana"], ["موز"], "🍌"),
    (0, ["strawberry", "strawberries"], ["فراولة"], "🍓"),
    (0, ["watermelon"], ["بطيخ"], "🍉"),
    (0, ["cake", "birthday"], ["كعكة", "كيك"], "🍰"),
    (0, ["cookie", "cookies", "biscuit"], ["بسكويت"], "🍪"),
    (0, ["honey"], ["عسل"], "🍯"),
    (0, ["vegetable", "vegetables", "broccoli", "salad"], ["خضار", "خضروات"], "🥦"),
    (0, ["bread"], ["خبز"], "🍞"),
    (0, ["milk"], ["حليب"], "🥛"),
    (0, ["grapes", "grape"], ["عنب"], "🍇"),
    (0, ["food", "lunch", "dinner", "eat", "eating", "picnic"], ["طعام", "غداء", "أكل"], "🍽"),
    (0, ["house", "home", "cottage"], ["بيت", "منزل"], "🏠"),
    (0, ["castle"], ["قلعة", "قلعه"], "🏰"),
    (0, ["school", "classroom"], ["مدرسة", "مدرسه"], "🏫"),
    (0, ["book", "books", "reading", "story"], ["كتاب", "قصة"], "📚"),
    (0, ["paint", "colors", "colours", "crayon", "drawing"], ["ألوان", "رسم", "لون"], "🎨"),
    (0, ["balloon", "balloons"], ["بالون"], "🎈"),
    (0, ["gift", "present", "surprise"], ["هدية", "هديه"], "🎁"),
    (0, ["key"], ["مفتاح"], "🔑"),
    (0, ["treasure", "gem", "jewel", "diamond"], ["كنز", "جوهرة"], "💎"),
    (0, ["map", "compass", "adventure", "journey"], ["خريطة", "رحلة", "مغامرة"], "🧭"),
    (0, ["ball", "football", "soccer"], ["كرة"], "⚽"),
    (0, ["car"], ["سيارة"], "🚗"),
    (0, ["train"], ["قطار"], "🚂"),
    (0, ["boat", "ship", "sailboat"], ["قارب", "سفينة"], "⛵"),
    (0, ["rocket", "space"], ["صاروخ", "فضاء"], "🚀"),
    (0, ["bike", "bicycle"], ["دراجة"], "🚲"),
    (0, ["music", "song", "sing", "singing", "dance", "dancing"], ["غناء", "أغنية", "موسيقى", "رقص"], "🎵"),
    (0, ["kite"], ["طائرة ورقية"], "🪁"),
    (0, ["toy", "toys", "doll"], ["لعبة", "ألعاب"], "🧸"),
    (0, ["bed", "sleep", "sleeping", "dream", "dreams", "pillow"], ["نوم", "سرير", "حلم"], "🛌"),
    (0, ["lantern", "lamp", "flashlight"], ["فانوس", "مصباح"], "🏮"),
    (0, ["crown"], ["تاج"], "👑"),
    (0, ["happy", "smile", "smiling", "laugh", "joy"], ["سعيد", "فرح", "ضحك"], "😊"),
    (0, ["sad", "cry", "crying", "tears"], ["حزين", "بكى", "يبكي"], "😢"),
    (0, ["wow", "amazed", "shocked"], ["دهش", "تعجب"], "😮"),
    (0, ["friends", "friend", "friendship", "together", "hug", "sharing", "share"], ["صديق", "أصدقاء", "اصدقاء", "مشاركة"], "🤝"),
    (0, ["love", "heart", "kindness", "kind"], ["حب", "قلب", "لطف"], "💖"),
    (0, ["clock", "time", "late", "morning"], ["ساعة", "صباح"], "⏰"),
    (0, ["idea", "think", "thinking"], ["فكرة", "فكر"], "💡"),
    (0, ["tooth", "teeth", "brush"], ["أسنان", "فرشاة"], "🦷"),
]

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
    ov = Image.new("RG
