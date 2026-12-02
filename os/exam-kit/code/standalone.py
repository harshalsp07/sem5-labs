"""Print one exam source with its local headers inlined."""
import argparse
from pathlib import Path
import re


def expand(path):
    for line in path.read_text().splitlines(keepends=True):
        match = re.fullmatch(r'\s*#include "([A-Za-z0-9_]+\.h)"\s*', line)
        if match:
            yield from expand(path.with_name(match[1]))
        else:
            yield line


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", help="C filename from this directory")
    args = parser.parse_args()
    root = Path(__file__).resolve().parent
    if not re.fullmatch(r"[A-Za-z0-9_]+\.c", args.source):
        parser.error("expected a C filename, e.g. pipe_arith.c")
    source = root / args.source
    if not source.is_file():
        parser.error(f"{args.source} not found")
    print("".join(expand(source)), end="")
