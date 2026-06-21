#!/usr/bin/env python
"""Update the `modified` field in a daily note's YAML frontmatter."""

import sys
import os
import re


def main():
    if len(sys.argv) < 3:
        print("Usage: update_frontmatter.py <filepath> <iso_timestamp>", file=sys.stderr)
        sys.exit(1)

    filepath = sys.argv[1]
    iso_value = sys.argv[2]

    if not os.path.isfile(filepath):
        print(f"ERROR: File does not exist: {filepath}", file=sys.stderr)
        sys.exit(1)

    with open(filepath, "r", encoding="utf-8") as f:
        content = f.read()

    # Match modified: <value> only on the same line (between first pair of --- markers)
    pattern = r"^(---\s*\n.*?^modified:\s*)[^\n]*$"
    replacement = r"\g<1>" + iso_value
    new_content, count = re.subn(
        pattern, replacement, content, count=1, flags=re.MULTILINE | re.DOTALL
    )

    if count == 0:
        print("WARNING: No 'modified' field found in frontmatter", file=sys.stderr)
        sys.exit(1)

    with open(filepath, "w", encoding="utf-8") as f:
        f.write(new_content)


if __name__ == "__main__":
    main()
