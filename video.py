"""Assemble a vertical 1080x1920 video: Ken-Burns motion per scene + narration + burned subtitles."""
import subprocess
from pathlib import Path
import config

W, H, FPS = config.WIDTH, config.HEIGHT, config.FPS


def _run(cmd, cwd=None):
    r = subprocess.run(cmd, capture_output=True, text=True, cwd=cwd)
    if r.returncode != 0:
        raise RuntimeError(f"ffmpeg failed:\n{r.stderr[-1500:]}")
    return r


def duration(path):
    r = _run(["ffprobe", "-v", "error", "-show_entries", "format=duration",
              "-of", "default=nw=1:nk=1", str(path)])
    return float(r.stdout.strip())


def _clip(img, audio, idx, out):
    dur = duration(audio) + 0.4
    frames = int(round(dur * FPS))
    if idx % 2 == 0:
        z = "min(zoom+0.0007,1.2)"
    else:
        z = "if(eq(on,1),1.2,max(zoom-0.0007,1.0))"
    vf = (f"scale=1620:2880,zoompan=z='{z}':x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)'"
          f":d={frames}:s={W}x{H}:fps={FPS},format=yuv420p")
    _run(["ffmpeg", "-y", "-i", str(img), "-i", str(audio), "-vf", vf, "-af", "apad",
          "-t", f"{dur:.3f}", "-c:v", "libx264", "-preset", "veryfast", "-crf", "23",
          "-r", str(FPS), "-c:a", "aac", "-ar", "44100", "-ac", "2", "-b:a", "128k", str(out)])
    return dur


def _ts(sec):
    cs = int(round(sec * 100))
    h, cs = divmod(cs, 360000)
    m, cs = divmod(cs, 6000)
    s, cs = divmod(cs, 100)
    return f"{h}:{m:02d}:{s:02d}.{cs:02d}"


def _ass(story, durs, path):
    head = f"""[Script Info]
ScriptType: v4.00+
PlayResX: {W}
PlayResY: {H}
WrapStyle: 0

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Default,Noto Sans Arabic,72,&H00FFFFFF,&H000000FF,&H00000000,&H80000000,-1,0,0,0,100,100,0,0,1,6,2,2,60,60,380,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
    lines, t0 = [], 0.0
    for scene, dur in zip(story["scenes"], durs):
        words = scene["narration"].split()
        chunks = [" ".join(words[i:i + 5]) for i in range(0, len(words), 5)]
        total = sum(len(c) for c in chunks) or 1
        speak = dur - 0.4
        t = t0
        for c in chunks:
            d = speak * len(c) / total
            lines.append(f"Dialogue: 0,{_ts(t)},{_ts(t + d)},Default,,0,0,0,,{c}")
            t += d
        t0 += dur
    Path(path).write_text(head + "\n".join(lines) + "\n", encoding="utf-8")


def assemble(story, images, audios, work, final):
    work = Path(work)
    clips, durs = [], []
    for i, (img, aud) in enumerate(zip(images, audios)):
        out = work / f"clip_{i:02d}.mp4"
        durs.append(_clip(img, aud, i, out))
        clips.append(out)
    total = sum(durs)
    print(f"[video] total duration {total:.1f}s")
    if total > 175:
        print("[video] WARNING: close to the 3-minute Shorts limit")
    _ass(story, durs, work / "subs.ass")
    (work / "list.txt").write_text("".join(f"file '{c.name}'\n" for c in clips))
    # run inside work dir so the ass filter path needs no escaping
    _run(["ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", "list.txt",
          "-vf", "ass=subs.ass", "-c:v", "libx264", "-preset", "veryfast", "-crf", "23",
          "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "128k", "-movflags", "+faststart",
          Path(final).name], cwd=str(work))
    return total
