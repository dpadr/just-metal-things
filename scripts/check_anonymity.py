#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Optional pre-commit check, used by some contributors to keep identifying details
out of what they write. Not a rule of the repository. Review every hit.

    python3 scripts/check_anonymity.py [--wordlist FILE]

Generic patterns are built in. Identity words (titles, franchises, characters,
people, machines, project and tool names, source-architecture names) live in a
private word list kept OUTSIDE the repository: one word or phrase per line,
'#' for comments. Pass it with --wordlist or the JMT_WORDLIST environment variable.

Exit status 1 if there is any hit (or the word list is missing). Nothing is waived
by default. The checks are a net, not a proof: a human still reads the tree.
"""
import os
import pathlib
import re
import subprocess
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
SELF = pathlib.Path(__file__).resolve()

TRACKER_ALLOW = {"ID-12"}   # example IDs used in the docs
PATTERNS = [
    ("title-id shape", re.compile(r"\b0[0-9A-Fa-f]{3}[0-9A-Fa-f]{12}\b")),
    ("long hex identifier", re.compile(r"\b(?=[0-9a-fA-F]*\d)(?=[0-9a-fA-F]*[a-fA-F])[0-9a-fA-F]{8,}\b")),
    ("local path or user", re.compile(r"/Users/|/home/|(?<![A-Za-z0-9])~/|DerivedData")),
    ("tracker id shape", re.compile(r"\b[A-Z]{1,3}-[0-9]{1,4}\b|#[0-9]{3,5}\b")),
    ("frame or pass number", re.compile(r"\b[Ff](rame)? ?[0-9]{3,6}\b|\bpass [0-9]{4,}\b|\bser(ial)?=?[0-9]{3,}")),
    ("email address", re.compile(r"[\w.+-]+@[\w-]+\.[\w.-]+")),
    ("env-style switch", re.compile(r"\b[A-Z]{2,4}_[A-Z0-9_]{3,}\b")),
]
# Allowed environment-style names that belong to Apple's public tools.
ENV_ALLOW = {"MTL_HUD_ENABLED", "MTL_HUD_LOG_ENABLED", "MTL_HUD_ENCODER_TIMING_ENABLED",
             "MTL_DEBUG_LAYER", "MTL_SHADER_VALIDATION", "JMT_WORDLIST", "FLT_MIN", "FLT_MAX", "JQ_DIR", "JQ_LOCKED", "JQ_JOB", "JQ_ALLOW_NICE"}
BINARY_SUSPECT = {".metallib", ".gputrace", ".trace", ".png", ".jpg", ".jpeg", ".gif", ".tiff",
                  ".bin", ".zip", ".air"}


def files():
    out = subprocess.run(["git", "ls-files", "-co", "--exclude-standard"], cwd=ROOT,
                         capture_output=True, text=True, check=True).stdout.split("\n")
    return [ROOT / p for p in out if p and (ROOT / p).is_file()]


def main():
    args = sys.argv[1:]
    wl_path = os.environ.get("JMT_WORDLIST")
    if "--wordlist" in args:
        wl_path = args[args.index("--wordlist") + 1]
    words = []
    if wl_path and pathlib.Path(wl_path).is_file():
        for line in pathlib.Path(wl_path).read_text().splitlines():
            line = line.strip()
            if line and not line.startswith("#"):
                words.append((line, re.compile(r"(?<![A-Za-z0-9])" + re.escape(line) + r"(?![A-Za-z0-9])", re.I)))
    else:
        print("ERROR: no private word list (use --wordlist FILE or JMT_WORDLIST): identity words are NOT checked",
              file=sys.stderr)
        return 1

    hits = 0
    for path in files():
        rel = path.relative_to(ROOT)
        if path.resolve() == SELF:
            continue
        if path.suffix.lower() in BINARY_SUSPECT:
            print(f"{rel}: binary/image file: review by hand (no captures, metadata stripped)")
            hits += 1
            continue
        try:
            text = path.read_text()
        except UnicodeDecodeError:
            print(f"{rel}: not text: review by hand")
            hits += 1
            continue
        for n, line in enumerate(text.splitlines(), 1):
            for name, rx in PATTERNS:
                for m in rx.finditer(line):
                    if name == "env-style switch" and (m.group(0) in ENV_ALLOW or m.group(0).startswith(('VK_', 'D3D', 'DXGI_'))):
                        continue
                    if name == "tracker id shape" and (m.group(0) in TRACKER_ALLOW or re.match(r'(BY|N|PR|CC)-\d$', m.group(0))):
                        continue
                    print(f"{rel}:{n}: {name}: {m.group(0)!r}")
                    hits += 1
            for wi, (word, rx) in enumerate(words):
                if rx.search(line):
                    print(f"{rel}:{n}: word list hit (entry {wi + 1})")
                    hits += 1
    print(f"{hits} hit(s)")
    return 1 if hits else 0


if __name__ == "__main__":
    sys.exit(main())
