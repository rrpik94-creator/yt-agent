import argparse
import shutil
from datetime import datetime, timezone
import config, memory, brain, images, tts, video, uploader


def pick_slot():
    h = datetime.now(timezone.utc).hour
    return "morning" if h < 9 else "afternoon" if h < 15 else "evening"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--slot", default="auto", choices=["auto", "morning", "afternoon", "evening"])
    ap.add_argument("--dry-run", action="store_true", help="make the video but do not upload")
    a = ap.parse_args()
    slot = pick_slot() if a.slot == "auto" else a.slot
    print(f"=== run: slot={slot} dry_run={a.dry_run} ===")

    work = config.WORK_DIR
    shutil.rmtree(work, ignore_errors=True)
    work.mkdir(parents=True)

    story = brain.generate_story(slot, memory.past_titles())

    audios = []
    for i, s in enumerate(story["scenes"]):
        p = work / f"voice_{i:02d}.mp3"
        tts.synth(s["narration"], p)
        audios.append(p)

    imgs = images.make_images(story, work)

    final = work / "final.mp4"
    video.assemble(story, imgs, audios, work, final)

    if a.dry_run:
        print(f"[dry-run] video ready at {final}")
        return
    vid = uploader.upload(final, story)
    memory.record(slot, story, vid)


if __name__ == "__main__":
    main()
