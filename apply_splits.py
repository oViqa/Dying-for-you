#!/usr/bin/env python3
"""Split selected inline LRC cues at the midpoint to the next cue."""

import argparse
import re
from decimal import Decimal, ROUND_HALF_UP
from pathlib import Path


STAMP = re.compile(r"^([ \t]*)(\[(\d+):(\d+(?:\.\d+)?)\])([ \t]*)([^\r\n]*)(\r?\n)?$")
TARGETS = {"00:46.19": ",", "00:53.20": ","}
OPTIONAL = {"01:16.05": "realised"}


def seconds(minutes, seconds_part):
    return Decimal(minutes) * 60 + Decimal(seconds_part)


def format_stamp(time):
    minutes = int(time // 60)
    return f"[{minutes:02d}:{time - minutes * 60:05.2f}]"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("path", type=Path, nargs="?", default=Path("songs/dyingforyou/index.html"))
    parser.add_argument("--also-verse2", action="store_true")
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args()
    targets = TARGETS | OPTIONAL if args.also_verse2 else TARGETS
    wanted = {seconds(*key.split(":")): marker for key, marker in targets.items()}

    with args.path.open(encoding="utf-8", newline="") as source:
        original = source.read()
    lines = original.splitlines(keepends=True)
    cues = []
    for index, line in enumerate(lines):
        match = STAMP.match(line)
        if match:
            cues.append((index, seconds(match[3], match[4]), match))

    existing = {time for _, time, _ in cues}
    changed = 0
    for (index, time, match), (_, next_time, _) in zip(cues, cues[1:]):
        if time not in wanted:
            continue
        indent, stamp, _, _, gap, lyric, eol = match.groups()
        marker = wanted[time]
        head, found, tail = lyric.partition(marker)
        if not found or not tail.strip():
            print(f"skip {stamp}: no text to split after {marker!r}")
            continue
        midpoint = ((time + next_time) / 2).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
        if not time < midpoint < next_time or midpoint in existing:
            print(f"skip {stamp}: no available midpoint")
            continue
        new_stamp = format_stamp(midpoint)
        newline = eol or "\n"
        lines[index] = f"{indent}{stamp}{gap}{head}{found}{newline}{indent}{new_stamp}{gap}{tail.strip()}{eol or ''}"
        existing.add(midpoint)
        changed += 1
        print(f"split {stamp} -> new line at {new_stamp}")

    if args.dry_run or not changed:
        print("dry run, nothing written" if args.dry_run else "no changes made")
        return
    backup = args.path.with_name(args.path.name + ".bak")
    with backup.open("w", encoding="utf-8", newline="") as destination:
        destination.write(original)
    with args.path.open("w", encoding="utf-8", newline="") as destination:
        destination.write("".join(lines))
    print(f"done: {changed} line(s) split, backup at {backup}")


if __name__ == "__main__":
    main()
