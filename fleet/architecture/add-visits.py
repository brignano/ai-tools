#!/usr/bin/env python3
"""Add the visit counter to every drawn page: the script in <head> (visits.html)
and, on pages with a footer, one line that says so and how to opt out."""
import sys
from pathlib import Path

SNIPPET = (Path(__file__).parent / "visits.html").read_text()
LINE = (
    "  <p>This page counts visits with Google Analytics, which uses a cookie. "
    '<a href="https://brignano.io/api/visits?count=off">Don\'t count me</a>.</p>\n'
)

pages = sorted(Path(sys.argv[1]).rglob("*.html"))
for page in pages:
    html = page.read_text()
    if "</head>" not in html:
        sys.exit(f"{page} has no </head>, so visits can't be counted there")
    html = html.replace("</head>", SNIPPET + "</head>", 1)
    if '<footer class="foot">' in html:
        head, _, tail = html.rpartition("</footer>")
        html = head + LINE + "</footer>" + tail
    page.write_text(html)
if not pages:
    sys.exit("no pages found")
print(f"Added the visit counter to {len(pages)} pages")
