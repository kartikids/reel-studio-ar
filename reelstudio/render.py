"""HTML -> PNG frames with headless Chrome.

Chrome is what makes the Arabic correct: the browser's text engine does the
letter joining, ligatures and bidi ordering that most Python/ffmpeg drawtext
setups get wrong. We render a 1080x1920 transparent overlay per scene.
"""
import os
import shutil
import subprocess
import uuid

CHROME_CANDIDATES = (
    "google-chrome", "google-chrome-stable", "chromium", "chromium-browser", "chrome",
)


def find_chrome():
    env = os.environ.get("CHROME_PATH")
    if env and os.path.exists(env):
        return env
    for name in CHROME_CANDIDATES:
        p = shutil.which(name)
        if p:
            return p
    for p in ("/usr/bin/google-chrome", "/usr/bin/chromium",
              "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"):
        if os.path.exists(p):
            return p
    raise RuntimeError("Chrome/Chromium not found. Install it or set CHROME_PATH.")


def html_to_png(html, out_png, width, height, workdir, transparent=True):
    chrome = find_chrome()
    tag = uuid.uuid4().hex[:8]
    html_path = os.path.join(workdir, "page-%s.html" % tag)
    with open(html_path, "w", encoding="utf-8") as fh:
        fh.write(html)
    profile = os.path.join(workdir, "chrome-profile")
    cmd = [
        chrome, "--headless=new", "--no-sandbox", "--disable-gpu", "--hide-scrollbars",
        "--no-first-run", "--no-default-browser-check", "--disable-extensions",
        "--force-device-scale-factor=1",
        "--window-size=%d,%d" % (width, height),
        "--virtual-time-budget=3000",
        "--user-data-dir=%s" % profile,
    ]
    if transparent:
        cmd.append("--default-background-color=00000000")
    cmd += ["--screenshot=%s" % out_png, "file://%s" % html_path]
    subprocess.run(cmd, capture_output=True, text=True, timeout=120)
    if not os.path.exists(out_png) or os.path.getsize(out_png) < 1000:
        raise RuntimeError("Chrome did not produce %s" % out_png)
    return out_png


def _font_face(brand):
    font_file = brand.get("font_file")
    family = brand.get("font_family", "Cairo")
    if font_file and os.path.exists(font_file):
        return ("@font-face{font-family:%s;src:url('file://%s');font-weight:200 900;}"
                % (family, os.path.abspath(font_file)))
    return ""


def background_html(brand, width, height):
    bg = brand.get("bg", "#F2E7D5")
    bg2 = brand.get("bg_alt", "#E8D8BE")
    accent = brand.get("accent", "#C9A227")
    font_css = _font_face(brand)
    return """<!doctype html><html><head><meta charset="utf-8"><style>
%(font)s
html,body{margin:0;width:%(w)dpx;height:%(h)dpx;overflow:hidden;}
body{background:radial-gradient(circle at 50%% 32%%, %(bg)s 0%%, %(bg2)s 62%%, #dcc8a8 100%%);
     position:relative;}
body:before{content:"";position:absolute;inset:0;
  background-image:linear-gradient(90deg, rgba(201,162,39,.10) 1px, transparent 1px),
                   linear-gradient(0deg, rgba(201,162,39,.10) 1px, transparent 1px);
  background-size:90px 90px;opacity:.55;}
body:after{content:"";position:absolute;inset:44px;border:2px solid %(accent)s;opacity:.45;border-radius:6px;}
</style></head><body></body></html>""" % dict(font=font_css, w=width, h=height, bg=bg, bg2=bg2, accent=accent)


CLEAN_CSS = """
html,body{margin:0;width:%(w)dpx;height:%(h)dpx;background:transparent;overflow:hidden;}
*{box-sizing:border-box;}
.wrap{position:absolute;inset:0;display:flex;align-items:center;justify-content:center;
  padding:0 90px 240px;}
.line{font-family:%(family)s,sans-serif;color:%(ink)s;font-size:%(size)dpx;
  line-height:1.42;text-align:center;direction:rtl;font-weight:%(weight)d;
  text-shadow:0 2px 0 rgba(255,255,255,.35);}
.track{position:absolute;left:90px;right:90px;bottom:210px;height:3px;
  background:rgba(74,46,27,.14);border-radius:2px;}
.fill{height:3px;background:%(accent)s;border-radius:2px;width:%(bar).2f%%;}
.frame{position:absolute;inset:40px;border:1px solid %(accent)s;opacity:.35;}
"""

CARD_CSS = """
html,body{margin:0;width:%(w)dpx;height:%(h)dpx;background:transparent;overflow:hidden;}
*{box-sizing:border-box;}
.card{position:absolute;left:64px;right:64px;bottom:%(bottom)dpx;
  background:%(card_bg)s;border:2px solid %(accent)s;border-radius:30px;
  padding:46px 44px 52px;font-family:%(family)s,sans-serif;color:%(ink)s;
  font-size:%(size)dpx;line-height:1.5;text-align:center;direction:rtl;
  font-weight:%(weight)d;box-shadow:0 14px 40px rgba(74,46,27,.18);}
.wm{position:absolute;left:0;right:0;top:150px;text-align:center;font-family:%(family)s,sans-serif;
  font-size:30px;letter-spacing:6px;color:%(ink)s;opacity:.5;direction:ltr;font-weight:600;}
.counter{position:absolute;left:0;right:0;top:210px;text-align:center;font-family:%(family)s,sans-serif;
  font-size:26px;color:%(accent)s;opacity:.9;letter-spacing:2px;direction:ltr;font-weight:700;}
.track{position:absolute;left:64px;right:64px;bottom:340px;height:6px;background:rgba(74,46,27,.16);border-radius:3px;}
.fill{height:6px;background:%(accent)s;border-radius:3px;width:%(bar).2f%%;}
.frame{position:absolute;inset:44px;border:2px solid %(accent)s;opacity:.75;border-radius:6px;}
"""


def caption_html(text, brand, width, height, progress=0.0, counter=None):
    """One transparent 1080x1920 overlay.

    style="clean" (default): large centred text straight on the brand background,
    thin gold progress bar, nothing else.
    style="card": caption in a cream card, with optional watermark and counter.
    """
    style = brand.get("card_style", "clean")
    ink = brand.get("ink", "#4A2E1B")
    accent = brand.get("accent", "#C9A227")
    font_css = _font_face(brand)
    family = brand.get("font_family", "Cairo")
    bar = max(0.0, min(1.0, progress)) * 100
    body = text.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")

    if style == "clean":
        size = brand.get("clean_font_size", brand.get("font_size", 88))
        weight = brand.get("font_weight", 800)
        css = CLEAN_CSS % dict(w=width, h=height, ink=ink, accent=accent, family=family,
                               size=size, weight=weight, bar=bar)
        frame = '<div class="frame"></div>' if brand.get("frame", False) else ""
        return ("<!doctype html><html><head><meta charset=\"utf-8\"><style>%s%s</style></head><body>"
                "%s<div class=\"wrap\"><div class=\"line\">%s</div></div>"
                "<div class=\"track\"><div class=\"fill\"></div></div></body></html>"
                % (font_css, css, frame, body))

    card_bg = brand.get("card_bg", "rgba(255,250,240,.94)")
    size = brand.get("font_size", 74)
    weight = brand.get("font_weight", 800)
    bottom = brand.get("card_bottom", 430)
    wm_html = '<div class="wm">%s</div>' % brand["watermark"] if brand.get("watermark") else ""
    counter_html = '<div class="counter">%s</div>' % counter if counter else ""
    css = CARD_CSS % dict(w=width, h=height, ink=ink, accent=accent, card_bg=card_bg, family=family,
                          size=size, weight=weight, bottom=bottom, bar=bar)
    return ("<!doctype html><html><head><meta charset=\"utf-8\"><style>%s%s</style></head><body>"
            "<div class=\"frame\"></div>%s%s<div class=\"card\">%s</div>"
            "<div class=\"track\"><div class=\"fill\"></div></div></body></html>"
            % (font_css, css, wm_html, counter_html, body))
