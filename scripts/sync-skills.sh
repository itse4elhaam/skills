#!/bin/sh
# Sync repo skills into ~/.agents/skills/ and maintain validated per-skill
# symlink farms for Claude and Antigravity (requires GNU stat/readlink on Linux).
set -eu

# Resolve the primary repository root (not an ephemeral git worktree),
# regardless of the caller's current working directory.
script_dir=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
git_common_dir=$(git -C "$script_dir" rev-parse --git-common-dir)
case "$git_common_dir" in
    /*) ;;
    *) git_common_dir=$(CDPATH= cd -- "$script_dir/$git_common_dir" && pwd) ;;
esac

case "$git_common_dir" in
    */.git) repo_root=${git_common_dir%/.git} ;;
    *) repo_root=$(git -C "$script_dir" rev-parse --show-toplevel) ;;
esac

skills_dir="${SKILLS_SOURCE_DIR:-$HOME/.agents/skills}"
claude_skills_dir="${CLAUDE_SKILLS_DIR:-$HOME/.claude/skills}"
gemini_skills_dir="${GEMINI_SKILLS_DIR:-$HOME/.gemini/config/skills}"
max_skill_bytes=1000000

mkdir -p "$skills_dir"

# Remove cyclic symlinks (ELOOP) from a directory.
prune_cyclic_symlinks() {
    target_dir=$1
    [ -d "$target_dir" ] || return 0

    for entry in "$target_dir"/* "$target_dir"/.[!.]* "$target_dir"/..?*; do
        [ -L "$entry" ] || continue
        [ ! -e "$entry" ] || continue
        stat_err=$(LC_ALL=C stat -L "$entry" 2>&1 || true)
        case "$stat_err" in
            *"Too many levels of symbolic links"*)
                old_target=$(readlink "$entry" || true)
                rm -f "$entry"
                printf 'Removed cyclic symlink: %s (was -> %s)\n' "$entry" "$old_target"
                ;;
        esac
    done
}

# Migrate a directory-level symlink pointing at ~/.agents/skills into a real
# directory so per-skill installers (e.g. Composio CLI) cannot self-clobber
# ~/.agents/skills/<name> into an ELOOP cycle.
ensure_real_skill_dir() {
    farm_dir=$1
    label=$2

    if [ -L "$farm_dir" ]; then
        current_target=$(readlink "$farm_dir" || true)
        current_resolved=$(readlink -f "$farm_dir" 2>/dev/null || true)
        skills_resolved=$(readlink -f "$skills_dir" 2>/dev/null || true)
        if [ "$current_target" = "$skills_dir" ] || { [ -n "$current_resolved" ] && [ "$current_resolved" = "$skills_resolved" ]; }; then
            rm "$farm_dir"
            mkdir -p "$farm_dir"
            printf 'Migrated %s symlink to real directory: %s\n' "$label" "$farm_dir"
            return 0
        fi
        printf 'Warning: %s (%s) is a symlink to %s (not %s); leaving untouched\n' \
            "$label" "$farm_dir" "$current_target" "$skills_dir" >&2
        return 1
    elif [ ! -e "$farm_dir" ]; then
        mkdir -p "$farm_dir"
        return 0
    elif [ ! -d "$farm_dir" ]; then
        printf 'Warning: %s (%s) exists and is not a directory; leaving untouched\n' \
            "$label" "$farm_dir" >&2
        return 1
    fi
    return 0
}

# Validate a candidate skill directory before exposing it to T3 Code / Antigravity
# and Claude. T3 Code's discoverAntigravitySkills aborts the entire scan on any
# non-ENOENT stat/read error or oversized/unterminated frontmatter.
is_valid_skill_dir() {
    candidate=$1
    name=${candidate##*/}

    # Reject dot-entries (e.g. .codegraph, .omo) so caches never enter a farm.
    case "$name" in
        .*) return 1 ;;
    esac

    # Require stat -L to succeed and resolve to a readable, searchable directory.
    LC_ALL=C stat -L "$candidate" >/dev/null 2>&1 || return 1
    [ -d "$candidate" ] && [ -r "$candidate" ] && [ -x "$candidate" ] || return 1

    # Find SKILL.md (or skill.md) without descending into subdirectories.
    skill_md=""
    if [ -e "$candidate/SKILL.md" ]; then
        skill_md="$candidate/SKILL.md"
    elif [ -e "$candidate/skill.md" ]; then
        skill_md="$candidate/skill.md"
    else
        return 1
    fi

    LC_ALL=C stat -L "$skill_md" >/dev/null 2>&1 || return 1
    [ -f "$skill_md" ] && [ -r "$skill_md" ] || return 1

    # Enforce T3 Code's 1 MB MAX_SKILL_BYTES cap.
    file_size=$(LC_ALL=C stat -Lc %s "$skill_md" 2>/dev/null || echo "")
    case "$file_size" in
        ""|*[!0-9]*) return 1 ;;
    esac
    [ "$file_size" -le "$max_skill_bytes" ] || return 1

    # Verify opening and closing '---' frontmatter delimiters exist so T3's
    # streaming frontmatter reader never scans the whole file or aborts.
    awk '
        {
            s = $0
            while ((idx = index(s, "---")) > 0) {
                count++
                if (count >= 2) exit 0
                s = substr(s, idx + 3)
            }
        }
        END { exit (count >= 2 ? 0 : 1) }
    ' "$skill_md" 2>/dev/null || return 1

    return 0
}

# Check whether a symlink in a farm directory is owned by this sync (pointing
# into ~/.agents/skills/ via absolute or relative path).
is_owned_farm_link() {
    link_target=$1
    case "$link_target" in
        "$skills_dir"/*|*/.agents/skills/*) return 0 ;;
        *) return 1 ;;
    esac
}

# Build the list of valid non-dot skill names from ~/.agents/skills/ once per run.
valid_skills_list=""
collect_valid_skills() {
    valid_skills_list=""
    for candidate in "$skills_dir"/*; do
        [ -e "$candidate" ] || [ -L "$candidate" ] || continue
        is_valid_skill_dir "$candidate" || continue
        valid_skills_list="${valid_skills_list}${candidate##*/}
"
    done
}

is_in_valid_skills() {
    needle=$1
    case "
$valid_skills_list" in
        *"
$needle
"*) return 0 ;;
        *) return 1 ;;
    esac
}

# Build and maintain a validated per-skill symlink farm pointing at
# ~/.agents/skills/<name>.
sync_skill_farm() {
    farm_dir=$1
    label=$2

    ensure_real_skill_dir "$farm_dir" "$label" || return 0
    prune_cyclic_symlinks "$farm_dir"

    # 1. Link every valid non-dot skill from ~/.agents/skills/ into the farm.
    for candidate in "$skills_dir"/*; do
        [ -e "$candidate" ] || [ -L "$candidate" ] || continue
        skill_name=${candidate##*/}
        is_in_valid_skills "$skill_name" || continue

        dest="$farm_dir/$skill_name"
        expected_target="$skills_dir/$skill_name"

        if [ -L "$dest" ]; then
            current_target=$(readlink "$dest" || true)
            if [ "$current_target" = "$expected_target" ]; then
                continue
            fi
            dest_resolved=$(readlink -f "$dest" 2>/dev/null || true)
            expected_resolved=$(readlink -f "$expected_target" 2>/dev/null || true)
            if [ -n "$dest_resolved" ] && [ "$dest_resolved" = "$expected_resolved" ]; then
                continue
            fi
            if is_owned_farm_link "$current_target"; then
                ln -sfn "$expected_target" "$dest"
                printf 'Updated %s link: %s -> %s\n' "$label" "$skill_name" "$expected_target"
            fi
        elif [ ! -e "$dest" ]; then
            if ln -s "$expected_target" "$dest" 2>/dev/null; then
                printf 'Linked %s skill: %s\n' "$label" "$skill_name"
            elif [ ! -e "$dest" ] && [ ! -L "$dest" ]; then
                printf 'Warning: failed to link %s skill: %s\n' "$label" "$skill_name" >&2
            fi
        else
            printf 'Warning: %s exists as a non-symlink; leaving untouched\n' "$dest" >&2
        fi
    done

    # 2. Prune stale/invalid owned links; warn on real directories unique to this farm.
    for dest in "$farm_dir"/* "$farm_dir"/.[!.]* "$farm_dir"/..?*; do
        [ -e "$dest" ] || [ -L "$dest" ] || continue
        entry_name=${dest##*/}

        if [ -L "$dest" ]; then
            current_target=$(readlink "$dest" || true)
            if is_owned_farm_link "$current_target"; then
                if ! is_in_valid_skills "$entry_name"; then
                    rm -f "$dest"
                    printf 'Pruned stale %s link: %s\n' "$label" "$entry_name"
                fi
            fi
        elif [ -d "$dest" ] && [ "$entry_name" != "synced" ] && [ ! -e "$skills_dir/$entry_name" ]; then
            case "$entry_name" in
                .*) ;;
                *) printf 'Note: %s exists only in %s (not in %s)\n' "$entry_name" "$farm_dir" "$skills_dir" >&2 ;;
            esac
        fi
    done
}

# 0. Prune cyclic symlinks in ~/.agents/skills/ before syncing so any clobbered
#    repo skill can be re-linked cleanly.
prune_cyclic_symlinks "$skills_dir"

# 1. Link every top-level skill in this repo into ~/.agents/skills/.
#    Repair symlinks pointing at ephemeral worktrees of this repo while
#    preserving unrelated entries (including third-party skills).
for skill_file in "$repo_root"/*/SKILL.md; do
    [ -f "$skill_file" ] || continue
    skill_dir=${skill_file%/SKILL.md}
    skill_name=${skill_dir##*/}
    destination="$skills_dir/$skill_name"

    if [ -L "$destination" ]; then
        current_target=$(readlink "$destination" || true)
        case "$current_target" in
            */worktrees/skills/*/"$skill_name"|*/.worktrees/skills*/"$skill_name")
                ln -sfn "$skill_dir" "$destination"
                printf 'Repaired worktree symlink: %s -> %s\n' "$skill_name" "$skill_dir"
                ;;
        esac
    elif [ ! -e "$destination" ]; then
        ln -s "$skill_dir" "$destination"
        printf 'Linked skill: %s\n' "$skill_name"
    fi
done

# 2. Sync validated per-skill farms for Claude and Antigravity.
#    T3 Code's linkAntigravityUserConfig owns each provider profile's
#    config/skills -> ~/.gemini/config/skills link, so we manage ~/.gemini/config/skills
#    directly without fighting T3's profile symlink.
collect_valid_skills

if [ -d "$(dirname "$claude_skills_dir")" ]; then
    sync_skill_farm "$claude_skills_dir" "Claude"
fi

if [ -d "$(dirname "$gemini_skills_dir")" ] || [ -d "$HOME/.gemini" ]; then
    sync_skill_farm "$gemini_skills_dir" "Antigravity"
fi
