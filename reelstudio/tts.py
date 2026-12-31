"""Egyptian-Arabic voiceover through Microsoft Edge's neural TTS (free, no API key).

Uses the open-source `edge-tts` package. Voices:
  ar-EG-SalmaNeural   (female, Egyptian Arabic)   <- default
  ar-EG-ShakirNeural  (male, Egyptian Arabic)
  ar-SA-ZariyahNeural (female, Saudi)
"""
import asyncio
import os
import subprocess

from .util import probe_duration
from .voices import POST

DEFAULT_VOICE = "ar-EG-SalmaNeural"


async def _synth(text, out, voice, rate, pitch, volume):
    import edge_tts
    comm = edge_tts.Communicate(text, voice, rate=rate, pitch=pitch, volume=volume)
    await comm.save(out)


def trim_silence(path, threshold="-50dB"):
    """Cut the dead air edge-tts leaves at the head and tail of each clip."""
    before = probe_duration(path)
    tmp = path + ".trim.mp3"
    p = subprocess.run([
        "ffmpeg", "-y", "-i", path, "-af",
        "silenceremove=start_periods=1:start_duration=0.02:start_threshold=%s,"
        "areverse,"
        "silenceremove=start_periods=1:start_duration=0.10:start_threshold=%s,"
        "areverse" % (threshold, threshold),
        "-c:a", "libmp3lame", "-q:a", "3", tmp,
    ], capture_output=True, text=True)
    if p.returncode == 0 and os.path.exists(tmp) and os.path.getsize(tmp) > 512:
        after = probe_duration(tmp)
        # safety: never accept a trim that ate the speech
        if after > 0.4 * before:
            os.replace(tmp, path)
        else:
            os.remove(tmp)
    return probe_duration(path)


def apply_post(path, chain):
    """Run an ffmpeg post chain (EQ / compression / room) over a clip in place."""
    if not chain:
        return path
    tmp = path + ".post.mp3"
    p = subprocess.run([
        "ffmpeg", "-y", "-i", path, "-af", POST[chain] if chain in POST else chain,
        "-c:a", "libmp3lame", "-q:a", "2", tmp,
    ], capture_output=True, text=True)
    if p.returncode == 0 and os.path.exists(tmp) and os.path.getsize(tmp) > 512:
        os.replace(tmp, path)
    return path


def synthesize(text, out_path, voice=DEFAULT_VOICE, rate="+0%", pitch="+0Hz", volume="+0%",
               trim=True, post=None):
    """Write `text` as speech to `out_path`; return the audio duration in seconds."""
    text = (text or "").strip()
    if not text:
        raise ValueError("empty text")
    asyncio.run(_synth(text, out_path, voice, rate, pitch, volume))
    if not os.path.exists(out_path) or os.path.getsize(out_path) < 512:
        raise RuntimeError("TTS produced no audio for: %s" % text[:40])
    if trim:
        trim_silence(out_path)
    apply_post(out_path, post)
    return probe_duration(out_path)
