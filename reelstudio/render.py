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


def caption_html(text, brand, width, height, progress=0.0, counter=None):
    """One transparent 1080x1920 overlay: caption card + gold frame + progress bar."""
    ink = brand.get("ink", "#4A2E1B")
    accent = brand.get("accent", "#C9A227")
    card_bg = brand.get("card_bg", "rgba(255,250,240,.94)")
    size = brand.get("font_size", 74)
    weight = brand.get("font_weight", 800)
    bottom = brand.get("card_bottom", 430)
    watermark = brand.get("watermark", "")
    font_css = _font_face(brand)
    family = brand.get("font_family", "Cairo")
    wm_html = ""
    if watermark:
        wm_html = ('<div class="wm">%s</div>' % watermark)
    counter_html = ""
    if counter:
        counter_html = '<div class="counter">%s</div>' % counter
    bar_w = max(0.0, min(1.0, progress)) * 100
    return """<!doctype html><html><head><meta charset="utf-8"><style>
%(font)s
html,body{margin:0;width:%(w)dpx;height:%(h)dpx;background:transparent;overflow:hidden;}
*{box-sizing:border-box;}
.frame{position:absolute;inset:44px;border:2px solid %(accent)s;opacity:.75;border-radius:6px;}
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
</style></head><body>
<div class="frame"></div>
%(wm)s
%(counter)s
<div class="card">%(text)s</div>
<div class="track"><div class="fill"></div></div>
</body></html>""" % dict(font=font_css, w=width, h=height, ink=ink, accent=accent, card_bg=card_bg,
                         size=size, weight=weight, bottom=bottom, family=family,
                         bar=bar_w, wm=wm_html, counter=counter_html,
                         text=text.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;"))
