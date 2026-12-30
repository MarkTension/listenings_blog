#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.11"
# dependencies = ["markdown==3.11.3", "jinja2==3.1.6"]
# ///
"""
Tell search engines (Bing, which also feeds ChatGPT search, plus Yandex, Seznam,
Naver...) which pages changed, via IndexNow. Runs in GitHub Actions after deploy.

    uv run tools/indexnow.py --since <git-sha>   # pages whose markdown changed since that commit
    uv run tools/indexnow.py --all               # every page (first time, or after a site-wide change)
    uv run tools/indexnow.py --all --dry         # only print the URLs

If any post changed, the home page, sitemap-style listings and llms.txt are sent too.
"""

import argparse
import json
import subprocess
import sys
import tomllib
import urllib.request
from pathlib import Path
from urllib.parse import quote

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
import build  # noqa: E402  (reuse the site's own idea of which pages exist and their URLs)


def changed_files(since):
    if not since or set(since) == {"0"}:
        return None  # first push of a branch: no "before" commit
    try:
        out = subprocess.run(
            ["git", "diff", "--name-only", since, "HEAD", "--", "content", "templates", "site.toml"],
            cwd=ROOT, check=True, capture_output=True, text=True,
        ).stdout
    except subprocess.CalledProcessError:
        return None  # commit not available (e.g. force push): fall back to everything
    return {ROOT / line for line in out.splitlines() if line}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--since")
    ap.add_argument("--all", action="store_true")
    ap.add_argument("--dry", action="store_true")
    args = ap.parse_args()

    config = tomllib.loads((ROOT / "site.toml").read_text(encoding="utf-8"))
    key = config.get("indexnow_key")
    if not key:
        sys.exit("no indexnow_key in site.toml")
    base = config["base_url"].rstrip("/")
    posts, pages = build.load_content()
    everything = posts + pages

    changed = None if args.all else changed_files(args.since)
    if changed is None:
        selected = everything
    elif any(p.parts[0] == "templates" or p.name == "site.toml" for p in (c.relative_to(ROOT) for c in changed)):
        selected = everything  # layout change touches every page
    else:
        selected = [p for p in everything if p.source.resolve() in {c.resolve() for c in changed}]

    urls = [p.url for p in selected]
    if any(p in posts for p in selected):
        urls += ["/", "/posts/", "/author/", "/llms.txt"]
        urls += sorted({p.author_url for p in selected if p in posts and p.author_url})
    urls = [base + quote(u) for u in dict.fromkeys(urls)]

    if not urls:
        print("indexnow: nothing changed")
        return
    print(f"indexnow: {len(urls)} url(s)")
    for u in urls:
        print("  " + u)
    if args.dry:
        return

    body = json.dumps({
        "host": base.split("://", 1)[1],
        "key": key,
        "keyLocation": f"{base}/{key}.txt",
        "urlList": urls[:10000],
    }).encode()
    req = urllib.request.Request(
        "https://api.indexnow.org/indexnow", data=body,
        headers={"Content-Type": "application/json; charset=utf-8"},
    )
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            print(f"indexnow: HTTP {r.status}")
    except urllib.error.HTTPError as e:
        # Don't fail the deploy over this; 403 usually means the key file isn't live yet.
        print(f"indexnow: HTTP {e.code} {e.read().decode(errors='replace')[:200]}")


if __name__ == "__main__":
    main()
