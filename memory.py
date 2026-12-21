import json
from datetime import datetime, timezone
import config


def load():
    try:
        return json.loads(config.STATE_FILE.read_text(encoding="utf-8"))
    except (FileNotFoundError, json.JSONDecodeError):
        return []


def past_titles():
    return [x.get("title", "") for x in load()]


def record(slot, story, video_id):
    data = load()
    data.append({
        "date": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "slot": slot,
        "title": story["title"],
        "video_id": video_id,
    })
    config.STATE_FILE.parent.mkdir(parents=True, exist_ok=True)
    config.STATE_FILE.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
