"""ffmpeg assembly: scenes -> one vertical episode."""
import os

from .util import run, probe_duration

VCODEC = ["-c:v", "libx264", "-preset", "medium", "-crf", "19", "-pix_fmt", "yuv420p"]


def _bg_filter(width, height, fps, frames, motion):
    w2, h2 = width * 2, height * 2
    if motion == "zoom-out":
        z = "max(1.14-0.0014*on,1.0)"
    elif motion == "pan-up":
        z = "1.08"
    elif motion == "still":
        z = "1.0"
    else:
        z = "min(1+0.0014*on,1.14)"
    if motion == "pan-up":
        y = "(ih-ih/zoom)*(1-on/%d)" % max(1, frames - 1)
    else:
        y = "ih/2-(ih/zoom/2)"
    return ("scale=%d:%d:force_original_aspect_ratio=increase,crop=%d:%d,"
            "zoompan=z='%s':x='iw/2-(iw/zoom/2)':y='%s':d=%d:s=%dx%d:fps=%d"
            % (w2, h2, w2, h2, z, y, frames, width, height, fps))


def scene_video(media, media_kind, duration, caption_png, out_path, width, height, fps, motion="zoom-in"):
    """Render one scene: background (image/clip/brand card) + caption overlay."""
    frames = max(1, int(round(duration * fps)))
    if media_kind == "video":
        cmd = ["ffmpeg", "-y", "-stream_loop", "-1", "-i", media,
               "-i", caption_png, "-t", "%.3f" % duration,
               "-filter_complex",
               "[0:v]scale=%d:%d:force_original_aspect_ratio=increase,crop=%d:%d,fps=%d[bg];"
               "[bg][1:v]overlay=0:0:format=auto[v]" % (width, height, width, height, fps),
               "-map", "[v]", "-r", str(fps)] + VCODEC + ["-an", out_path]
    else:
        cmd = ["ffmpeg", "-y", "-i", media, "-i", caption_png,
               "-filter_complex",
               "[0:v]%s[bg];[bg][1:v]overlay=0:0:format=auto[v]" % _bg_filter(width, height, fps, frames, motion),
               "-t", "%.3f" % duration, "-map", "[v]", "-r", str(fps)] + VCODEC + ["-an", out_path]
    run(cmd)
    return out_path


def concat_videos(parts, out_path, workdir):
    listing = os.path.join(workdir, "concat.txt")
    with open(listing, "w", encoding="utf-8") as fh:
        for p in parts:
            fh.write("file '%s'\n" % os.path.abspath(p))
    run(["ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", listing, "-c", "copy", out_path])
    return out_path


def build_audio(lines, starts, total, out_path, music=None, music_gain=0.12):
    """lines: [(path, start_seconds)]; place each line on a silent timeline, then normalise."""
    if not lines:
        run(["ffmpeg", "-y", "-f", "lavfi", "-i", "anullsrc=r=44100:cl=stereo",
             "-t", "%.3f" % total, "-c:a", "pcm_s16le", out_path])
        return out_path
    cmd = ["ffmpeg", "-y"]
    for path, _ in lines:
        cmd += ["-i", path]
    if music:
        cmd += ["-stream_loop", "-1", "-i", music]
    parts, labels = [], []
    for idx, (_path, start) in enumerate(lines):
        ms = int(round(start * 1000))
        parts.append("[%d:a]aresample=44100,aformat=sample_fmts=fltp:channel_layouts=stereo,"
                     "adelay=%d|%d[a%d]" % (idx, ms, ms, idx))
        labels.append("[a%d]" % idx)
    n = len(lines)
    graph = ";".join(parts)
    if music:
        graph += ";[%d:a]aresample=44100,aformat=sample_fmts=fltp:channel_layouts=stereo," \
                 "volume=%s[mus]" % (n, music_gain)
        graph += ";%s[mus]amix=inputs=%d:normalize=0:duration=longest[mix]" % ("".join(labels), n + 1)
    else:
        graph += ";%samix=inputs=%d:normalize=0:duration=longest[mix]" % ("".join(labels), n)
    graph += ";[mix]loudnorm=I=-14:TP=-1.5:LRA=11,aresample=44100[aout]"
    cmd += ["-filter_complex", graph, "-map", "[aout]", "-t", "%.3f" % total,
            "-c:a", "pcm_s16le", out_path]
    run(cmd)
    return out_path


def mux(video_path, audio_path, out_path):
    run(["ffmpeg", "-y", "-i", video_path, "-i", audio_path,
         "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-shortest",
         "-movflags", "+faststart", out_path])
    return out_path
