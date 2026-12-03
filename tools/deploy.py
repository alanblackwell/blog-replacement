#!/usr/bin/env python3
"""Copy site/ to the web server with rsync (target set in config.ini [deploy]).

    python3 tools/deploy.py --dry-run   # show what would be copied
    python3 tools/deploy.py             # copy it

Only files whose content changed are copied. Nothing is ever deleted on the
server, so anything else in the target directory is left alone.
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

remote = ":" in target.split("/")[0]
if remote:
    opts = ["--chmod=Du=rwx,Dgo=rx,Fu=rw,Fgo=r"]
else:
    # A mounted network share (e.g. /Volumes/afb21): the file server manages
    # permissions, and its timestamps may be coarser than the Mac's.
    target = os.path.expanduser(target)
    if not os.path.isdir(os.path.dirname(target.rstrip("/"))):
        sys.exit("%s is not available: mount smb://filer.cl.cam.ac.uk/userfiles/afb21 "
                 "in the Finder (Go > Connect to Server) and try again" % target)
    opts = ["--modify-window=2"]

cmd = ["rsync", "-rtv", "--checksum"] + opts + (["-n"] if args.dry_run else []) + [site, target]
print(" ".join(cmd))
sys.exit(subprocess.call(cmd))
