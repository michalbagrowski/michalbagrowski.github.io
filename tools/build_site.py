#!/usr/bin/env python3
"""Build the static site page from the Claude Design artboard file.

Usage:
    build_site.py SRC OUT            write OUT (for example docs/index.html)
    build_site.py --check SRC OUT    write nothing; exit 1 if OUT is stale

SRC is the design source from Claude Design (Main.dc.html). OUT is one
static HTML file with no editor runtime and no JavaScript.

The build:
    1. moves the <helmet> content (font link, base styles) into <head>
    2. moves the artboard markup inside <x-dc> into <body>
    3. replaces the {{accent}} tweak with one colour: the design's own
       default, or --accent
    4. adds the viewport tag, the page title and the meta description
    5. drops the editor runtime (support.js and the text/x-dc script)

It stops with "error: ..." and a non-zero exit code instead of guessing
when the design uses something a static page cannot carry over: an unknown
{{hole}}, a condition, a loop, an imported component, a script or an
uploaded asset.

Python 3.8 or newer, standard library only, no network access. The output
is deterministic: the same SRC always gives the same bytes.
"""
import argparse
import html
import json
import os
import re
import sys

# Page metadata. DESCRIPTION must stay a sentence that appears on the page,
# so the search-result snippet never drifts away from the copy.
TITLE = "Michał Bagrowski · Independent cloud consultant"
DESCRIPTION = (
    "I help small teams and large companies automate how they run the cloud, "
    "prepare for failure before it happens, and pay only for what they use."
)

# Design features that need the editor runtime. A static page cannot carry them.
UNSUPPORTED = {
    "<sc-if": "a condition (<sc-if>)",
    "<sc-for": "a loop (<sc-for>)",
    "<dc-import": "an imported component (<dc-import>)",
    "<x-import": "an imported component (<x-import>)",
    "<script": "a script inside the artboard",
    "/_blob/": "an uploaded asset (/_blob/...)",
}

LEFTOVERS = ("{{", "x-dc", "<helmet", "support.js", "data-dc-", "DCLogic")


class BuildError(Exception):
    """The design cannot be turned into a static page as it is."""


def default_accent(src):
    """Return the accent default declared in the artboard's data-props."""
    match = re.search(r"data-props='([^']*)'", src)
    if not match:
        raise BuildError("data-props not found; pass --accent")
    try:
        props = json.loads(html.unescape(match.group(1)))
        return props["accent"]["default"]
    except (ValueError, KeyError, TypeError):
        raise BuildError("data-props has no accent default; pass --accent")


def build(src, src_name, accent=None):
    """Return the static page for the design source text."""
    block = re.search(r"<x-dc>\s*<helmet>(.*?)</helmet>(.*?)</x-dc>", src, re.S)
    if not block:
        raise BuildError("no <x-dc> block that starts with <helmet> in the design")
    helmet, body = block.group(1).strip(), block.group(2).strip()

    for needle, what in UNSUPPORTED.items():
        if needle in helmet or needle in body:
            raise BuildError(f"the design uses {what}; a static page cannot carry it over")

    holes = set(re.findall(r"\{\{\s*([^}]+?)\s*\}\}", helmet + body))
    unknown = sorted(holes - {"accent"})
    if unknown:
        raise BuildError("unknown template hole: " + ", ".join(unknown))

    if DESCRIPTION not in src:
        raise BuildError("DESCRIPTION is no longer a sentence on the page; update it in build_site.py")

    accent = accent or default_accent(src)
    if not re.fullmatch(r"#[0-9A-Fa-f]{6}", accent):
        raise BuildError(f"the accent must be a #RRGGBB colour, got {accent!r}")
    helmet = re.sub(r"\{\{\s*accent\s*\}\}", accent, helmet)
    body = re.sub(r"\{\{\s*accent\s*\}\}", accent, body)

    lang_match = re.search(r'<html lang="([^"]+)"', src)
    lang = lang_match.group(1) if lang_match else "en"

    preconnect = ""
    if "fonts.googleapis.com" in helmet:
        preconnect = (
            '<link rel="preconnect" href="https://fonts.googleapis.com">\n'
            '<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>\n'
        )
    # Escape the ampersands between URL parameters so the page validates.
    helmet = re.sub(r"&(?!amp;)(?=[A-Za-z0-9_.-]+=)", "&amp;", helmet)

    page = f"""<!doctype html>
<!-- Generated from {src_name} by build_site.py. Do not edit by hand. -->
<html lang="{lang}">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{html.escape(TITLE)}</title>
<meta name="description" content="{html.escape(DESCRIPTION, quote=True)}">
{preconnect}{helmet}
</head>
<body>
{body}
</body>
</html>
"""
    for leftover in LEFTOVERS:
        if leftover in page:
            raise BuildError(f"editor syntax left in the output: {leftover}")
    return page, accent


def main():
    parser = argparse.ArgumentParser(
        description="Build the static site page from the Claude Design artboard file."
    )
    parser.add_argument("src", metavar="SRC", help="design source, for example design/Main.dc.html")
    parser.add_argument("out", metavar="OUT", help="page to write or check, for example docs/index.html")
    parser.add_argument("--accent", metavar="#RRGGBB", help="accent colour (default: the design's own default)")
    parser.add_argument("--check", action="store_true", help="write nothing; exit 1 if OUT is not what SRC produces")
    args = parser.parse_args()

    try:
        with open(args.src, encoding="utf-8") as handle:
            src = handle.read()
        page, accent = build(src, os.path.basename(args.src), args.accent)
    except (OSError, BuildError) as exc:
        sys.exit(f"error: {exc}")

    if args.check:
        try:
            with open(args.out, encoding="utf-8") as handle:
                current = handle.read()
        except OSError as exc:
            sys.exit(f"error: {exc}")
        if current != page:
            sys.exit(f"error: {args.out} is stale; rebuild it from {args.src}")
        print(f"ok: {args.out} matches {args.src}")
        return

    os.makedirs(os.path.dirname(os.path.abspath(args.out)), exist_ok=True)
    with open(args.out, "w", encoding="utf-8", newline="\n") as handle:
        handle.write(page)
    print(f"wrote {args.out} ({len(page.encode('utf-8'))} bytes, accent {accent})")


if __name__ == "__main__":
    main()
