#!/usr/bin/env bash
# log-to-daily helper script
# Handles deterministic operations: date formatting, file manipulation, etc.
set -euo pipefail

CONFIG_FILE="$HOME/.claude/log-to-daily/config.json"

# ---- Helpers ----

PYTHON="$(command -v python 2>/dev/null || command -v python3 2>/dev/null || echo 'python')"

get_cfg() {
  local key="$1"
  "$PYTHON" -c "
import json, sys
try:
    with open('$CONFIG_FILE') as f:
        cfg = json.load(f)
    print(cfg.get('$key', '') or '')
except:
    sys.exit(1)
" 2>/dev/null || echo ""
}

get_date() {
  local tz="${1:-}"
  shift 2>/dev/null || true
  if [ -z "$tz" ]; then
    tz="$(get_cfg timezone)"
  fi
  if [ -n "$tz" ]; then
    TZ="$tz" date "$@"
  else
    date "$@"
  fi
}

# ---- Commands ----

cmd_date() {
  # Output: YYYY-MM-DD
  get_date "${1:-}" +%Y-%m-%d
}

cmd_weekday() {
  # Output: Chinese weekday name
  local tz="${1:-}"
  local w
  w="$(get_date "$tz" +%w)"
  case "$w" in
    0) echo "星期日" ;;
    1) echo "星期一" ;;
    2) echo "星期二" ;;
    3) echo "星期三" ;;
    4) echo "星期四" ;;
    5) echo "星期五" ;;
    6) echo "星期六" ;;
  esac
}

cmd_timestamp() {
  # Output: HH:mm
  get_date "${1:-}" +%H:%M
}

cmd_iso() {
  # Output: ISO 8601 timestamp
  get_date "${1:-}" +%Y-%m-%dT%H:%M:%S
}

cmd_exists() {
  # Check if file exists
  if [ -f "$1" ]; then
    echo "true"
  else
    echo "false"
  fi
}

cmd_init() {
  # Initialize a daily note file
  local filepath="$1"
  local date="$2"
  local weekday="$3"
  local iso
  iso="$(cmd_iso)"

  # Ensure directory exists
  mkdir -p "$(dirname "$filepath")"

  if [ ! -f "$filepath" ]; then
    cat > "$filepath" <<EOF
---
tags: [daily]
created: $iso
modified: $iso
---

# $date $weekday

## 📝 今日记录

EOF
    echo "created"
  else
    echo "exists"
  fi
}

cmd_append() {
  # Append an entry under ## 📝 今日记录
  local filepath="$1"
  local entry="$2"

  if [ ! -f "$filepath" ]; then
    echo "ERROR: File does not exist: $filepath" >&2
    exit 1
  fi

  # Check if entry already exists (dedup by checking timestamp)
  local entry_date
  entry_date="$(echo "$entry" | grep -oE '### 🕐 [0-9]{2}:[0-9]{2}' | grep -oE '[0-9]{2}:[0-9]{2}')"
  if [ -n "$entry_date" ] && grep -q "### 🕐 $entry_date" "$filepath" 2>/dev/null; then
    echo "duplicate"
    exit 0
  fi

  # Write entry to a temp file to avoid encoding issues with inline args
  local tmpfile
  tmpfile="$(mktemp /tmp/log-entry-XXXXXX.txt)"
  printf '%s' "$entry" > "$tmpfile"

  # Use Python for reliable file manipulation (cross-platform)
  "$PYTHON" "$(dirname "$0")/append_entry.py" "$filepath" "$tmpfile" && echo "appended" || {
    echo "ERROR: Failed to append entry" >&2
    rm -f "$tmpfile"
    exit 1
  }
  rm -f "$tmpfile"
}

cmd_update_modified() {
  # Update the modified field in YAML frontmatter
  local filepath="$1"
  local iso_value="${2:-$(cmd_iso)}"

  if [ ! -f "$filepath" ]; then
    echo "ERROR: File does not exist: $filepath" >&2
    exit 1
  fi

  "$PYTHON" "$(dirname "$0")/update_frontmatter.py" "$filepath" "$iso_value" && echo "updated" || {
    echo "ERROR: Failed to update frontmatter" >&2
    exit 1
  }
}

cmd_read() {
  # Read and display today's daily note
  local filepath="$1"
  if [ -f "$filepath" ]; then
    cat "$filepath"
  else
    echo "NOT_FOUND"
  fi
}

cmd_count() {
  # Count entry files for a given date
  local dir="$1"
  local date="$2"
  local count=0
  for _f in "$dir/${date}#"*.md; do
    [ -f "$_f" ] && count=$((count + 1))
  done
  echo "$count"
}

cmd_last_entries() {
  # List last N entry files for a date, newest first
  local dir="$1"
  local date="$2"
  local n="${3:-10}"
  if ls "$dir/${date}#"*.md >/dev/null 2>&1; then
    ls -1 "$dir/${date}#"*.md 2>/dev/null | sort -t'#' -k2 -rn | head -n "$n"
  else
    echo "NONE"
  fi
}

cmd_next_seq() {
  # Get the next sequence number for a date
  local date="$1"
  local dir="$2"
  local max=0
  local _f
  for _f in "$dir/${date}#"*.md; do
    [ -f "$_f" ] || continue
    _base="$(basename "$_f" .md)"
    _num="${_base##*#}"
    if [[ "$_num" =~ ^[0-9]+$ ]] && [ "$_num" -gt "$max" ] 2>/dev/null; then
      max="$_num"
    fi
  done
  echo $((max + 1))
}

cmd_create_entry() {
  # Create a numbered daily entry file
  local dir="$1"
  local date="$2"
  local seq="$3"
  local weekday="$4"
  local iso="$5"
  local entry_content="$6"

  mkdir -p "$dir"
  local filepath="$dir/${date}#${seq}.md"

  # Write entry to temp file to avoid encoding issues
  local tmpfile
  tmpfile="$(mktemp /tmp/log-entry-XXXXXX.txt)"
  printf '%s' "$entry_content" > "$tmpfile"

  # Write frontmatter and header
  cat > "$filepath" <<EOF
---
tags: [daily]
created: $iso
modified: $iso
seq: $seq
---

# $date $weekday #$seq

EOF

  # Append the entry content
  cat "$tmpfile" >> "$filepath"
  echo "" >> "$filepath"
  rm -f "$tmpfile"

  echo "created:$filepath"
}

cmd_list_entries() {
  # List all entry files for a given date (newest first)
  local dir="$1"
  local date="$2"
  if ls "$dir/${date}#"*.md >/dev/null 2>&1; then
    ls -1 "$dir/${date}#"*.md 2>/dev/null | sort -t'#' -k2 -rn
  else
    echo "NONE"
  fi
}

cmd_read_entry() {
  # Read a specific numbered entry
  local dir="$1"
  local date="$2"
  local seq="$3"
  local filepath="$dir/${date}#${seq}.md"

  if [ -f "$filepath" ]; then
    cat "$filepath"
  else
    echo "NOT_FOUND"
  fi
}

# ---- Dispatch ----

case "${1:-help}" in
  date)
    cmd_date "${2:-}"
    ;;
  weekday)
    cmd_weekday "${2:-}"
    ;;
  timestamp)
    cmd_timestamp "${2:-}"
    ;;
  iso)
    cmd_iso "${2:-}"
    ;;
  exists)
    cmd_exists "$2"
    ;;
  init)
    cmd_init "$2" "$3" "$4"
    ;;
  append)
    cmd_append "$2" "$3"
    ;;
  update-modified)
    cmd_update_modified "$2" "${3:-}"
    ;;
  read)
    cmd_read "$2"
    ;;
  count)
    cmd_count "$2" "$3"
    ;;
  last-entries)
    cmd_last_entries "$2" "$3" "${4:-10}"
    ;;
  next-seq)
    cmd_next_seq "$2" "$3"
    ;;
  create-entry)
    cmd_create_entry "$2" "$3" "$4" "$5" "$6" "$7"
    ;;
  list-entries)
    cmd_list_entries "$2" "$3"
    ;;
  read-entry)
    cmd_read_entry "$2" "$3" "$4"
    ;;
  help|*)
    echo "Usage: log-to-daily.sh <command> [args]"
    echo ""
    echo "Commands:"
    echo "  date [tz]              Get today's date (YYYY-MM-DD)"
    echo "  weekday [tz]           Get Chinese weekday name"
    echo "  timestamp [tz]         Get current time (HH:mm)"
    echo "  iso [tz]               Get ISO 8601 timestamp"
    echo "  exists <filepath>      Check if file exists"
    echo "  init <file> <date> <wd> Create daily note file (legacy)"
    echo "  append <file> <entry>  Append entry to daily note (legacy)"
    echo "  update-modified <file>  Update modified timestamp (legacy)"
    echo "  read <file>            Read file content"
    echo "  count <dir> <date>     Count entry files for a date"
    echo "  last-entries <dir> <date> [n]  List last N entry files"
    echo "  next-seq <date> <dir>  Get next sequence number for a date"
    echo "  create-entry <dir> <date> <seq> <wd> <iso> <entry>"
    echo "                         Create a numbered entry file"
    echo "  list-entries <dir> <date>  List all entries for a date"
    echo "  read-entry <dir> <date> <seq>  Read a specific entry"
    ;;
esac
