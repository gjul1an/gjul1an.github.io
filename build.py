#!/usr/bin/env python3
"""Static site generator for the blog.

Reads the Markdown files and Jupyter notebooks in ``content/``, copies the
assets in ``static/`` and writes the finished website to ``_site/``.

Usage:
    python build.py
"""

import html
import json
import re
import shutil
from collections import defaultdict
from datetime import date
from pathlib import Path

import markdown
from pygments.formatters import HtmlFormatter

# Paths
ROOT = Path(__file__).parent
OUT = ROOT / "_site"

# Site settings
SITE, AUTHOR = "Julian's Thoughts", "Julian"
NAV = [
    "Projects",
    "Learning-Notes",
    "Opinion",
    "Other",
    "Archive",
    "Tags",
    "Search",
    "About",
    "Contact",
]

# KaTeX renders the LaTeX maths in the browser.
KATEX = "https://cdn.jsdelivr.net/npm/katex@0.16.11/dist"

# Short alias for escaping text before inserting it into HTML.
esc = html.escape

# Search page: an input field and the script that filters search.json.
SEARCH = """<h1>Search</h1><input id="q" type="search" placeholder="Search posts" aria-label="Search posts" autofocus>
<ul id="results"></ul><script>
fetch('/search.json').then(r => r.json()).then(posts => {
  const run = () => {
    const words = q.value.toLowerCase().split(/\\s+/).filter(Boolean);
    const hits = words.length ? posts.filter(p => words.every(w => p.text.includes(w))) : [];
    results.replaceChildren(...hits.map(p => {
      const li = document.createElement('li'), a = document.createElement('a');
      a.href = p.url; a.textContent = p.title; li.append(a); return li;
    }));
    if (words.length && !hits.length) results.textContent = 'No posts match.';
  };
  q.oninput = run; run();
});
</script>"""  # noqa: E501


def md(text):
    """Convert a Markdown string to HTML."""
    return markdown.markdown(
        text,
        extensions=[
            "footnotes",
            "tables",
            "attr_list",
            "pymdownx.superfences",  # fenced code blocks
            "pymdownx.highlight",  # syntax highlighting
            "pymdownx.arithmatex",  # LaTeX maths
        ],
        extension_configs={"pymdownx.arithmatex": {"generic": True}},
    )


def front(text):
    """Split 'key: value' front matter from the body.

    Return a (metadata dict, body) tuple. If there is no front matter,
    the dict is empty and the body is the unchanged text.
    """
    # Group 1 is between the two '---' lines, group 2 is everything after.
    m = re.match(r"\s*---\n(.*?)\n---(.*)", text, re.S)
    if not m:
        return {}, text

    # Split at the first colon only, so values may contain colons.
    pairs = (line.split(":", 1) for line in m[1].splitlines() if ":" in line)
    return {k.strip(): v.strip() for k, v in pairs}, m[2]


def join(value):
    """Return notebook text, stored as a string or list, as one string."""
    return value if isinstance(value, str) else "".join(value)


def notebook(path):
    """Convert a notebook (with its saved outputs) to Markdown.

    The first cell must hold the front matter. Return a
    (metadata dict, Markdown body) tuple.
    """
    cells = json.loads(path.read_text(encoding="utf-8"))["cells"]
    meta, parts = front(join(cells[0]["source"]))[0], []

    for cell in cells[1:]:
        src = join(cell["source"])

        if cell["cell_type"] == "markdown":
            parts.append(src)

        elif cell["cell_type"] == "code":
            parts.append(f"~~~~python\n{src}\n~~~~")

            # Add the saved outputs, preferring the richest format.
            for o in cell.get("outputs", []):
                data = o.get("data", {})
                if "image/png" in data:
                    parts.append(
                        '<p><img alt="Notebook output" '
                        'src="data:image/png;base64,'
                        f'{join(data["image/png"]).strip()}"></p>'
                    )
                elif "image/svg+xml" in data or "text/html" in data:
                    parts.append(
                        '<div class="output">'
                        f'{join(data.get("image/svg+xml") or data["text/html"])}'  # noqa: E501
                        '</div>'
                    )
                elif text := join(o.get("text") or data.get("text/plain", "")):
                    parts.append(f'<pre class="output">{esc(text)}</pre>')

    return meta, "\n\n".join(parts)


def load_posts():
    """Load all published posts, sorted from newest to oldest."""
    posts = []
    for path in (ROOT / "content/posts").iterdir():
        if path.suffix == ".md":
            meta, body = front(path.read_text(encoding="utf-8"))
        elif path.suffix == ".ipynb":
            meta, body = notebook(path)
        else:
            continue

        if meta.get("draft") == "true":
            continue

        if not {"title", "date"} <= meta.keys():
            raise SystemExit(
                f"{path.name}: front matter needs a title and a date"
            )

        # A set removes duplicate tags.
        tags = {
            t.strip().lower()
            for t in meta.get("tags", "").split(",")
            if t.strip()
        }
        
        body_html = md(body)

        # Count prose only: drop code, outputs, styles and display maths.
        prose = re.sub(
            r'<(pre|style)\b.*?</\1>|<div class="arithmatex">.*?</div>',
            " ", body_html, flags=re.S,
        )
        words = len(html.unescape(re.sub(r"<[^>]+>", " ", prose)).split())

        posts.append({
            **meta,
            "date": date.fromisoformat(meta["date"]),
            "tags": sorted(tags),
            "url": f"/posts/{path.stem}/",
            "body": body_html,
            "words": words,
            "minutes": max(1, round(words / 200)),
        })

    posts.sort(key=lambda p: p["date"], reverse=True)

    # Number the posts so that the oldest one is [1].
    for i, p in enumerate(posts):
        p["n"] = len(posts) - i
    return posts


def slug(tag):
    """Turn a name into a string that is safe to use in a URL."""
    # Keeps "c", "c++" and "c#" distinct.
    tag = tag.replace("+", "p").replace("#", "sharp")
    return re.sub(r"[^\w]+", "-", tag).strip("-")


def tag_links(tags):
    """Return HTML links to the pages of the given tags."""
    return " ".join(
        f'<a class="tag" href="/tags/{slug(t)}/">{esc(t)}</a>' for t in tags
    )


def listing(posts):
    """Return an HTML list of posts with their dates and tags."""
    if not posts:
        return "<p>Nothing here yet.</p>"
    return '<ul class="posts">' + "".join(
        f'<li><span class="n">[{p["n"]}]</span><div>'
        f'<a href="{p["url"]}">{esc(p["title"])}</a>'
        f'<p class="meta"><time>{p["date"]}</time> '
        f'{tag_links(p["tags"])}</p></div></li>'
        for p in posts
    ) + "</ul>"


def page(url, title, body):
    """Wrap a body in the shared layout and write it to the output folder.

    A url ending in ".html" is used as the file name. Any other url
    becomes a folder containing index.html.
    """
    nav = "".join(f'<a href="/{n.lower()}/">{n}</a>' for n in NAV)

    # Load the KaTeX scripts only on pages that contain maths.
    math = (
        f'<script defer src="{KATEX}/katex.min.js"></script>'
        f'<script defer src="{KATEX}/contrib/auto-render.min.js" '
        'onload="renderMathInElement(document.body)"></script>'
    ) if 'class="arithmatex"' in body else ""

    target = OUT / url.strip("/")
    if not url.endswith(".html"):
        target = target / "index.html"
    target.parent.mkdir(parents=True, exist_ok=True)

    target.write_text(
        '<!doctype html><html lang="en"><head><meta charset="utf-8">'
        '<meta name="viewport" '
        'content="width=device-width, initial-scale=1">'
        '<meta name="color-scheme" content="dark">'
        f'<title>{esc(title)} | {SITE}</title>'
        f'<link rel="stylesheet" href="{KATEX}/katex.min.css">'
        f'<link rel="stylesheet" href="/style.css">{math}</head>'
        f'<body><header><a class="brand" href="/">{SITE}</a>'
        f'<nav>{nav}</nav></header>'
        f'<main>{body}</main>'
        '<footer>Built with Python. Q.E.D.</footer></body></html>',
        encoding="utf-8",
    )


def build():
    """Generate the whole website from scratch."""
    # Start with a clean output folder containing the static files.
    shutil.rmtree(OUT, ignore_errors=True)
    shutil.copytree(ROOT / "static", OUT)

    posts = load_posts()
    pages = {
        name: md(
            (ROOT / f"content/pages/{name}.md").read_text(encoding="utf-8")
        )
        for name in ("home", "about", "contact")
    }

    # Home, About and Contact
    page(
        "/",
        "Home",
        pages["home"] + "<h2>Recent posts</h2>" + listing(posts[:5]),
    )
    for name in ("about", "contact"):
        page(f"/{name}/", name.title(), pages[name])

    # One page per post
    for p in posts:
        page(
            p["url"],
            p["title"],
            f'<article><h1>{esc(p["title"])}</h1>'
            f'<p class="meta">By {esc(p.get("author", AUTHOR))}, '
            f'<time>{p["date"]}</time> {tag_links(p["tags"])}</p>'
            f'<p class="meta">{p["words"]} words · '
            f'{p["minutes"]} min read</p>'
            f'{p["body"]}<p class="qed">∎</p></article>',
        )

    # Section pages
    for section in ("learning-notes", "other", "opinion"):
        page(
            f"/{section}/",
            section.title(),
            f"<h1>{section.title()}</h1>"
            + listing([p for p in posts if p.get("section") == section]),
        )

    # Projects page, grouped by the "project" attribute
    projects = defaultdict(list)
    for p in posts:
        if p.get("section") == "projects":
            projects[p.get("project", "other").lower()].append(p)

    # False sorts before True, so "other" ends up last
    groups = sorted(projects.items(), key=lambda item: item[0] == "other")
    page(
        "/projects/",
        "Projects",
        "<h1>Projects</h1>" + "".join(
            f'<h2 id="{slug(name)}">'
            f'{esc(name.replace("-", " ").capitalize())}</h2>{listing(ps)}'
            for name, ps in groups
        ),
    )

    # Group the posts by year and by tag.
    years, tags = defaultdict(list), defaultdict(list)
    for p in posts:
        years[p["date"].year].append(p)
        for t in p["tags"]:
            tags[t].append(p)

    # Archive page
    page(
        "/archive/",
        "Archive",
        "<h1>Archive</h1>"
        + "".join(f"<h2>{y}</h2>{listing(ps)}" for y, ps in years.items()),
    )

    # Tag overview, then one page per tag
    page(
        "/tags/",
        "Tags",
        '<h1>Tags</h1><ul class="cloud">' + "".join(
            f"<li>{tag_links([t])} <span>×{len(ps)}</span></li>"
            for t, ps in sorted(tags.items())
        ) + "</ul>",
    )
    for t, ps in tags.items():
        page(
            f"/tags/{slug(t)}/",
            t,
            f"<h1>Tagged “{esc(t)}”</h1>{listing(ps)}",
        )

    # Search and error pages
    page("/search/", "Search", SEARCH)
    page(
        "/404.html",
        "Not found",
        '<h1>Proof not found</h1><p>This page does not exist. '
        '<a href="/">Go to the home page</a>.</p>',
    )

    # Search index: the lowercased plain text of every post
    (OUT / "search.json").write_text(
        json.dumps([
            {
                "title": p["title"],
                "url": p["url"],
                "text": " ".join([
                    p["title"],
                    *p["tags"],
                    # Strip the HTML tags from the body.
                    html.unescape(re.sub(r"<[^>]+>", " ", p["body"])),
                ]).lower(),
            }
            for p in posts
        ]),
        encoding="utf-8",
    )

    print(f"Built {len(posts)} posts into {OUT.name}/")


if __name__ == "__main__":
    build()
