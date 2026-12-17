#!/usr/bin/env python3
"""Record narration, render every scene with Manim, and join them into one MP4.

  python build.py            # low-quality preview (480p, 15 fps)  -> media/preview.mp4
  python build.py --final    # 1080p, 30 fps                        -> video/PAUT-Aperture-vs-Steering.mp4
  python build.py --only S4Limit S5SixtyFour     # re-render just these scenes, then re-join
  python build.py --frames   # also save one still per scene to media/frames/

Run it with the Python that has Manim installed (see README.md).
"""
import argparse, hashlib, json, os, subprocess, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent.parent.parent
NAME = HERE.name
AUDIO = ROOT / "video" / "audio" / NAME
MEDIA = HERE / "media"
sys.path.insert(0, str(HERE))


def record_narration():
    """Record changed lines with the house voice (Kokoro af_heart) via tools/voiceover/kokoro_say.py."""
    AUDIO.mkdir(parents=True, exist_ok=True)
    lines = json.load(open(HERE / "narration.json"))
    stamp_path = AUDIO / "clips.json"
    stamps = json.load(open(stamp_path)) if stamp_path.exists() else {}
    todo = []
    for ln in lines:
        h = hashlib.sha1(ln["text"].encode()).hexdigest()[:10]
        out = AUDIO / f"{ln['id']}.mp3"
        if stamps.get(ln["id"]) != h or not out.exists():
            todo.append({"text": ln["text"], "out": str(out)})
        stamps[ln["id"]] = h
    if todo:
        subprocess.run([sys.executable, str(ROOT / "tools" / "voiceover" / "kokoro_say.py"), "--json", "-"],
                       input=json.dumps(todo).encode(), check=True)
    keep = {f"{ln['id']}.mp3" for ln in lines} | {"clips.json"}
    for f in AUDIO.iterdir():
        if f.name not in keep:
            f.unlink()
    json.dump({ln["id"]: stamps[ln["id"]] for ln in lines}, open(stamp_path, "w"), indent=1)
    print(f"narration: {len(todo)} line(s) recorded, {len(lines)} total")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--final", action="store_true", help="1080p30 instead of a quick preview")
    ap.add_argument("--only", nargs="*", help="scene class names to re-render")
    ap.add_argument("--frames", action="store_true", help="save one still per scene")
    ap.add_argument("--join-only", action="store_true", help="skip rendering; just re-join existing scene renders")
    a = ap.parse_args()

    record_narration()
    from scenes import SCENES
    q, fps, folder = ("-qh", "30", "1080p30") if a.final else ("-ql", "15", "480p15")
    todo = [] if a.join_only else (a.only or SCENES)
    for sc in todo:
        subprocess.run([sys.executable, "-m", "manim", q, "--fps", fps, "--media_dir", str(MEDIA),
                        "--disable_caching", "--progress_bar", "none", str(HERE / "scenes.py"), sc], check=True)

    vids = [MEDIA / "videos" / "scenes" / folder / f"{sc}.mp4" for sc in SCENES]
    missing = [v for v in vids if not v.exists()]
    if missing:
        sys.exit(f"missing renders: {missing}")
    out = ROOT / "video" / f"{NAME}.mp4" if a.final else MEDIA / "preview.mp4"
    # Join with the concat FILTER, padding each scene's audio with silence to that scene's
    # video length. (Manim ends a scene's audio track after its last line, so joining with the
    # concat demuxer packs the clips back to back and the narration drifts ahead of the picture.)
    def vdur(v):
        return float(subprocess.check_output(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries",
                                              "stream=duration", "-of", "csv=p=0", str(v)]).decode().strip())
    ins, parts = [], []
    for i, v in enumerate(vids):
        ins += ["-i", str(v)]
        d = vdur(v)
        parts.append(f"[{i}:v]setpts=PTS-STARTPTS[v{i}];"
                     f"[{i}:a]aresample=48000,aformat=channel_layouts=mono,apad,atrim=0:{d:.6f},asetpts=PTS-STARTPTS[a{i}];")
    graph = "".join(parts) + "".join(f"[v{i}][a{i}]" for i in range(len(vids))) + f"concat=n={len(vids)}:v=1:a=1[v][a]"
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", *ins, "-filter_complex", graph, "-map", "[v]", "-map", "[a]",
                    "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "20", "-preset", "slow",
                    "-r", fps, "-c:a", "aac", "-b:a", "128k", "-ac", "1", "-movflags", "+faststart", str(out)],
                   check=True)
    dur = subprocess.check_output(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of",
                                   "csv=p=0", str(out)]).decode().strip()
    print(f"wrote {out}  ({float(dur):.1f} s)")

    if a.frames:
        fdir = MEDIA / "frames"
        fdir.mkdir(exist_ok=True)
        for v in vids:
            d = float(subprocess.check_output(["ffprobe", "-v", "error", "-show_entries", "format=duration",
                                               "-of", "csv=p=0", str(v)]).decode())
            subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-ss", f"{max(0, d - 2.0):.2f}", "-i", str(v),
                            "-frames:v", "1", str(fdir / f"{v.stem}.png")], check=True)
        print(f"frames in {fdir}")


if __name__ == "__main__":
    main()
