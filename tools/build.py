#!/usr/bin/env python3
"""Build the static blog from content/ into site/.

    python3 tools/build.py            # build published posts
    python3 tools/build.py --drafts   # also include posts marked "draft: yes"

Each post is content/posts/<slug>.html or content/posts/<slug>.md, beginning
with a front-matter block:

    ---
    title: My title
    date: 2026-12-03 09:30
    summary: One-sentence teaser shown on the index page and in the feed.
    image: images/lead.jpg          (optional lead image)
    image_alt: Description of it    (optional)
    image_title: Caption / credit   (optional; shown as a caption)
    draft: yes                      (optional)
    ---

The output file is site/<slug>.html. Markdown is converted with pandoc.
Standard library only (Python 3.7+).
"""
import argparse
import configparser
import html
import os
import re
import shutil
import subprocess
import sys
from datetime import datetime
from email.utils import format_datetime

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CONTENT = os.path.join(ROOT, "content")
TEMPLATES = os.path.join(ROOT, "templates")
SITE = os.path.join(ROOT, "site")

MONTHS = ["January", "February", "March", "April", "May", "June", "July",
          "August", "September", "October", "November", "December"]


def read(path):
    with open(path, encoding="utf-8") as f:
        return f.read()


def write(path, text):
    with open(path, "w", encoding="utf-8") as f:
        f.write(text)


def fill(template, values):
    """Replace {{name}} placeholders; unknown names are an error."""
    def sub(m):
        if m.group(1) not in values:
            raise KeyError("template placeholder {{%s}} has no value" % m.group(1))
        return values[m.group(1)]
    return re.sub(r"\{\{(\w+)\}\}", sub, template)


def esc(s):
    return html.escape(s, quote=True)


def parse_post(path):
    text = read(path)
    m = re.match(r"---\n(.*?)\n---\n", text, re.S)
    if not m:
        raise ValueError("%s: missing front matter (--- ... ---)" % path)
    meta = {}
    for line in m.group(1).splitlines():
        if line.strip() and not line.lstrip().startswith("#"):
            key, _, value = line.partition(":")
            meta[key.strip()] = value.strip()
    for required in ("title", "date"):
        if not meta.get(required):
            raise ValueError("%s: front matter needs '%s:'" % (path, required))
    try:
        meta["datetime"] = datetime.strptime(meta["date"], "%Y-%m-%d %H:%M")
    except ValueError:
        meta["datetime"] = datetime.strptime(meta["date"], "%Y-%m-%d")
    body = text[m.end():].strip()
    if path.endswith(".md"):
        body = markdown_to_html(body, path)
    meta["body"] = body
    meta["slug"] = os.path.splitext(os.path.basename(path))[0]
    if not meta.get("summary"):
        first = re.search(r"<p[^>]*>(.*?)</p>", body, re.S)
        meta["summary"] = re.sub(r"\s+", " ", html.unescape(
            re.sub(r"<[^>]+>", "", first.group(1)))).strip() if first else ""
    meta["draft"] = meta.get("draft", "").lower() in ("yes", "true", "1")
    return meta


def markdown_to_html(md, path):
    if not shutil.which("pandoc"):
        sys.exit("pandoc is needed to build Markdown posts (%s)" % path)
    r = subprocess.run(["pandoc", "--from", "markdown+smart", "--to", "html5"],
                       input=md.encode("utf-8"), stdout=subprocess.PIPE, check=True)
    return r.stdout.decode("utf-8").strip()


def display_date(d):
    return "%d %s %d" % (d.day, MONTHS[d.month - 1], d.year)


def check_images(post):
    """Warn about images referenced by a post that are not in content/images."""
    refs = re.findall(r'<img\b[^>]*\bsrc="([^"]+)"', post["body"])
    if post.get("image"):
        refs.append(post["image"])
    for src in refs:
        if src.startswith("images/") and not os.path.exists(os.path.join(CONTENT, src)):
            print("warning: %s refers to missing %s" % (post["slug"], src), file=sys.stderr)
        elif re.match(r"https?://", src):
            print("note: %s uses external image %s" % (post["slug"], src), file=sys.stderr)


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--drafts", action="store_true", help="include draft posts")
    args = ap.parse_args()

    cfg = configparser.ConfigParser(interpolation=None)
    cfg.read(os.path.join(ROOT, "config.ini"), encoding="utf-8")
    site = cfg["site"]
    base_url = site["base_url"].rstrip("/") + "/"
    n_latest = int(site.get("sidebar_posts", "5"))

    pdir = os.path.join(CONTENT, "posts")
    posts = [parse_post(os.path.join(pdir, f)) for f in sorted(os.listdir(pdir))
             if f.endswith((".html", ".md"))]
    slugs = [p["slug"] for p in posts]
    dupes = {s for s in slugs if slugs.count(s) > 1}
    if dupes:
        sys.exit("two source files share a slug: %s" % ", ".join(sorted(dupes)))
    posts = [p for p in posts if args.drafts or not p["draft"]]
    posts.sort(key=lambda p: p["datetime"], reverse=True)

    page_t = read(os.path.join(TEMPLATES, "page.html"))
    post_t = read(os.path.join(TEMPLATES, "post.html"))
    teaser_t = read(os.path.join(TEMPLATES, "teaser.html"))

    if os.path.isdir(SITE):
        shutil.rmtree(SITE)
    shutil.copytree(os.path.join(CONTENT, "images"), os.path.join(SITE, "images"))
    shutil.copyfile(os.path.join(TEMPLATES, "style.css"), os.path.join(SITE, "style.css"))

    def latest_html(current=None):
        items = []
        for p in posts[:n_latest]:
            cur = ' aria-current="page"' if p["slug"] == current else ""
            items.append('      <li><a href="%s.html"%s>%s</a><span class="datestamp">%s</span></li>'
                         % (p["slug"], cur, esc(p["title"]), display_date(p["datetime"])))
        return "\n".join(items)

    def page(content, page_title, description, filename, current=None):
        return fill(page_t, {
            "page_title": esc(page_title),
            "description": esc(description),
            "canonical": esc(base_url + ("" if filename == "index.html" else filename)),
            "site_title": esc(site["title"]),
            "author": esc(site["author"]),
            "content": content,
            "latest": latest_html(current),
        })

    for p in posts:
        check_images(p)
        figure = ""
        if p.get("image"):
            cap = ('<figcaption>%s</figcaption>' % esc(p["image_title"])) if p.get("image_title") else ""
            figure = '<figure class="lead-image"><img src="%s" alt="%s">%s</figure>' % (
                esc(p["image"]), esc(p.get("image_alt", "")), cap)
        content = fill(post_t, {
            "title": esc(p["title"]),
            "figure": figure,
            "author": esc(site["author"]),
            "iso_date": p["datetime"].strftime("%Y-%m-%dT%H:%M"),
            "display_date": display_date(p["datetime"]),
            "body": p["body"],
        })
        title = p["title"] + (" [DRAFT]" if p["draft"] else "")
        write(os.path.join(SITE, p["slug"] + ".html"),
              page(content, "%s | %s" % (title, site["title"]), p["summary"],
                   p["slug"] + ".html", current=p["slug"]))

    teasers = "\n".join(fill(teaser_t, {
        "url": p["slug"] + ".html",
        "title": esc(p["title"]),
        "iso_date": p["datetime"].strftime("%Y-%m-%dT%H:%M"),
        "display_date": display_date(p["datetime"]),
        "summary": esc(p["summary"]),
    }) for p in posts)
    write(os.path.join(SITE, "index.html"),
          page('<h1 class="visually-hidden">%s</h1>\n%s' % (esc(site["title"]), teasers),
               site["title"], site.get("description", ""), "index.html"))

    write(os.path.join(SITE, "feed.xml"), rss(site, base_url, posts[:20]))
    print("built %d posts into %s" % (len(posts), os.path.relpath(SITE)))


def rss(site, base_url, posts):
    items = []
    for p in posts:
        link = base_url + p["slug"] + ".html"
        # Make relative image links absolute so they work in feed readers.
        body = re.sub(r'(src|href)="(images/[^"]+)"', r'\1="%s\2"' % base_url, p["body"])
        items.append(
            "<item><title>%s</title><link>%s</link><guid>%s</guid><pubDate>%s</pubDate>"
            "<description>%s</description></item>" % (
                esc(p["title"]), esc(link), esc(link),
                format_datetime(p["datetime"].astimezone()), esc(body)))
    return ('<?xml version="1.0" encoding="utf-8"?>\n<rss version="2.0"><channel>'
            "<title>%s</title><link>%s</link><description>%s</description>\n%s\n</channel></rss>\n"
            % (esc(site["title"]), esc(base_url), esc(site.get("description", "")), "\n".join(items)))


if __name__ == "__main__":
    main()
