#!/usr/bin/env python3
"""Validate skill directories in this repository.

Checks:
1. Every top-level skill directory has valid YAML frontmatter with non-empty
   `name` and `description` fields, and `name` matches the directory name (warn
   on mismatch or fail on missing fields).
2. Relative markdown links inside SKILL.md resolve to existing files.
3. Prints a summary of total description bytes (startup context budget) and
   flags descriptions over 400 characters.
"""

from __future__ import annotations

import re
import sys
from pathlib import Path

IGNORED_DIRS = {".git", ".githooks", ".github", "assets", "scripts"}
FRONTMATTER_RE = re.compile(r"\A---\s*\n(.*?)\n---\s*(?:\n|\Z)", re.DOTALL)
LINK_RE = re.compile(r"\[[^\]]*\]\(([^)]+)\)")
KEY_RE = re.compile(r"^([A-Za-z0-9_-]+)\s*:\s*(.*)$")
MAX_DESC_CHARS = 400


def parse_frontmatter(text: str) -> dict[str, str] | None:
    match = FRONTMATTER_RE.match(text)
    if not match:
        return None
    fields: dict[str, str] = {}
    current_key: str | None = None
    for raw_line in match.group(1).splitlines():
        if not raw_line.strip() or raw_line.lstrip().startswith("#"):
            continue
        if raw_line[0].isspace() and current_key is not None:
            fields[current_key] = (fields[current_key] + " " + raw_line.strip()).strip()
            continue
        m = KEY_RE.match(raw_line)
        if m:
            key, val = m.group(1), m.group(2).strip()
            if val in {"|", ">", "|-", ">-"}:
                val = ""
            elif len(val) >= 2 and val[0] == val[-1] and val[0] in {"'", '"'}:
                val = val[1:-1]
            fields[key] = val
            current_key = key
        else:
            current_key = None
    return fields


def find_broken_links(skill_md: Path, body: str) -> list[str]:
    broken: list[str] = []
    # Strip fenced code blocks before scanning links.
    cleaned = re.sub(r"```.*?```", "", body, flags=re.DOTALL)
    for target in LINK_RE.findall(cleaned):
        target = target.strip()
        if not target or target.startswith(("#", "http://", "https://", "mailto:", "file://", "t3-thread://")):
            continue
        # Strip optional title or anchor.
        path_part = target.split()[0].split("#", 1)[0]
        if not path_part or path_part.startswith(("~/", "/")):
            continue
        resolved = (skill_md.parent / path_part).resolve()
        if not resolved.exists():
            broken.append(target)
    return broken


def main() -> int:
    repo_root = Path(sys.argv[1]).resolve() if len(sys.argv) > 1 else Path(__file__).resolve().parent.parent
    errors: list[str] = []
    warnings: list[str] = []
    total_desc_bytes = 0
    skill_count = 0

    for entry in sorted(repo_root.iterdir()):
        if not entry.is_dir() or entry.name in IGNORED_DIRS or entry.name.startswith("."):
            continue

        skill_md = entry / "SKILL.md"
        if not skill_md.is_file():
            errors.append(f"{entry.name}: missing SKILL.md")
            continue

        skill_count += 1
        text = skill_md.read_text(encoding="utf-8")
        fields = parse_frontmatter(text)
        if fields is None:
            errors.append(f"{entry.name}/SKILL.md: missing or unterminated YAML frontmatter")
            continue

        name = fields.get("name", "").strip()
        desc = fields.get("description", "").strip()
        if not name:
            errors.append(f"{entry.name}/SKILL.md: missing frontmatter `name`")
        if not desc:
            errors.append(f"{entry.name}/SKILL.md: missing frontmatter `description`")
        else:
            total_desc_bytes += len(desc.encode("utf-8"))
            if len(desc) > MAX_DESC_CHARS:
                warnings.append(
                    f"{entry.name}/SKILL.md: description is {len(desc)} chars (recommended <= {MAX_DESC_CHARS})"
                )

        if name and name != entry.name:
            warnings.append(f"{entry.name}/SKILL.md: frontmatter name `{name}` differs from directory name")

        match = FRONTMATTER_RE.match(text)
        body = text[match.end():] if match else text
        for target in find_broken_links(skill_md, body):
            errors.append(f"{entry.name}/SKILL.md: broken relative link `{target}`")

    print(f"Validated {skill_count} skills ({total_desc_bytes:,} description bytes).")
    for w in warnings:
        print(f"WARN: {w}")
    for e in errors:
        print(f"ERROR: {e}", file=sys.stderr)

    return 1 if errors else 0


if __name__ == "__main__":
    raise SystemExit(main())
