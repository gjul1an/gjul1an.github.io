# Julian's Thoughts

source code for [my blog](https://gjul1an.github.io/)


## Preview locally
    pip install -r requirements.txt
    python build.py && python -m http.server -d _site

## Write a post
Add `content/posts/my-post.md` (the file name becomes the URL):

    ---
    title: My post
    date: 2027-01-05
    tags: python, maths
    section: projects      (or opinion; optional)
    draft: true            (optional, hides the post)
    ---
    Text, $inline maths$, $$display maths$$, code fences and footnotes[^1].

    [^1]: Like this.

Do not copy the notes in brackets. Put images in `static/img/` and link them as `/img/name.png`.

## Notebooks
Put the `.ipynb` in `content/posts/`. Its first cell must be a **raw** cell with the same front matter.
Saved outputs are published as they are (nothing is re-run), so run all cells and save first.
Interactive widgets and JavaScript plots may not work; attached or relative-path images need to move to `static/img/`.

## Edit the rest
Home, About and Contact text: `content/pages/`. Colours and fonts: `static/style.css`.