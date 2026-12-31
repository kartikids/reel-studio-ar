"""Voice presets: engine + prosody + ffmpeg post-processing.

A preset is one name you can drop into episode.json -> voice.preset.
Everything here works with no account and no API key (Microsoft Edge neural TTS
is reached through the open-source edge-tts client).
"""

# ffmpeg filter chains applied after the raw TTS clip
POST = {
    # warm, close, slightly hushed: cut the brittle highs, lift the body,
    # gentle compression and a short room tail
    "warm-room": (
        "highpass=f=90,lowpass=f=11500,"
        "equalizer=f=210:t=q:w=1.0:g=2.2,"
        "equalizer=f=2900:t=q:w=1.2:g=-1.8,"
        "equalizer=f=7500:t=q:w=1.0:g=-2.5,"
        "acompressor=threshold=-18dB:ratio=3:attack=8:release=180,"
        "aecho=0.8:0.55:38|72:0.10|0.05"
    ),
    # even closer and softer: more body, more room, slower attack
    "close-mic": (
        "highpass=f=80,lowpass=f=10000,"
        "equalizer=f=180:t=q:w=1.1:g=3.0,"
        "equalizer=f=3200:t=q:w=1.2:g=-2.2,"
        "equalizer=f=6800:t=q:w=1.0:g=-3.0,"
        "acompressor=threshold=-20dB:ratio=3.5:attack=12:release=220,"
        "aecho=0.85:0.6:44|80:0.12|0.06"
    ),
}

PRESETS = {
    "salma": {"voice": "ar-EG-SalmaNeural", "rate": "+0%", "pitch": "+0Hz", "post": None},
    "salma-warm": {"voice": "ar-EG-SalmaNeural", "rate": "-8%", "pitch": "-6Hz", "post": "warm-room"},
    "salma-close": {"voice": "ar-EG-SalmaNeural", "rate": "-12%", "pitch": "-10Hz", "post": "close-mic"},
    "ava": {"voice": "en-US-AvaMultilingualNeural", "rate": "-6%", "pitch": "-2Hz", "post": "warm-room"},
    "emma": {"voice": "en-US-EmmaMultilingualNeural", "rate": "-6%", "pitch": "+0Hz", "post": "warm-room"},
}

DEFAULT_PRESET = "salma-warm"


def resolve(voice_cfg):
    """Expand voice.preset into a full voice config (explicit keys win)."""
    cfg = dict(voice_cfg or {})
    preset = PRESETS.get(cfg.get("preset", DEFAULT_PRESET), PRESETS[DEFAULT_PRESET])
    out = dict(preset)
    for k, v in cfg.items():
        if k != "preset" and v is not None:
            out[k] = v
    out["preset"] = cfg.get("preset", DEFAULT_PRESET)
    return out
