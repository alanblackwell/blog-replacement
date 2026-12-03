# Blog replacement for the Drupal 7 blog

Static replacement for <https://www.cst.cam.ac.uk/blog/afb21>: plain HTML and
CSS, with no JavaScript, no database and no external resources. The tools
need only Python 3.7 or later, plus `pandoc` for Markdown posts.

## Layout

| Path | What it is |
|---|---|
| `content/posts/` | One file per post, either `<slug>.html` (the 18 imported posts) or `<slug>.md` (Markdown) |
| `content/images/` | All images, including `banner.jpg` |
| `templates/` | `page.html` (header, sidebar and footer), `post.html`, `teaser.html` and `style.css` |
| `config.ini` | Blog title, public URL (used in the feed) and deploy folder |
| `site/` | **Generated output.** Don't edit it; it is wiped on every build |
| `tools/` | `build.py`, `new_post.py`, `deploy.py`, plus the one-off `import_drupal.py` |
| `scrape/raw/` | The pages downloaded from Drupal, kept as an archive of the original |

## Writing a post

```sh
python3 tools/new_post.py "My new post title" --image ~/Pictures/lead.jpg --alt "What it shows" --edit
```

This creates `content/posts/my-new-post-title.md` marked `draft: yes`, copies
the lead image into `content/images/`, and opens the file in Emacs. Front matter:

```
---
title: My new post title
date: 2026-12-03 09:30
summary: Teaser shown on the index page (left blank, it uses the first paragraph)
image: images/lead.jpg        # optional lead image, shown above the date line
image_alt: What it shows
image_title: Caption or credit (optional, shown under the lead image)
draft: yes                     # delete this line to publish
---
```

To put an image inside the body, copy it into `content/images/` and write
`![alt text](images/name.jpg)` in Markdown or `<img src="images/name.jpg" alt="…">` in HTML.
Wrap the opening sentence in `::: news-summary` … `:::` to get the larger
standfirst style that most existing posts use.

## Build, preview, publish

```sh
python3 tools/build.py --drafts    # preview including drafts
open site/index.html               # pages link to each other relatively, so this works offline
python3 tools/build.py             # final build (drafts left out)
python3 tools/deploy.py --dry-run  # then without --dry-run to copy to the server
```

`deploy.py` copies to `/Volumes/afb21/public_html/blog/`, the Finder mount of
`smb://filer.cl.cam.ac.uk/userfiles/afb21`; mount it first (Go ▸ Connect to Server).
It uses rsync, copies only files whose content changed, and never deletes anything there.

## Notes on the import

- All 18 posts and their 11 images were imported. The text of every post was
  checked word for word against the Drupal page. There were no comments to migrate.
- Post files keep the Drupal slugs (`…/blog/afb21/<slug>` becomes `<slug>.html`), so
  redirects from the old URLs are a simple mapping.
- Each imported post records its old address in `original_url:`.
- On Drupal, a lead image's `title` appeared only as a hover tooltip. Here it is shown as a caption.
