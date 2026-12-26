#!/usr/bin/env python3
"""Extract entries from a column-style road log (text from `pdftotext -layout`).

Handles the common format where each entry begins with the cumulative mileage,
followed by the description, optionally with the remaining (or incremental)
mileage at the right margin, e.g.

    13.5          Intersection between highways 6 and 89.          52.5
    (21.7)        ...                                              (84.5)   <- km, ignored
                  continuation text ...

Usage:
    pdftotext -layout log.pdf log.txt
    python3 parse_road_log.py log.txt entries.csv [--first-page N] [--min-alpha 0.6]

Output columns: entry, log_mi, right_mi, description, source_line
Always proof-read the output against the PDF: OCR of old scans drops decimal
points, splits words and mixes figure captions into the text.
"""
import argparse
import csv
import re

ENTRY = re.compile(r"^\s{0,4}(\d{1,3}) ?\. ?(\d)\s{2,}(.*?)(?:\s{3,}(\d{1,3}) ?\. ?(\d))?\s*$")
KM_LINE = re.compile(r"^\s*\(\s*\d{1,3} ?\. ?\d\s*\)(\s+\(\s*\d{1,3} ?\. ?\d\s*\))?\s*$")
RIGHT_NUM = re.compile(r"\s{3,}(\d{1,3} ?\. ?\d|\(\s*\d{1,3} ?\. ?\d\s*\))\s*$")
CAPTION = re.compile(r"^\s*(fig(ure|\.)|plate|table)\s*\d", re.I)


def alpha_ratio(s):
    s = s.strip()
    return sum(c.isalpha() or c == " " for c in s) / len(s) if s else 0


def clean(s):
    s = RIGHT_NUM.sub("", s)
    s = re.sub(r"\s+", " ", s).strip()
    s = re.sub(r"(\w)- (\w)", r"\1\2", s)  # re-join hyphenated words
    return s


def parse(lines, min_alpha=0.6):
    entries, cur, in_caption = [], None, False
    for n, line in enumerate(lines, 1):
        m = ENTRY.match(line)
        if m:
            mi = float(f"{m.group(1)}.{m.group(2)}")
            # cumulative mileage must not go backwards by much (guards against page numbers etc.)
            if entries and mi < entries[-1]["log_mi"] - 0.05:
                pass
            else:
                cur = {"log_mi": mi,
                       "right_mi": float(f"{m.group(4)}.{m.group(5)}") if m.group(4) else "",
                       "text": [m.group(3)], "source_line": n}
                entries.append(cur)
                in_caption = False
                continue
        if cur is None or KM_LINE.match(line) or not line.strip():
            if not line.strip():
                in_caption = False
            continue
        if CAPTION.match(line):
            in_caption = True
        if in_caption or alpha_ratio(line) < min_alpha:
            continue
        # skip lines that are far right only (map labels) or very short fragments
        if len(line) - len(line.lstrip()) > 40 or len(line.strip()) < 4:
            continue
        cur["text"].append(line)
    for i, e in enumerate(entries, 1):
        e["entry"] = i
        e["description"] = clean(" ".join(e.pop("text")))
    return entries


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("text")
    ap.add_argument("output")
    ap.add_argument("--start-line", type=int, default=1, help="ignore text before this line (intro, glossary)")
    ap.add_argument("--end-line", type=int, default=0, help="ignore text after this line (appendices)")
    ap.add_argument("--min-alpha", type=float, default=0.6)
    a = ap.parse_args()
    with open(a.text, errors="replace") as f:
        lines = f.read().splitlines()
    end = a.end_line or len(lines)
    blank = [""] * (a.start_line - 1)
    entries = parse(blank + lines[a.start_line - 1:end], a.min_alpha)
    with open(a.output, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=["entry", "log_mi", "right_mi", "description", "source_line"])
        w.writeheader()
        w.writerows(entries)
    print(f"{len(entries)} entries -> {a.output}")


if __name__ == "__main__":
    main()
