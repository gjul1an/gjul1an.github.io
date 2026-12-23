---
title: How I made this blog
date: 2026-12-23
section: projects
project: blog
tags: coding, AI
---
I've always wanted to have a blog. I love writing and keeping a blog allows me to write about anything I want! To me, it's also necessary to have a place where I can talk about my projects, so I don't fill their READMEs with unnecessary stuff.

A few months ago, I discovered that you could make your own page from a GitHub repository. I loved the idea and promptly experimented a bit with it. I was already familiar with Markdown, but figuring out how to use Jekyll to customize my page made me lose interest and I put the project aside again.

Now, in December, I realized I could just let a large language model generate me a personalized blog page. So that's what I did.

## Vibecoding the page
The first version of this blog was entirely vibecoded[^1] in one go by Claude Sonnet 5.6.

First, I roughly described what I wanted and told it to ask me questions.

> 1. Ask me 10-20 questions to create a more accurate result for the following prompt:
> 2. Create a .zip file containing the folders for a website that can be deployed with github pages.
> 3. Known requirements:  
>     a. going to be blog-style, mostly text-based posts  
>     b. posts should be able to have tags (every tag should have a page automatically showing all posts with that tag)  

It asked me 16 questions about my blog's purpose and setup, writing posts, design, and navigation and features. Upon answering them, I received my .zip file with the [functioning code](https://github.com/gjul1an/gjul1an.github.io/commit/ec6ef644b78462b4da2494bbe28332e7e85d10ac).

I deliberately didn't try to create a page with all the features I want, because a) I knew vibecoding is the least frustrating when the instructions are (somewhat) simple and the output small enough that understanding it within a few minutes is still feasible[^2], and b) I haven't found out what kind of features I exactly wanted[^3].

I was pleasantly surprised by the result. I love that I can write my posts in Markdown or upload my Jupyter Notebooks. Also, as someone who has once gotten a 1200-line HTML file from an LLM, I am astonished how simple the whole thing is. The file where "code magic" transforms my collection of Markdown files into a functioning blog page (`build.py`) has less than 200 lines of code.

### Understanding how it works
The `content/` folder contains the documents for the page (Markdown and Jupyter Notebooks), sorted into `posts/` (actual blog posts) and `pages` (pages such as the home page, about and contact sections).

`static/` contains the images for the posts (`img/`) and the CSS file to adjust the style of the whole page.

The `deploy.yml` file inside of `.github/workflows` creates a workflow for GitHub Pages to assemble the page according to `build.py` and deploy it to the blog you're likely reading this on, just like I do when I run `python build.py && python -m http.server -d _site` locally.

#### `build.py`
I have to admit, despite the file being relatively short, I had trouble making it make sense to me, as I had never used Python to work with Markdown and HTML. So I simply used an LLM to [make it more readable](https://github.com/gjul1an/gjul1an.github.io/commit/785cdf1933fca2c782699cb63d20e39a58628811?diff=split) (add appropriate spacing, comments and docstrings). And now it's pretty self-explanatory.

When run the program, the `build()` function gets called, which:

- creates a new empty `_site/` folder with the content of `static/`
- loads posts and pages and converts the pages to HTML
- builds the Home, About and Contact pages
- creates one HTML page per post
- adds the posts to the corresponding sections
- groups the posts by project, year and tag
	- uses that to build the Project, Archive and Tag page
- creates the search page

## Customizations
I quickly realized I wanted more sections than just Projects and Opinions, namely one for learning notes and one for other stuff. Due to the simple structure of the `build.py`, I quickly figured out myself where to edit the file to create those additional sections and make them work for posts in those sections.

For the Projects page, I wanted the posts to be sorted by project, so I prompted Claude to give me a code snippet for this. Then I [added that](https://github.com/gjul1an/gjul1an.github.io/commit/b05c60ddb649fee4719950d865dfaff54eb9f285) to the `build.py` file.

## Future considerations
Making this blog is an ongoing project, and I'm sure with continued use new needs will surface, and with those needs, the blog will be changed again.

One adjustment I can see coming is to **limit the number of posts shown** under each project in the Projects section or even changing the projects section to only contain a list of links to each project's own section, where its posts are listed.

I could also see the amount of tags growing to a point where additional structure might be needed, for example **hierarchical tags** or something similar.

Another feature I would certainly like is to have an attribute at the top of the article **indicating how long the article** is (e.g. "918 words" or "8 min. read" or both).

---

Overall I'm pretty satisfied with how it turned out. It's not perfect, but it serves its purpose well and offers the flexibility for me to change it however I want.


[^1]: To me, vibecoding is when you let AI do all of the coding. Coding with AI (or other descriptions) is when you use AI as a tool to code, e.g. by letting it rewrite your code, asking for a specific code snippet while you handle the architecture etc. 

[^2]: I have no doubts AI will be able to smoothly handle more and more complex tasks, but I have made negative experiences with faulty output that made me want to pull my hair out. I also like understanding what AI made, especially if I am going to use it and take responsibility for it.

[^3]: Since I never had a blog in the past, it would've been pointless to overly analyze my requirements, as some are only found out by trying out different stuff.