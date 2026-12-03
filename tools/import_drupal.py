#!/usr/bin/env python3
"""One-off importer: convert scraped Drupal 7 blog pages into source files.

Reads  scrape/raw/{home.html,index-*.html,posts/*.html,banner.jpg}
Writes content/posts/<slug>.html   (front matter + original body HTML)
       content/images/*            (all images referenced, downloaded locally)

Standard library only (Python 3.7+). Safe to re-run; it overwrites its output.
"""
import html
import os
import re
import shutil
import sys
import urllib.parse
import urllib.request
from datetime import datetime

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RAW = os.path.join(ROOT, "scrape", "raw")
POSTS_OUT = os.path.join(ROOT, "content", "posts")
IMAGES_OUT = os.path.join(ROOT, "content", "images")
ORIGIN = "https://www.cst.cam.ac.uk"


def read(path):
    with open(path, encoding="utf-8") as f:
        return f.read()


def matching_div(h, start):
    """Given index of an opening <div ...>, return (inner_start, inner_end)."""
    open_end = h.index(">", start) + 1
    depth, pos = 1, open_end
    tag = re.compile(r"<(/?)div\b[^>]*>", re.I)
    while depth:
        m = tag.search(h, pos)
        if not m:
            raise ValueError("unbalanced div")
        depth += -1 if m.group(1) else 1
        pos = m.end()
    return open_end, m.start()


def strip_tex2jax(body):
    body = body.strip()
    m = re.match(r'<div class="tex2jax">(.*)</div>$', body, re.S)
    return m.group(1).strip() if m else body


def text_of(fragment):
    t = re.sub(r"<[^>]+>", "", fragment)
    return re.sub(r"\s+", " ", html.unescape(t)).strip()


def summaries():
    """slug -> plain-text summary, taken from the listing-page teasers."""
    out = {}
    files = [os.path.join(RAW, "home.html")] + sorted(
        os.path.join(RAW, f) for f in os.listdir(RAW) if f.startswith("index-"))
    for f in files:
        h = read(f)
        for m in re.finditer(
                r'about="/blog/afb21/([^"]+)" typeof="sioc:Post sioct:BlogPost">'
                r'(.*?)<hr class="campl-teaser-divider">', h, re.S):
            s = re.search(r'content:encoded">\s*<p[^>]*>(.*?)</p>', m.group(2), re.S)
            if s:
                out[m.group(1)] = text_of(s.group(1))
    return out


downloaded = {}


def localise(url):
    """Download an image URL into content/images and return 'images/<name>'."""
    absolute = urllib.parse.urljoin(ORIGIN + "/", html.unescape(url))
    if absolute in downloaded:
        return downloaded[absolute]
    name = os.path.basename(urllib.parse.urlparse(absolute).path)
    name = urllib.parse.unquote(name)
    dest = os.path.join(IMAGES_OUT, name)
    if not os.path.exists(dest):
        req = urllib.request.Request(absolute, headers={"User-Agent": "Mozilla/5.0 (blog-migration)"})
        with urllib.request.urlopen(req, timeout=60) as r, open(dest, "wb") as f:
            shutil.copyfileobj(r, f)
        print("  downloaded", absolute)
    downloaded[absolute] = "images/" + name
    return downloaded[absolute]


def attr(tag, name):
    m = re.search(r'\b%s="([^"]*)"' % name, tag)
    return html.unescape(m.group(1)) if m else ""


def fm_value(s):
    return re.sub(r"\s+", " ", s).strip()


def import_post(path, summary_for):
    slug = os.path.splitext(os.path.basename(path))[0]
    h = read(path)
    title = html.unescape(re.search(r'<h1 class="campl-sub-title">(.*?)</h1>', h, re.S).group(1)).strip()
    node_start = h.index('<div id="node-')
    node_s, node_e = matching_div(h, node_start)
    node = h[node_s:node_e]

    created = re.search(r'dc:date dc:created" content="([^"]+)"', node).group(1)
    date = datetime.strptime(created[:19], "%Y-%m-%dT%H:%M:%S").strftime("%Y-%m-%d %H:%M")

    image = image_alt = image_title = ""
    fi = node.find('field-name-field-image')
    if fi != -1:
        tag = re.search(r"<img[^>]*>", node[fi:]).group(0)
        image = localise(attr(tag, "src"))
        image_alt, image_title = attr(tag, "alt"), attr(tag, "title")

    b = node.index('property="content:encoded"')
    b = node.rindex("<div", 0, b)
    bs, be = matching_div(node, b)
    body = strip_tex2jax(node[bs:be])
    # Localise inline images.
    body = re.sub(r'(<img\b[^>]*\bsrc=")([^"]+)(")',
                  lambda m: m.group(1) + localise(m.group(2)) + m.group(3), body)
    # Drop trailing empty paragraphs left by the WYSIWYG editor.
    body = re.sub(r"(\s*<p>(\s|&nbsp;|<br\s*/?>)*</p>)+\s*$", "", body).strip()

    fields = [
        ("title", title),
        ("date", date),
        ("summary", summary_for.get(slug, "")),
        ("image", image),
        ("image_alt", image_alt),
        ("image_title", image_title),
        ("original_url", ORIGIN + "/blog/afb21/" + slug),
    ]
    out = ["---"] + ["%s: %s" % (k, fm_value(v)) for k, v in fields if v] + ["---", "", body, ""]
    with open(os.path.join(POSTS_OUT, slug + ".html"), "w", encoding="utf-8") as f:
        f.write("\n".join(out))
    print(date, slug)


def main():
    os.makedirs(POSTS_OUT, exist_ok=True)
    os.makedirs(IMAGES_OUT, exist_ok=True)
    shutil.copyfile(os.path.join(RAW, "banner.jpg"), os.path.join(IMAGES_OUT, "banner.jpg"))
    summary_for = summaries()
    pdir = os.path.join(RAW, "posts")
    for f in sorted(os.listdir(pdir)):
        if f.endswith(".html"):
            import_post(os.path.join(pdir, f), summary_for)


if __name__ == "__main__":
    sys.exit(main())
