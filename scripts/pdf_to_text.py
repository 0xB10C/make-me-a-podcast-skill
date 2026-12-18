#!/usr/bin/env python3
"""Extract the text of a PDF so it can be read as a source.

Usage: pdf_to_text.py PAPER.pdf [OUT.txt]     (prints to stdout without OUT)
"""
import sys
from pypdf import PdfReader


def main():
    if len(sys.argv) < 2:
        print(__doc__)
        return 64
    reader = PdfReader(sys.argv[1])
    parts = []
    for i, page in enumerate(reader.pages, 1):
        parts.append(f"\n\n===== page {i} =====\n{page.extract_text() or ''}")
    text = "".join(parts)
    if len(sys.argv) > 2:
        with open(sys.argv[2], "w", encoding="utf-8") as f:
            f.write(text)
        print(f"{len(reader.pages)} pages, {len(text.split())} words -> {sys.argv[2]}")
    else:
        sys.stdout.write(text)
    return 0


if __name__ == "__main__":
    sys.exit(main())
