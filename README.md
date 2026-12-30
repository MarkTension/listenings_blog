# Listenings

The blog at https://www.listenings.nl, built by a ~250 line Python script (`build.py`).
No Hugo, no theme: the HTML templates and the CSS are all here and all yours.

## Writing a post

Add a markdown file to `content/posts/` and push to `main`. GitHub Actions builds and deploys it.

```
+++
date = '2026-11-15T12:00:00+01:00'
draft = false
title = "Artist - Album"
description = "Artist - Album: An album recommendation by Mark on why to listen to this album back-to-back."
author = 'Mark'
+++

[![](cover-image-url)](spotify-url)

Your text...
```

Or let the script create it for you: `uv run build.py new "Artist - Album" --author Mark`

- **Cover images:** paste any image URL; then run `uv run tools/localize_images.py` to copy it
  into `static/images/covers/` so it can't break later. (The build reminds you if you forget.)
- **Description:** replace the template sentence with one real sentence about the album if you can.
  If you leave the template, the meta description is generated from the first lines of the post.
- `draft = true` hides the post. So does a date in the future (until a build runs after that date).
- The first image in the post is used as the thumbnail on the home page.
- `{{< mailchimp >}}` inserts `partials/mailchimp.html`. Any file in `partials/` works this way.

## Previewing locally

```
uv run build.py serve            # http://localhost:8000, rebuilds when you save
uv run build.py serve --drafts   # also show drafts and future posts
```

The dependencies are declared at the top of `build.py`; uv installs them automatically.

## Where things are

| What                          | Where                         |
|-------------------------------|-------------------------------|
| Site title, menu, redirects   | `site.toml`                   |
| All styling                   | `style.css`                   |
| Page layout (header, footer)  | `templates/base.html`         |
| Home page                     | `templates/home.html`         |
| Post card on home page        | `templates/_card.html`        |
| A single post                 | `templates/post.html`         |
| Manifesto and other pages     | `templates/page.html`         |
| Images, favicon, CNAME        | `static/` (copied as-is)      |
| SEO: titles, structured data  | `templates/base.html`         |
| Overview for LLMs             | `templates/llms.txt`          |

Templates are plain HTML with [Jinja](https://jinja.palletsprojects.com/templates/) tags:
`{{ page.title }}`, `{% for post in posts %}...{% endfor %}`, `{% if ... %}`.

## SEO & search engines

- Every post gets an "Artist – Album album recommendation" title, a unique meta description,
  alt text on the cover, and JSON-LD (Organization + WebSite + BlogPosting about a MusicAlbum).
- `/llms.txt` lists every review with a one-line summary, for LLMs and AI search.
- After each deploy, `tools/indexnow.py` pings IndexNow (Bing, which feeds ChatGPT search, and others)
  with the pages that changed. The key is `indexnow_key` in `site.toml`.
- Add our social profiles to `same_as` in `site.toml`.
