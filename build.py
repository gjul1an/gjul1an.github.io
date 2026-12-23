#!/usr/bin/env python3
"""Turns content/ and static/ into the website in _site/."""
import html, json, re, shutil
from collections import defaultdict
from datetime import date
from pathlib import Path

import markdown
from pygments.formatters import HtmlFormatter

ROOT = Path(__file__).parent
OUT = ROOT / "_site"
SITE, AUTHOR = "Julian's Thoughts", "Julian"
NAV = ["Projects", "Learning-Notes", "Opinion", "Other", "Archive", "Tags", "Search", "About", "Contact"]
KATEX = "https://cdn.jsdelivr.net/npm/katex@0.16.11/dist"
esc = html.escape


def md(text):
    return markdown.markdown(
        text,
        extensions=["footnotes", "tables", "attr_list", "pymdownx.superfences",
                    "pymdownx.highlight", "pymdownx.arithmatex"],
        extension_configs={"pymdownx.arithmatex": {"generic": True}})


def front(text):
    """Split 'key: value' front matter from the body."""
    m = re.match(r"\s*---\n(.*?)\n---(.*)", text, re.S)
    if not m:
        return {}, text
    pairs = (line.split(":", 1) for line in m[1].splitlines() if ":" in line)
    return {k.strip(): v.strip() for k, v in pairs}, m[2]


def join(value):
    return value if isinstance(value, str) else "".join(value)


def notebook(path):
    """Convert a notebook (with its saved outputs) to Markdown."""
    cells = json.loads(path.read_text(encoding="utf-8"))["cells"]
    meta, parts = front(join(cells[0]["source"]))[0], []
    for cell in cells[1:]:
        src = join(cell["source"])
        if cell["cell_type"] == "markdown":
            parts.append(src)
        elif cell["cell_type"] == "code":
            parts.append(f"~~~~python\n{src}\n~~~~")
            for o in cell.get("outputs", []):
                data = o.get("data", {})
                if "image/png" in data:
                    parts.append(f'<p><img alt="Notebook output" src="data:image/png;base64,{join(data["image/png"]).strip()}"></p>')
                elif "image/svg+xml" in data or "text/html" in data:
                    parts.append(f'<div class="output">{join(data.get("image/svg+xml") or data["text/html"])}</div>')
                elif text := join(o.get("text") or data.get("text/plain", "")):
                    parts.append(f'<pre class="output">{esc(text)}</pre>')
    return meta, "\n\n".join(parts)


def load_posts():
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
            raise SystemExit(f"{path.name}: front matter needs a title and a date")
        tags = {t.strip().lower() for t in meta.get("tags", "").split(",") if t.strip()}
        posts.append({**meta, "date": date.fromisoformat(meta["date"]),
                      "tags": sorted(tags), "url": f"/posts/{path.stem}/", "body": md(body)})
    posts.sort(key=lambda p: p["date"], reverse=True)
    for i, p in enumerate(posts):
        p["n"] = len(posts) - i
    return posts


def slug(tag):
    tag = tag.replace("+", "p").replace("#", "sharp")
    return re.sub(r"[^\w]+", "-", tag).strip("-")


def tag_links(tags):
    return " ".join(f'<a class="tag" href="/tags/{slug(t)}/">{esc(t)}</a>' for t in tags)


def listing(posts):
    if not posts:
        return "<p>Nothing here yet.</p>"
    return '<ul class="posts">' + "".join(
        f'<li><span class="n">[{p["n"]}]</span><div><a href="{p["url"]}">{esc(p["title"])}</a>'
        f'<p class="meta"><time>{p["date"]}</time> {tag_links(p["tags"])}</p></div></li>'
        for p in posts) + "</ul>"


def page(url, title, body):
    nav = "".join(f'<a href="/{n.lower()}/">{n}</a>' for n in NAV)
    math = (f'<script defer src="{KATEX}/katex.min.js"></script>'
            f'<script defer src="{KATEX}/contrib/auto-render.min.js" onload="renderMathInElement(document.body)"></script>'
            ) if 'class="arithmatex"' in body else ""
    target = OUT / url.strip("/")
    if not url.endswith(".html"):
        target = target / "index.html"
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(
        f'<!doctype html><html lang="en"><head><meta charset="utf-8">'
        f'<meta name="viewport" content="width=device-width, initial-scale=1">'
        f'<meta name="color-scheme" content="dark"><title>{esc(title)} | {SITE}</title>'
        f'<link rel="stylesheet" href="{KATEX}/katex.min.css"><link rel="stylesheet" href="/style.css">{math}</head>'
        f'<body><header><a class="brand" href="/">{SITE}</a><nav>{nav}</nav></header>'
        f'<main>{body}</main><footer>Built with Python. Q.E.D.</footer></body></html>', encoding="utf-8")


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
</script>"""


def build():
    shutil.rmtree(OUT, ignore_errors=True)
    shutil.copytree(ROOT / "static", OUT)
    with open(OUT / "style.css", "a") as css:
        css.write(HtmlFormatter(style="one-dark").get_style_defs(".highlight"))
    posts = load_posts()
    pages = {name: md((ROOT / f"content/pages/{name}.md").read_text(encoding="utf-8"))
             for name in ("home", "about", "contact")}

    page("/", "Home", pages["home"] + "<h2>Recent posts</h2>" + listing(posts[:5]))
    for name in ("about", "contact"):
        page(f"/{name}/", name.title(), pages[name])
    for p in posts:
        page(p["url"], p["title"],
             f'<article><h1>{esc(p["title"])}</h1><p class="meta">By {esc(p.get("author", AUTHOR))}, '
             f'<time>{p["date"]}</time> {tag_links(p["tags"])}</p>{p["body"]}<p class="qed">∎</p></article>')
    for section in ("learning-notes", "other", "opinion"):
        page(f"/{section}/", section.title(), f"<h1>{section.title()}</h1>"
             + listing([p for p in posts if p.get("section") == section]))

    projects = defaultdict(list)
    for p in posts:
        if p.get("section") == "projects":
            projects[p.get("project", "other").lower()].append(p)
    # False sorts before True, so "other" ends up last
    groups = sorted(projects.items(), key=lambda item: item[0] == "other")
    page("/projects/", "Projects", "<h1>Projects</h1>" + "".join(
        f'<h2 id="{slug(name)}">{esc(name.replace("-", " ").capitalize())}</h2>{listing(ps)}'
        for name, ps in groups))

    years, tags = defaultdict(list), defaultdict(list)
    for p in posts:
        years[p["date"].year].append(p)
        for t in p["tags"]:
            tags[t].append(p)
    page("/archive/", "Archive", "<h1>Archive</h1>"
         + "".join(f"<h2>{y}</h2>{listing(ps)}" for y, ps in years.items()))
    page("/tags/", "Tags", '<h1>Tags</h1><ul class="cloud">' + "".join(
        f"<li>{tag_links([t])} <span>×{len(ps)}</span></li>" for t, ps in sorted(tags.items())) + "</ul>")
    for t, ps in tags.items():
        page(f"/tags/{slug(t)}/", t, f"<h1>Tagged “{esc(t)}”</h1>{listing(ps)}")

    page("/search/", "Search", SEARCH)
    page("/404.html", "Not found", '<h1>Proof not found</h1><p>This page does not exist. <a href="/">Go to the home page</a>.</p>')
    (OUT / "search.json").write_text(json.dumps([{
        "title": p["title"], "url": p["url"],
        "text": " ".join([p["title"], *p["tags"], html.unescape(re.sub(r"<[^>]+>", " ", p["body"]))]).lower()
    } for p in posts]), encoding="utf-8")
    print(f"Built {len(posts)} posts into {OUT.name}/")


if __name__ == "__main__":
    build()
