#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
assets.py - build-time asset helper for KeyAxis. NOT shipped with the app and
NOT needed to run it. Two jobs:

  1) cutout <in.jpg> <out.png>   - strip the background from a product photo
                                   (DeepAI background-remover) -> transparent PNG
  2) gen "<prompt>" <out.png>    - text-to-image (DeepAI text2img)
  3) embed <file> [--var NAME]   - print a data: URI for pasting into ui.html

Everything the app ships is embedded as a base64 data: URI inside ui.html, so the
running app NEVER makes a network call and needs no asset files on disk.

The API key is read from secrets.json (gitignored) or $DEEPAI_API_KEY.
"""
import base64
import json
import mimetypes
import os
import sys

try:
    import requests
except ImportError:
    sys.exit("pip install requests")

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ASSETS = os.path.join(ROOT, "assets")


def _key():
    k = os.environ.get("DEEPAI_API_KEY")
    if k:
        return k.strip()
    try:
        with open(os.path.join(ROOT, "secrets.json"), "r", encoding="utf-8") as f:
            k = json.load(f).get("deepai_api_key")
        if k:
            return k.strip()
    except Exception:
        pass
    sys.exit("No API key: set DEEPAI_API_KEY or add deepai_api_key to secrets.json")


def _post(endpoint, files=None, data=None):
    r = requests.post("https://api.deepai.org/api/" + endpoint,
                      files=files, data=data,
                      headers={"api-key": _key()}, timeout=180)
    if r.status_code != 200:
        sys.exit("DeepAI %s failed (HTTP %s): %s" % (endpoint, r.status_code, r.text[:400]))
    try:
        out = r.json().get("output_url")
    except Exception:
        sys.exit("DeepAI returned non-JSON: " + r.text[:400])
    if not out:
        sys.exit("DeepAI returned no output_url: " + r.text[:400])
    return out


def _download(url, dest):
    os.makedirs(os.path.dirname(dest) or ".", exist_ok=True)
    r = requests.get(url, timeout=180)
    r.raise_for_status()
    with open(dest, "wb") as f:
        f.write(r.content)
    print("  -> %s (%.1f KB)" % (dest, len(r.content) / 1024.0))
    return dest


def cutout(src, dest):
    """Background-remove a product photo into a transparent PNG."""
    if not os.path.exists(src):
        sys.exit("Not found: " + src)
    print("Cutting out background: %s" % src)
    with open(src, "rb") as fh:
        url = _post("background-remover", files={"image": fh})
    return _download(url, dest)


def gen(prompt, dest, **extra):
    """Text-to-image."""
    print("Generating: %s" % prompt[:90])
    data = {"text": prompt}
    data.update({k: str(v) for k, v in extra.items()})
    url = _post("text2img", data=data)
    return _download(url, dest)


def embed(path, var=None):
    """Print a data: URI (optionally as a JS const) for pasting into ui.html."""
    mime = mimetypes.guess_type(path)[0] or "image/png"
    with open(path, "rb") as f:
        b64 = base64.b64encode(f.read()).decode("ascii")
    uri = "data:%s;base64,%s" % (mime, b64)
    if var:
        print("const %s = %r;" % (var, uri))
    else:
        print(uri)
    return uri


if __name__ == "__main__":
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    cmd = sys.argv[1]
    if cmd == "cutout" and len(sys.argv) >= 4:
        cutout(sys.argv[2], sys.argv[3])
    elif cmd == "gen" and len(sys.argv) >= 4:
        gen(sys.argv[2], sys.argv[3])
    elif cmd == "embed" and len(sys.argv) >= 3:
        var = None
        if "--var" in sys.argv:
            var = sys.argv[sys.argv.index("--var") + 1]
        embed(sys.argv[2], var)
    else:
        sys.exit(__doc__)
