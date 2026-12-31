import os, shutil, subprocess


def which(name):
    return shutil.which(name)


def run(cmd, check=True):
    p = subprocess.run(cmd, capture_output=True, text=True)
    if check and p.returncode != 0:
        raise RuntimeError("command failed: %s\n%s" % (" ".join(cmd[:6]), p.stderr[-2000:]))
    return p


def probe_duration(path):
    p = run(["ffprobe", "-v", "error", "-show_entries", "format=duration",
             "-of", "csv=p=0", path])
    return float(p.stdout.strip())


def ensure_dir(p):
    os.makedirs(p, exist_ok=True)
    return p
