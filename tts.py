import asyncio
import time
from pathlib import Path
import config


async def _edge(text, path):
    import edge_tts
    await edge_tts.Communicate(text, config.TTS_VOICE, rate=config.TTS_RATE).save(str(path))


def synth(text, path):
    path = Path(path)
    for attempt in range(3):
        try:
            asyncio.run(_edge(text, path))
            if path.exists() and path.stat().st_size > 1000:
                return
        except Exception as e:  # noqa: BLE001
            print(f"[tts] edge-tts attempt {attempt + 1} failed: {e}")
        time.sleep(3)
    print("[tts] falling back to gTTS")
    from gtts import gTTS
    gTTS(text, lang="ar").save(str(path))
