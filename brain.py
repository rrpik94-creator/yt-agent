"""The 'brain': asks Gemini (free tier) to write a fresh, unique story package."""
import json
import os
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
- Use 15 to 17 scenes. EVERY scene's narration must be 24 to 34 words long (count carefully).
- The total narration MUST be at least 380 words (about 2.5 minutes when spoken). Never shorter.
- Strong hook in the first scene, clear simple plot, a warm ending.
- Completely child-safe: no violence, fear, politics, religion debates, or brands.
- Do NOT repeat or closely resemble any of these previous titles:
{past_txt}
- Return ONLY valid JSON, exactly in this shape:
{JSON_SHAPE}"""


def _models():
    env = os.getenv("GEMINI_MODEL", "").strip()
    out = [env] if env else []
    for m in ("gemini-3.5-flash-lite", "gemini-3.8-flash", "gemini-3.6-flash", "gemini-3.1-flash-lite"):
        if m not in out:
            out.append(m)
    return out


class ModelUnavailable(Exception):
    pass


class Overloaded(Exception):
    pass


def _call(prompt, model):
    r = requests.post(
        URL.format(m=model),
        headers={"x-goog-api-key": config.GEMINI_API_KEY, "Content-Type": "application/json"},
        json={
            "contents": [{"parts": [{"text": prompt}]}],
            "generationConfig": {"responseMimeType": "application/json"},
        },
        timeout=180,
    )
    if r.status_code in (404, 400):
        raise ModelUnavailable(f"{model}: HTTP {r.status_code} {r.text[:200]}")
    if r.status_code in (429, 500, 502, 503, 504):
        raise Overloaded(f"{model}: HTTP {r.status_code}")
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
    lo, hi = (250, 620) if strict else (180, 700)
    if not lo <= words <= hi:
        raise ValueError(f"word count {words} out of range")
    if story["title"].strip() in past:
        raise ValueError("duplicate title")


def generate_story(slot, past):
    models = _models()
    mi = 0
    last_err = None
    attempt = 0
    overloads = 0
    while attempt < 6:
        attempt += 1
        try:
            story = _parse(_call(_prompt(slot, past), models[mi]))
            _validate(story, past, strict=attempt <= 3)
            words = sum(len(s["narration"].split()) for s in story["scenes"])
            print(f"[brain] model={models[mi]} '{story['title']}' - {len(story['scenes'])} scenes, {words} words")
            return story
        except ModelUnavailable as e:
            last_err = e
            print(f"[brain] model unavailable -> {e}")
            models.pop(mi)
            attempt -= 1
            if not models:
                raise RuntimeError(f"No Gemini model worked. Last error: {last_err}")
            mi %= len(models)
        except Overloaded as e:
            last_err = e
            overloads += 1
            attempt -= 1
            print(f"[brain] overloaded ({overloads}) -> {e}")
            if overloads > 10:
                raise RuntimeError(f"Gemini stayed overloaded. Last error: {last_err}")
            mi = (mi + 1) % len(models)
            time.sleep(min(10 * overloads, 45))
        except Exception as e:  # noqa: BLE001
            last_err = e
            print(f"[brain] attempt {attempt} failed: {e}")
            time.sleep(3)
    raise RuntimeError(f"Brain failed after retries: {last_err}")
