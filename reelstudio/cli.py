"""Command line entry point."""
import argparse
import os
import shutil
import sys
import tempfile

from . import __version__
from .episode import load as load_episode
from .render import background_html, caption_html, html_to_png, find_chrome
from .tts import synthesize, DEFAULT_VOICE
from .video import build_audio, concat_videos, mux, scene_video
from .util import ensure_dir, probe_duration, which


def _scene_plan(ep, workdir, keep_voice=True):
    """Synthesise each line, decide scene durations, render caption overlays."""
    brand = ep["brand"]
    W, H, FPS = ep["width"], ep["height"], ep["fps"]
    voice = ep["voice"]
    gap = float(voice.get("gap", 0.30))
    tail = float(voice.get("tail", 0.45))
    audio_dir = ensure_dir(os.path.join(workdir, "voice"))
    cap_dir = ensure_dir(os.path.join(workdir, "captions"))
    scenes = ep["scenes"]

    lines, plan = [], []
    t = 0.0
    for i, sc in enumerate(scenes):
        text = sc["text"].strip()
        wav = os.path.join(audio_dir, "line-%02d.mp3" % i)
        dur = synthesize(text, wav, voice=voice.get("voice", DEFAULT_VOICE),
                         rate=voice.get("rate", "+0%"), pitch=voice.get("pitch", "+0Hz"),
                         post=voice.get("post"))
        scene_dur = dur + gap + float(sc.get("hold", 0.0))
        if i == len(scenes) - 1:
            scene_dur += tail
        lines.append((wav, t))
        plan.append({"index": i, "text": text, "start": t, "duration": scene_dur,
                     "media": sc.get("media"), "motion": sc.get("motion", "zoom-in")})
        t += scene_dur

    total = t
    for item in plan:
        progress = (item["start"] + item["duration"]) / total if total else 1.0
        html = caption_html(item["text"], brand, W, H, progress=progress,
                            counter="%d / %d" % (item["index"] + 1, len(plan)))
        png = os.path.join(cap_dir, "cap-%02d.png" % item["index"])
        html_to_png(html, png, W, H, workdir, transparent=True)
        item["caption"] = png
    return plan, lines, total


def build(args):
    ep = load_episode(args.episode)
    workdir = args.workdir or tempfile.mkdtemp(prefix="reelstudio-")
    ensure_dir(workdir)
    W, H, FPS = ep["width"], ep["height"], ep["fps"]
    brand = ep["brand"]

    print("[1/4] voiceover + caption cards ...", flush=True)
    plan, lines, total = _scene_plan(ep, workdir)

    print("[2/4] backgrounds ...", flush=True)
    bg_png = os.path.join(workdir, "background.png")
    html_to_png(background_html(brand, W, H), bg_png, W, H, workdir, transparent=False)

    print("[3/4] scenes (%d) ..." % len(plan), flush=True)
    parts = []
    for item in plan:
        media = item["media"] if item["media"] and os.path.exists(item["media"]) else bg_png
        kind = "video" if media.lower().endswith((".mp4", ".mov", ".m4v", ".webm", ".mkv")) else "image"
        out = os.path.join(workdir, "scene-%02d.mp4" % item["index"])
        scene_video(media, kind, item["duration"], item["caption"], out, W, H, FPS, item["motion"])
        parts.append(out)
    stitched = os.path.join(workdir, "video.mp4")
    concat_videos(parts, stitched, workdir)

    print("[4/4] audio + mux ...", flush=True)
    audio = os.path.join(workdir, "audio.wav")
    build_audio(lines, [s for _, s in lines], total, audio,
                music=ep.get("music"), music_gain=float(ep.get("music_gain", 0.12)))
    mux(stitched, audio, args.out)

    if not args.keep:
        shutil.rmtree(workdir, ignore_errors=True)
    dur = probe_duration(args.out)
    print("done: %s  (%.1fs, %dx%d, %dfps)" % (args.out, dur, W, H, FPS))
    for item in plan:
        print("   %5.2fs  %s" % (item["start"], item["text"]))
    return args.out


def doctor(args):
    ok = True
    for tool in ("ffmpeg", "ffprobe"):
        p = which(tool)
        print("%-10s %s" % (tool, p or "MISSING"))
        ok = ok and bool(p)
    try:
        print("%-10s %s" % ("chrome", find_chrome()))
    except RuntimeError as exc:
        print("%-10s %s" % ("chrome", exc))
        ok = False
    try:
        import edge_tts  # noqa: F401
        print("%-10s ok" % "edge-tts")
    except ImportError:
        print("%-10s MISSING (pip install edge-tts)" % "edge-tts")
        ok = False
    print("version   ", __version__)
    return 0 if ok else 1


def main(argv=None):
    ap = argparse.ArgumentParser(prog="reelstudio",
                                 description="Build vertical Egyptian-Arabic talking-caption reels from a script.")
    ap.add_argument("--version", action="version", version=__version__)
    sub = ap.add_subparsers(dest="cmd", required=True)

    b = sub.add_parser("build", help="build an episode from an episode.json file")
    b.add_argument("episode")
    b.add_argument("-o", "--out", default="out.mp4")
    b.add_argument("--workdir", default=None)
    b.add_argument("--keep", action="store_true", help="keep intermediate files")
    b.set_defaults(func=build)

    d = sub.add_parser("doctor", help="check ffmpeg / chrome / edge-tts / fonts")
    d.set_defaults(func=doctor)

    args = ap.parse_args(argv)
    sys.exit(args.func(args) or 0)


if __name__ == "__main__":
    main()
