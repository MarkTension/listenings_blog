#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.11"
# ///
"""
Download every externally hosted image in content/ into static/images/covers/
and rewrite the markdown to point at our own copy, so covers can't break when
Blogger/Bandcamp/etc. move things around.

    uv run tools/localize_images.py          # all posts
    uv run tools/localize_images.py --dry    # only show what would change

Safe to re-run: images that are already local are skipped. New posts with an
external image URL get picked up the next time you run it.

Blogger thumbnails are fetched at a larger size (s1200) so social previews look
sharp. A broken `blob:` image linked to a Spotify album is replaced with the
cover Spotify's public oEmbed endpoint gives for that album.
"""

import argparse
import json
import re
import sys
import unicodedata
import urllib.parse
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CONTENT = ROOT / "content"
COVERS = ROOT / "static" / "images" / "covers"
UA = {"User-Agent": "Mozilla/5.0 (compatible; listenings-image-localizer)"}

# [![alt](src)](link)  or  ![alt](src)
IMG = re.compile(r"(\[)?!\[((?:[^\]\\]|\\.)*)\]\(([^)\s]+)\)(?:\s*\]\(([^)\s]+)\))?")
EXT = {"image/jpeg": ".jpg", "image/png": ".png", "image/webp": ".webp", "image/gif": ".gif"}


def fetch(url):
    with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=30) as r:
        return r.read(), r.headers.get_content_type()


def bigger(url):
    # Blogger encodes the size in a path segment: /s320/, /w320-h320/, ...
    if "googleusercontent.com" in url:
        return re.sub(r"/(?:s\d+|w\d+-h\d+)(?:-[a-z]+)?/", "/s1200/", url, count=1)
    return url


def spotify_cover(link):
    data, _ = fetch("https://open.spotify.com/oembed?url=" + urllib.parse.quote(link, safe=""))
    return json.loads(data)["thumbnail_url"]


def localize(path, dry):
    text = path.read_text(encoding="utf-8")
    # ASCII file names: accented names break on some servers (NFC vs NFD).
    slug = unicodedata.normalize("NFKD", path.stem).encode("ascii", "ignore").decode()
    count = 0

    def replace(m):
        nonlocal count
        src, link = m.group(3), m.group(4)
        if src.startswith("/"):
            return m.group(0)
        count += 1
        n = "" if count == 1 else f"-{count}"
        try:
            if src.startswith("blob:"):
                if not (link and "open.spotify.com/album" in link):
                    print(f"  {path.name}: broken blob image without a Spotify link, left alone")
                    return m.group(0)
                url = spotify_cover(link)
            else:
                url = bigger(src)
            if dry:
                print(f"  {path.name}: {url[:90]}")
                return m.group(0)
            try:
                data, ctype = fetch(url)
            except Exception:
                if url == src:
                    raise
                data, ctype = fetch(src)  # bigger size not available, take the original
            ext = EXT.get(ctype) or Path(urllib.parse.urlparse(url).path).suffix.lower() or ".jpg"
            name = f"{slug}{n}{ext}"
            (COVERS / name).write_bytes(data)
            print(f"  {path.name}: saved {name} ({len(data) // 1024} KB)")
        except Exception as e:
            print(f"  {path.name}: FAILED {src[:80]} ({e})", file=sys.stderr)
            return m.group(0)
        local = f"/images/covers/{name}"
        whole = m.group(0)
        return whole.replace(src, local, 1)

    new = IMG.sub(replace, text)
    if new != text and not dry:
        path.write_text(new, encoding="utf-8")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dry", action="store_true")
    args = ap.parse_args()
    COVERS.mkdir(parents=True, exist_ok=True)
    for path in sorted(CONTENT.rglob("*.md")):
        localize(path, args.dry)


if __name__ == "__main__":
    main()
