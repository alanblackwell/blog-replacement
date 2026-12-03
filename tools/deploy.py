#!/usr/bin/env python3
"""Copy site/ to the web server with rsync (target set in config.ini [deploy]).

    python3 tools/deploy.py --dry-run   # show what would be copied
    python3 tools/deploy.py             # copy it

Files are added and updated but never deleted on the server, so anything else
in the target directory is left alone.
"""
import argparse
import configparser
import os
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

ap = argparse.ArgumentParser()
ap.add_argument("--dry-run", "-n", action="store_true")
args = ap.parse_args()

cfg = configparser.ConfigParser(interpolation=None)
cfg.read(os.path.join(ROOT, "config.ini"), encoding="utf-8")
target = cfg["deploy"]["target"]
site = os.path.join(ROOT, "site") + "/"
if not os.path.exists(os.path.join(site, "index.html")):
    sys.exit("site/ is empty: run tools/build.py first")

cmd = ["rsync", "-rtv", "--chmod=Du=rwx,Dgo=rx,Fu=rw,Fgo=r"] + (["-n"] if args.dry_run else []) + [site, target]
print(" ".join(cmd))
sys.exit(subprocess.call(cmd))
