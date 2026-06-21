#!/usr/bin/env python
"""Append a log entry to a daily note under the ## 📝 今日记录 section."""

import sys
import os


def main():
    if len(sys.argv) < 3:
        print("Usage: append_entry.py <filepath> <entry_file>", file=sys.stderr)
        sys.exit(1)

    filepath = sys.argv[1]
    entry_file = sys.argv[2]

    if not os.path.isfile(filepath):
        print(f"ERROR: File does not exist: {filepath}", file=sys.stderr)
        sys.exit(1)

    if not os.path.isfile(entry_file):
        print(f"ERROR: Entry file does not exist: {entry_file}", file=sys.stderr)
        sys.exit(1)

    with open(entry_file, "r", encoding="utf-8") as f:
        entry = f.read()

    with open(filepath, "r", encoding="utf-8") as f:
        content = f.read()

    target_section = "## 📝 今日记录"

    if target_section in content:
        # Find the section header and append entry after it
        idx = content.index(target_section)
        # Find the end of the header line
        line_end = content.find("\n", idx)
        insert_pos = line_end + 1  # position after the newline
        # Insert entry with proper spacing
        content = content[:insert_pos] + "\n" + entry.strip() + "\n" + content[insert_pos:]
    else:
        # Section doesn't exist, append at end
        content = content.rstrip("\n") + "\n\n" + target_section + "\n\n" + entry.strip() + "\n"

    with open(filepath, "w", encoding="utf-8") as f:
        f.write(content)


if __name__ == "__main__":
    main()
