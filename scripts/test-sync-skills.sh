#!/bin/sh
set -eu

script_dir=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
sync_script="$script_dir/sync-skills.sh"

tmp=$(mktemp -d)
trap 'chmod -R u+rwx "$tmp" 2>/dev/null || true; rm -rf "$tmp"' EXIT

src="$tmp/agents-skills"
claude_dir="$tmp/claude/skills"
gemini_dir="$tmp/gemini/config/skills"

mkdir -p "$src" "$tmp/claude" "$tmp/gemini/config"

# Start with the old directory-level alias symlinks that caused the Composio ELOOP bug.
ln -s "$src" "$claude_dir"
ln -s "$src" "$gemini_dir"

# Seed valid skills, invalid entries, and hazards in ~/.agents/skills.
mkdir -p "$src/good-skill"
printf -- '---\nname: good-skill\ndescription: valid\n---\nBody\n' > "$src/good-skill/SKILL.md"

mkdir -p "$src/.hidden-cache"
printf -- '---\nname: hidden\ndescription: dot\n---\n' > "$src/.hidden-cache/SKILL.md"

mkdir -p "$src/no-frontmatter"
printf 'Just markdown without delimiters\n' > "$src/no-frontmatter/SKILL.md"

mkdir -p "$src/unreadable-skill"
printf -- '---\nname: unreadable\ndescription: no perms\n---\n' > "$src/unreadable-skill/SKILL.md"
chmod 000 "$src/unreadable-skill"

# Stray root SKILL.md and cyclic symlink.
printf -- '---\nname: stray\n---\n' > "$src/SKILL.md"
ln -s "loop-skill" "$src/loop-skill"

# Run sync-skills.sh in isolated mode.
SKILLS_SOURCE_DIR="$src" CLAUDE_SKILLS_DIR="$claude_dir" GEMINI_SKILLS_DIR="$gemini_dir" \
    "$sync_script" >/dev/null

# 1. Both farm directories must now be real directories, not symlinks.
test ! -L "$claude_dir" && test -d "$claude_dir"
test ! -L "$gemini_dir" && test -d "$gemini_dir"

# 2. Cyclic symlink was pruned from source.
test ! -L "$src/loop-skill"

# 3. Valid skill is linked in both farms, pointing at $src/good-skill.
test -L "$claude_dir/good-skill"
test "$(readlink "$claude_dir/good-skill")" = "$src/good-skill"
test -L "$gemini_dir/good-skill"
test "$(readlink "$gemini_dir/good-skill")" = "$src/good-skill"

# 4. Hazards are excluded from both farms.
test ! -e "$gemini_dir/.hidden-cache" && test ! -L "$gemini_dir/.hidden-cache"
test ! -e "$gemini_dir/no-frontmatter" && test ! -L "$gemini_dir/no-frontmatter"
test ! -e "$gemini_dir/unreadable-skill" && test ! -L "$gemini_dir/unreadable-skill"
test ! -e "$gemini_dir/SKILL.md" && test ! -L "$gemini_dir/SKILL.md"

# 5. Simulate Composio CLI's exact install sequence:
#    copy to $src/composio-cli, rm -rf $claude_dir/composio-cli,
#    ln -s ../../agents-skills/composio-cli $claude_dir/composio-cli.
mkdir -p "$src/composio-cli"
printf -- '---\nname: composio-cli\ndescription: composio\n---\n' > "$src/composio-cli/SKILL.md"
rm -rf "$claude_dir/composio-cli"
ln -s "../agents-skills/composio-cli" "$claude_dir/composio-cli"

# Source directory must survive intact (no ELOOP)!
test -d "$src/composio-cli" && test ! -L "$src/composio-cli"
test -f "$src/composio-cli/SKILL.md"

# Re-running sync exposes composio-cli in Antigravity and preserves Claude's relative link.
SKILLS_SOURCE_DIR="$src" CLAUDE_SKILLS_DIR="$claude_dir" GEMINI_SKILLS_DIR="$gemini_dir" \
    "$sync_script" >/dev/null
test -L "$gemini_dir/composio-cli"
test "$(readlink "$claude_dir/composio-cli")" = "../agents-skills/composio-cli"

# 6. Removing a skill from source prunes its stale farm links on next sync,
#    while preserving a real directory unique to Claude.
mkdir -p "$claude_dir/local-only"
rm -rf "$src/good-skill"
SKILLS_SOURCE_DIR="$src" CLAUDE_SKILLS_DIR="$claude_dir" GEMINI_SKILLS_DIR="$gemini_dir" \
    "$sync_script" >/dev/null 2>&1
test ! -L "$claude_dir/good-skill"
test ! -L "$gemini_dir/good-skill"
test -d "$claude_dir/local-only"

# 7. Idempotency check: second run produces no stdout.
out=$(SKILLS_SOURCE_DIR="$src" CLAUDE_SKILLS_DIR="$claude_dir" GEMINI_SKILLS_DIR="$gemini_dir" \
    "$sync_script" 2>/dev/null)
test -z "$out"

printf 'All sync-skills.sh tests passed.\n'
