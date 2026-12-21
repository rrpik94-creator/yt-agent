"""The 'brain': asks Gemini (free tier) to write a fresh, unique story package."""
import json
import re
import time
import requests
import config

URL = "https://generativelanguage.googleapis.com/v1beta/models/{m}:generateContent"

JSON_SHAPE = """{
  "title": "catchy title in the story language, max 70 chars, no hashtags",
  "description": "2-3 sentence description in the story language",
  "tags": ["8 to 12 short tags, mix of Arabic and English"],
  "style_prefix": "ENGLISH. One fixed visual style + main character look (colors, clothes, species) reused in EVERY image so the character stays consistent. e.g. 'cute 3D cartoon, Pixar-like, soft lighting, bright pastel colors, a small orange fox with a blue scarf'",
  "scenes": [
    {
      "narration": "the narrator's words for this scene, in the story language, 20-35 words, plain text with no emojis",
      "image_prompt": "ENGLISH. What is visible in this scene only, vertical composition, no text or letters in the image"
    }
  ]
}"""


def _prompt(slot, past):
    past_txt = "\n".join(f"- {t}" for t in past[-80:]) or "(none yet)"
    return f"""You are the writer for a kids' YouTube Shorts channel.
Write ONE brand-new short story package.

Language of narration/title/description: {config.LANGUAGE}
Audience: {config.AUDIENCE}
Theme for this slot ({slot}): {config.SLOT_THEMES[slot]}

Rules:
- Total narration between {config.MIN_WORDS} and {config.MAX_WORDS} words, split into 12 to 16 scenes.
- Strong hook in the first scene, clear simple plot, a warm ending.
- Completely child-safe: no violence, fear, politics, religion debates, or brands.
- Do NOT repeat or closely resemble any of these previous titles:
{past_txt}
- Return ONLY valid JSON, exactly in this shape:
{JSON_SHAPE}"""


def _call(prompt):
    r = requests.post(
        URL.format(m=config.GEMINI_MODEL),
        headers={"x-goog-api-key": config.GEMINI_API_KEY, "Content-Type": "application/json"},
        json={
            "contents": [{"parts": [{"text": prompt}]}],
            "generationConfig": {"responseMimeType": "application/json", "temperature": 1.0},
        },
        timeout=180,
    )
    if r.status_code == 429:
        raise RuntimeError("rate-limited")
    r.raise_for_status()
    parts = r.json()["candidates"][0]["content"]["parts"]
    return "".join(p.get("text", "") for p in parts)


def _parse(text):
    text = re.sub(r"^```(?:json)?|```$", "", text.strip(), flags=re.M).strip()
    return json.loads(text)


def _validate(story, past, strict):
    for k in ("title", "description", "tags", "style_prefix", "scenes"):
        if k not in story:
            raise ValueError(f"missing {k}")
    scenes = story["scenes"]
    if len(scenes) < 8:
        raise ValueError("too few scenes")
    for s in scenes:
        if not s.get("narration") or not s.get("image_prompt"):
            raise ValueError("empty scene field")
    words = sum(len(s["narration"].split()) for s in scenes)
    lo, hi = (config.MIN_WORDS - 40, config.MAX_WORDS + 60) if strict else (200, 520)
    if not lo <= words <= hi:
        raise ValueError(f"word count {words} out of range")
    if story["title"].strip() in past:
        raise ValueError("duplicate title")


def generate_story(slot, past):
    last_err = None
    for attempt in range(1, 6):
        try:
            story = _parse(_call(_prompt(slot, past)))
            _validate(story, past, strict=attempt <= 3)
            words = sum(len(s["narration"].split()) for s in story["scenes"])
            print(f"[brain] '{story['title']}' - {len(story['scenes'])} scenes, {words} words")
            return story
        except Exception as e:  # noqa: BLE001
            last_err = e
            print(f"[brain] attempt {attempt} failed: {e}")
            time.sleep(20 * attempt if "rate" in str(e) else 3)
    raise RuntimeError(f"Brain failed after retries: {last_err}")
