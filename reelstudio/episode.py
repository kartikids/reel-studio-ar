"""Episode file: the input to the whole pipeline."""
import json
import os

DEFAULTS = {
    "width": 1080,
    "height": 1920,
    "fps": 30,
    "brand": {
        "bg": "#F2E7D5",
        "bg_alt": "#E8D8BE",
        "ink": "#4A2E1B",
        "accent": "#C9A227",
        "card_bg": "rgba(255,250,240,.94)",
        "font_family": "Cairo",
        "font_file": "assets/fonts/Cairo.ttf",
        "font_size": 74,
        "card_bottom": 430,
        "watermark": "",
    },
    "voice": {"voice": "ar-EG-SalmaNeural", "rate": "+0%", "pitch": "+0Hz", "gap": 0.30, "tail": 0.45},
    "music": None,
}


def _merge(base, over):
    out = dict(base)
    for k, v in (over or {}).items():
        if isinstance(v, dict) and isinstance(out.get(k), dict):
            out[k] = _merge(out[k], v)
        else:
            out[k] = v
    return out


def load(path):
    with open(path, encoding="utf-8") as fh:
        raw = json.load(fh)
    ep = _merge(DEFAULTS, raw)
    from .voices import resolve as resolve_voice
    ep["voice"] = resolve_voice(ep.get("voice"))
    base = os.path.dirname(os.path.abspath(path))
    for key in ("font_file",):
        p = ep["brand"].get(key)
        if p and not os.path.isabs(p):
            candidate = os.path.join(base, p)
            if os.path.exists(candidate):
                ep["brand"][key] = candidate
            elif os.path.exists(p):
                ep["brand"][key] = os.path.abspath(p)
    if not ep.get("scenes"):
        raise SystemExit("episode has no scenes")
    for i, sc in enumerate(ep["scenes"]):
        if not sc.get("text"):
            raise SystemExit("scene %d has no text" % (i + 1))
        media = sc.get("media")
        if media and not os.path.isabs(media):
            candidate = os.path.join(base, media)
            sc["media"] = candidate if os.path.exists(candidate) else media
    if ep.get("music") and not os.path.isabs(ep["music"]):
        candidate = os.path.join(base, ep["music"])
        if os.path.exists(candidate):
            ep["music"] = candidate
    return ep
