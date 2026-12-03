#!/usr/bin/env python3
"""Start a new blog post.

    python3 tools/new_post.py "Title of the post"
    python3 tools/new_post.py "Title" --image ~/Pictures/photo.jpg --alt "What it shows"
    python3 tools/new_post.py "Title" --html      # write the body in HTML, not Markdown
    python3 tools/new_post.py "Title" --edit      # open it in Emacs (emacsclient -n)

Creates content/posts/<slug>.md (or .html) marked as a draft. When you are
happy with it, delete the "draft: yes" line and run tools/build.py.
"""
import argparse
import os
import re
import shutil
import subprocess
import sys
import unicodedata
from datetime import datetime

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
POSTS = os.path.join(ROOT, "content", "posts")
IMAGES = os.path.join(ROOT, "content", "images")
STOPWORDS = {"a", "an", "the", "of", "in", "on", "and", "or", "to", "for", "is", "we", "you", "your"}

MD_BODY = """::: news-summary
Opening "standfirst" sentence, shown larger than the rest.
:::

Write the post in Markdown. A blank line separates paragraphs; *italic*,
**bold**, [a link](https://example.org).

![Description of an inline image](images/example.jpg)

### A subheading

- a bulleted
- list
"""

HTML_BODY = """<p class="news-summary">Opening "standfirst" sentence, shown larger than the rest.</p>
<p>First paragraph.</p>
"""


def slugify(title):
    s = unicodedata.normalize("NFKD", title).encode("ascii", "ignore").decode()
    words = re.findall(r"[a-z0-9]+", s.lower())
    kept = [w for w in words if w not in STOPWORDS] or words
    return "-".join(kept[:7])


def main():
    ap = argparse.ArgumentParser(description="Start a new blog post.")
    ap.add_argument("title")
    ap.add_argument("--slug", help="file/URL name (default: derived from the title)")
    ap.add_argument("--image", help="lead image file to copy into content/images")
    ap.add_argument("--alt", default="", help="alt text for the lead image")
    ap.add_argument("--caption", default="", help="caption/credit for the lead image")
    ap.add_argument("--html", action="store_true", help="HTML body instead of Markdown")
    ap.add_argument("--edit", action="store_true", help="open in Emacs via emacsclient -n")
    args = ap.parse_args()

    slug = args.slug or slugify(args.title)
    ext = ".html" if args.html else ".md"
    existing = [f for f in os.listdir(POSTS) if os.path.splitext(f)[0] == slug]
    if existing:
        sys.exit("a post called %s already exists: %s" % (slug, existing[0]))
    path = os.path.join(POSTS, slug + ext)

    fm = ["---",
          "title: " + args.title,
          "date: " + datetime.now().strftime("%Y-%m-%d %H:%M"),
          "summary: ",
          "draft: yes"]
    if args.image:
        name = os.path.basename(args.image)
        dest = os.path.join(IMAGES, name)
        if os.path.exists(dest):
            sys.exit("content/images/%s already exists; rename your image file" % name)
        shutil.copyfile(os.path.expanduser(args.image), dest)
        fm += ["image: images/" + name, "image_alt: " + args.alt]
        if args.caption:
            fm.append("image_title: " + args.caption)
    fm.append("---")

    body = HTML_BODY if args.html else MD_BODY
    with open(path, "w", encoding="utf-8") as f:
        f.write("\n".join(fm) + "\n\n" + body)
    print("created", os.path.relpath(path, ROOT))

    if args.edit:
        ec = shutil.which("emacsclient") or "/Applications/Aquamacs.app/Contents/MacOS/bin/emacsclient"
        try:
            subprocess.run([ec, "-n", path], check=True)
        except (OSError, subprocess.CalledProcessError):
            print("could not reach Emacs: run M-x server-start in Emacs, then open the file")


if __name__ == "__main__":
    main()
