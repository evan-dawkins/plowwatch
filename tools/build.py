"""Copies data/map.json into index.html between the MAP-DATA markers.

The map has to live inside the page: opened straight from a folder, Chrome won't let the page read data/map.json.
Run after build_map.py (the GitHub Action does both).
"""
import json, re, sys

START = "<!-- MAP-DATA START (filled from data/map.json by tools/build.py; do not edit by hand) -->"
END = "<!-- MAP-DATA END -->"


def main():
    page = open("index.html", encoding="utf-8").read()
    if page.count(START) != 1 or page.count(END) != 1:
        sys.exit("index.html needs exactly one MAP-DATA START and END marker")
    data = json.load(open("data/map.json", encoding="utf-8"))
    for key in ("lake", "counties", "places", "roads"):
        if not data.get(key):
            sys.exit(f"data/map.json has no {key}: stopping")
    blob = json.dumps(data, separators=(",", ":")).replace("</", "<\\/")   # can't close the script tag early
    a = page.index(START) + len(START)
    b = page.index(END)
    page = page[:a] + '\n  <script id="pwmap" type="application/json">' + blob + "</script>\n  " + page[b:]
    open("index.html", "w", encoding="utf-8").write(page)
    print(f"index.html: map data inlined ({len(blob) // 1024} KB)")


if __name__ == "__main__":
    main()
